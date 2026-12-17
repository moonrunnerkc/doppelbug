import ast
import errno
import os
import subprocess
import sys

import pytest

from doppelbug.envs import ROOT, SPECS, interpreter, profile, profile_set, resolve
from doppelbug.export import Observation, Rejected, Symbol, canonical
from doppelbug.worker import SCRIPT, run, supervise
from doppelbug.worker.protocol import READERS, read_handle, validate


@pytest.mark.parametrize(
    ("name", "engine"),
    [
        pytest.param(
            name,
            engine,
            marks=pytest.mark.target(
                spec["library"], spec["requires"][0].split("==")[1]
            ),
        )
        for name, spec in SPECS.items()
        for engine in READERS[spec["library"]]
    ],
)
def test_real_read(name, engine):
    for _ in range(2):
        measurement = run(name, engine, {}, [b"a,b\n1,2\n"], smoke=True)
        assert measurement.observations == (Observation(Symbol.OK),)
        assert measurement.peak_bytes > 0


def test_descriptors():
    profiles = [profile(name) for name in SPECS]
    assert resolve(profiles[0].id[:16], profiles) == profiles[0]
    with pytest.raises(Rejected):
        resolve(profiles[0].id, [profiles[0]] * 2)
    assert profile_set(profiles) != profile_set(profiles[::-1])
    assert str(ROOT).encode() not in profiles[0].descriptor


def test_worker_compatibility():
    for directory in ("targets", "worker"):
        for path in (ROOT / "src/doppelbug" / directory).glob("*.py"):
            ast.parse(path.read_text(), feature_version=(3, 9))


def test_network_denied_in_worker_and_child(tmp_path):
    attempt = f"import socket; assert socket.socket().connect_ex(('127.0.0.1',1))=={errno.EPERM}"
    code = (
        attempt
        + f";import subprocess,sys;subprocess.run([sys.executable,'-I','-c',{attempt!r}],check=True)"
    )
    assert (
        supervise([str(interpreter("legacy")), "-I", "-c", code], tmp_path, b"", 10)[0]
        == 0
    )


def test_limits(tmp_path):
    with pytest.raises(Rejected):
        supervise(
            [sys.executable, "-I", "-c", "import time;time.sleep(1)"],
            tmp_path,
            b"",
            5,
            memory=1,
        )
    assert run("legacy", "c", {}, [b"a\n1"], timeout=0).observations == (
        Observation(Symbol.TIMEOUT),
    )


def test_protocol(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    for handle in ("../file", "https://example.invalid", "*", False, -1, 256):
        with pytest.raises(ValueError):
            read_handle(handle)
    os.symlink("1", "0")
    with pytest.raises(OSError):
        read_handle(0)
    for kwargs in (
        {"decimal": "::"},
        {"sep": ".."},
        {"header": False},
        {"sql": "select"},
        {"converters": {}},
    ):
        with pytest.raises(ValueError):
            validate("pandas", "c", kwargs)
    malformed = canonical([1, "read", "pandas", "c", {}, ["../file"]]) + b"\n"
    status, _, out = supervise(
        [str(interpreter("legacy")), "-I", str(SCRIPT)], tmp_path, malformed, 10
    )
    assert status != 0 and not out
    for record in (["ok", 32], ["parser", 1], ["secret", 0], ["ok", True], {}):
        with pytest.raises(Rejected):
            Observation.decode(record)


def test_env_cli():
    listing = subprocess.run(
        ["doppelbug", "env", "list"], capture_output=True, check=True
    )
    assert len(listing.stdout.splitlines()) == len(SPECS)
    assert not listing.stderr
    for name in SPECS:
        assert profile(name).id.encode() in listing.stdout
