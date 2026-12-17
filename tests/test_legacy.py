import subprocess
from pathlib import Path

import pytest

from doppelbug.envs import interpreter
from doppelbug.export import digest
from doppelbug.worker import SANDBOX

pytestmark = pytest.mark.target("pandas", "2.2.3")
SCRIPT = Path("legacy/doppelbug.py")


@pytest.mark.parametrize(
    ("args", "fixture", "sha"),
    [
        (
            [],
            "expected_demo_output.txt",
            "0702eb9eafabc7c329bd691a12aa696c218eac2c3ca37cb3cb015aa9af42f515",
        ),
        (
            ["--replay", "62"],
            "expected_replay_62.txt",
            "303c38d409d387b19e46163d66bff95f5c09bd6624e4f3a27476332e1b039e10",
        ),
    ],
)
def test_reference(args, fixture, sha):
    assert (
        digest(SCRIPT.read_bytes())
        == "e9c3bdafa2850cdb25920d20b79857df12e8f68d85ec4846a5badb089b48a806"
    )
    expected = (SCRIPT.parent / fixture).read_bytes()
    assert digest(expected) == sha
    actual = subprocess.run(
        [*SANDBOX, str(interpreter("legacy")), "-I", str(SCRIPT), *args],
        capture_output=True,
        check=True,
    )
    assert actual.stdout == expected and not actual.stderr


@pytest.mark.parametrize(
    ("args", "fixture"),
    [
        (["demo"], "expected_demo_output.txt"),
        (["replay", "62"], "expected_replay_62.txt"),
    ],
)
def test_new_legacy_cli(args, fixture):
    actual = subprocess.run(
        ["doppelbug", "legacy", *args], capture_output=True, check=True
    )
    assert actual.stdout == (SCRIPT.parent / fixture).read_bytes()
    assert not actual.stderr


def test_complete_membership_and_context():
    import json

    from doppelbug.legacy import signatures

    code = """import json,runpy
original=runpy.run_path("legacy/doppelbug.py")
for cell in original["CATALOG"]:
    print(json.dumps([[x.c_dtype,x.python_dtype,x.agree] for x in original["observe"](original["make_csv"]([cell],"v"))]))
"""
    reference = subprocess.run(
        [*SANDBOX, str(interpreter("legacy")), "-I", "-c", code],
        capture_output=True,
        check=True,
    )
    patterns = [
        tuple(map(tuple, json.loads(line))) for line in reference.stdout.splitlines()
    ]
    assert len(patterns) == 255 and len(set(patterns)) == 9
    assert sum(any(not item[2] for item in sig) for sig in set(patterns)) == 5
    assert patterns == signatures("catalog") == signatures("large")


def test_legacy_sample(tmp_path):
    specimen = tmp_path / "sample"
    specimen.write_text("987/654")
    actual = subprocess.run(
        ["doppelbug", "legacy", "sample", "--file", str(specimen)],
        capture_output=True,
        check=True,
    )
    assert actual.stdout == b"0x10\n"
