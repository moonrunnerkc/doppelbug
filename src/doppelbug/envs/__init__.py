"""Online provisioning is separate from local profile verification."""

from __future__ import annotations

import json
import platform
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any

from doppelbug.export import Failure, Profile, Rejected, canonical, digest

ROOT = Path(__file__).resolve().parents[3]
STATE = ROOT / ".doppelbug"
SPECS: dict[str, dict[str, Any]] = tomllib.loads(
    (ROOT / "envs/profiles.toml").read_text()
)
THREADS = {
    name: "1"
    for name in (
        "POLARS_MAX_THREADS",
        "OMP_NUM_THREADS",
        "OPENBLAS_NUM_THREADS",
        "MKL_NUM_THREADS",
        "VECLIB_MAXIMUM_THREADS",
        "NUMEXPR_NUM_THREADS",
    )
}
SETTINGS = {
    **THREADS,
    "TZ": "UTC",
    "LC_ALL": "C",
    "UV_OFFLINE": "1",
    "PATH": "/usr/bin:/bin",
}


def interpreter(name: str) -> Path:
    if name not in SPECS:
        raise Rejected(Failure.CONFIG)
    return STATE / "envs" / name / "bin/python"


def lockfile(name: str) -> Path:
    return ROOT / "envs/locks" / (name + ".lock")


def sync(name: str) -> None:
    python = interpreter(name)
    if not python.is_file():
        subprocess.run(
            ["uv", "venv", "--python", sys.executable, str(python.parents[1])],
            check=True,
        )
    subprocess.run(
        [
            "uv",
            "pip",
            "sync",
            "--python",
            str(python),
            "--require-hashes",
            "--only-binary",
            ":all:",
            str(lockfile(name)),
        ],
        check=True,
    )


INSPECT = """import sys,json,importlib.metadata as m
print(json.dumps([sys.version,sorted(d.name.lower()+'=='+d.version for d in m.distributions())]))"""


def profile(name: str) -> Profile:
    python = interpreter(name)
    if not python.is_file() or sys.platform != "darwin":
        raise Rejected(Failure.ENV)
    lock = lockfile(name).read_bytes()
    pins = sorted(
        line.split()[0]
        for line in lock.decode().splitlines()
        if line and not line.startswith(" ")
    )
    probe = subprocess.run(
        [str(python), "-I", "-c", INSPECT],
        env=SETTINGS,
        check=False,
        capture_output=True,
        timeout=10,
    )
    if (
        probe.returncode
        or json.loads(probe.stdout) != [sys.version, pins]
        or not set(SPECS[name]["requires"]) <= set(pins)
    ):
        raise Rejected(Failure.ENV)
    package = ROOT / "src/doppelbug"
    paths = [
        package / "export.py",
        package / "observe.py",
        *(package / "worker").glob("*.py"),
        *(package / "targets").glob("*.py"),
    ]
    worker = digest(
        canonical(
            {
                p.relative_to(package).as_posix(): digest(p.read_bytes())
                for p in sorted(paths)
            }
        )
    )
    return Profile(
        name,
        canonical(
            {
                "profile": name,
                "python": sys.version,
                "os": platform.mac_ver()[0],
                "machine": platform.machine(),
                "packages": pins,
                "lock": digest(lock),
                "worker": worker,
                "settings": SETTINGS,
            }
        ),
    )


def profile_set(profiles: list[Profile]) -> str:
    return digest(canonical([p.id for p in profiles]))


def resolve(prefix: str, profiles: list[Profile]) -> Profile:
    matches = [p for p in profiles if p.id.startswith(prefix)]
    if not prefix or len(matches) != 1:
        raise Rejected(Failure.ENV)
    return matches[0]
