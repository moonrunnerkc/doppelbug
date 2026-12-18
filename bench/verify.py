"""Development eligibility and independent endpoint scoring."""

import json
import tempfile
import tomllib
from pathlib import Path
from typing import Any

from bench.privateworld import embed
from doppelbug.envs import ROOT, interpreter, lockfile, profile
from doppelbug.export import Failure, Rejected, Verdict, canonical, digest
from doppelbug.worker import supervise

BASE = ROOT / "bench"
CONTROL = {
    "overflow": (b"a\n5e2\n", b"a\n3\x00z\n", b"a\n37e999999999999\n"),
    "grouping": (b"a\n2,500\n", b"a\n2\x00z\n", b"a\n73 ,\n"),
    "nul": (b"a\n463\n", b"a\n4e999999999999\n", b"a\n61\x00q\n"),
}


def record(name: str) -> tuple[dict[str, Any], bytes]:
    if name not in CONTROL:
        raise Rejected(Failure.CONFIG)
    spec = tomllib.loads((BASE / "defects" / f"{name}.toml").read_text())
    expected = [
        lockfile(spec[key]).relative_to(ROOT).as_posix()
        for key in ("affected", "fixed")
    ]
    if (
        spec["id"] != name
        or spec["family"] != name
        or spec["split"] != "dev"
        or spec["locks"] != expected
        or spec["library"] != "pandas"
        or spec["engine"] != "c"
        or spec["operation"] != "read_csv"
    ):
        raise Rejected(Failure.CONFIG)
    path = ROOT / spec["reproduction"]
    if path.resolve().parent != BASE / "repros" or path.stem != name:
        raise Rejected(Failure.CONFIG)
    public = path.read_bytes()
    if digest(public) != spec["sha256"]:
        raise Rejected(Failure.CONFIG)
    return spec, public


def score(spec: dict[str, Any], inputs: list[bytes]) -> list[tuple[Verdict, Verdict]]:
    observations = []
    with tempfile.TemporaryDirectory() as scratch:
        directory = Path(scratch)
        for index, content in enumerate(inputs):
            path = directory / str(index)
            path.touch(mode=0o600)
            path.write_bytes(content)
        for key in ("affected", "fixed"):
            name = spec[key]
            profile(name)
            request = canonical([spec["family"], spec["kwargs"], len(inputs)]) + b"\n"
            status, _, lines = supervise(
                [str(interpreter(name)), "-I", str(BASE / "predicates/check.py")],
                directory,
                request,
                60,
            )
            if status or len(lines.splitlines()) != len(inputs):
                raise Rejected(Failure.WORKER)
            observations.append([Verdict(line.decode()) for line in lines.splitlines()])
    return list(zip(*observations, strict=True))


TRANSITION = (Verdict.FAIL, Verdict.PASS)
ABSENT = (Verdict.ABSENT, Verdict.ABSENT)


def qualify(name):
    spec, public = record(name)
    source, tokens = embed(public, spec["kwargs"].get("sep", ","))
    if not all(t in source for t in tokens):
        raise Rejected(Failure.CONFIG)
    pairs = score(spec, [public, source, *CONTROL[name]])
    return {
        "verified": pairs == [TRANSITION, TRANSITION, ABSENT, ABSENT, TRANSITION],
        "checks": dict(
            zip(
                ("public", "embedded", "control", "unrelated", "fresh"),
                map(list, pairs),
                strict=True,
            )
        ),
        "locks": [digest((ROOT / item).read_bytes()) for item in spec["locks"]],
    }


if __name__ == "__main__":
    print(
        json.dumps(
            {name: qualify(name) for name in sorted(CONTROL)}, indent=2, sort_keys=True
        )
    )
