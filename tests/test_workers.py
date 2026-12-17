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


@pytest.mark.parametrize(
    "name,engine,invalid",
    [
        pytest.param(
            "polars", engine, b"x\n1,2\n", marks=pytest.mark.target("polars", "1.27.1")
        )
        for engine in ("read_csv", "scan_csv")
    ]
    + [
        pytest.param(
            "duckdb",
            engine,
            b"x\n34\xff2\n",
            marks=pytest.mark.target("duckdb", "1.2.2"),
        )
        for engine in ("auto", "explicit")
    ]
    + [
        pytest.param(
            "arrow",
            "read_csv",
            b"x\n1,2\n",
            marks=pytest.mark.target("pyarrow", "19.0.1"),
        ),
        pytest.param(
            "pandas302", "c", b'x\n"open', marks=pytest.mark.target("pandas", "3.0.2")
        ),
    ],
)
def test_parser_batch_and_standalone(name, engine, invalid):
    from doppelbug.case import operations
    from doppelbug.export import Synthetic
    from doppelbug.report import independent

    valid = b"x\n1\n"
    observed = run(name, engine, {}, [valid, invalid, valid])
    assert observed.observations == (
        Observation(Symbol.OK),
        Observation(Symbol.PARSE),
        Observation(Symbol.OK),
    )
    operation = next(
        op
        for op in operations(name)
        if op.engine == engine
        and not op.settings
        and op.symptom.outcome == Symbol.PARSE
    )
    assert independent(operation, Synthetic(invalid))
    assert not independent(operation, Synthetic(valid))


@pytest.mark.target("duckdb", "1.2.2")
def test_duckdb_reads_staged_input_above_output_limit():
    content = b"amount\n" + b"1234567\n" * 131072
    assert run("duckdb", "auto", {}, [content]).observations == (
        Observation(Symbol.OK),
    )
