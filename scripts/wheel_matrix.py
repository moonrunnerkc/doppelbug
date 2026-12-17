"""Resolve binary profiles during online setup and audit all transitive pins."""

import argparse
import json
import subprocess
import sys
import tomllib
import urllib.request
from pathlib import Path

from packaging.specifiers import SpecifierSet
from packaging.tags import sys_tags
from packaging.utils import parse_wheel_filename


def audit(lock: Path) -> None:
    tags = set(sys_tags())
    for line in lock.read_text().replace("\\\n", " ").splitlines():
        requirement, *hashes = line.split()
        name, version = requirement.split("==")
        url = f"https://pypi.org/pypi/{name}/{version}/json"
        with urllib.request.urlopen(url, timeout=20) as response:
            release = json.load(response)
        for wheel in release["urls"]:
            if wheel["packagetype"] != "bdist_wheel" or wheel["yanked"]:
                continue
            if not SpecifierSet(wheel["requires_python"] or "").contains(
                ".".join(map(str, sys.version_info[:3]))
            ):
                continue
            if not tags.intersection(parse_wheel_filename(wheel["filename"])[3]):
                continue
            if "--hash=sha256:" + wheel["digests"]["sha256"] in hashes:
                print(lock.stem, url, wheel["filename"])
                break
        else:
            raise SystemExit(f"unrunnable: {lock.stem} {requirement}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--compile", action="store_true")
    args = parser.parse_args()
    for profile, spec in tomllib.loads(Path("envs/profiles.toml").read_text()).items():
        lock = Path("envs/locks") / (profile + ".lock")
        if args.compile:
            subprocess.run(
                [
                    "uv",
                    "pip",
                    "compile",
                    "--python",
                    sys.executable,
                    "--generate-hashes",
                    "--only-binary",
                    ":all:",
                    "--no-header",
                    "--no-annotate",
                    "-q",
                    "-o",
                    str(lock),
                    "-",
                ],
                input="\n".join(spec["requires"]),
                text=True,
                check=True,
            )
        audit(lock)
