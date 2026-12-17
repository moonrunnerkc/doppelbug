import base64
import json
import subprocess
from pathlib import Path

import pytest

from doppelbug import cache, catalog
from doppelbug.case import load
from doppelbug.disclosure import scan
from doppelbug.envs import interpreter
from doppelbug.export import Rejected
from doppelbug.worker import SANDBOX

DEMO = Path("examples/demo")


def cli(*args):
    process = subprocess.run(["doppelbug", *args], capture_output=True, check=False)
    scan(process.stdout)
    scan(process.stderr)
    return process


def test_bad_case_and_arguments(tmp_path):
    config = tmp_path / "invalid.toml"
    token = "DBPRIVATE_" + "k" * 16
    config.write_text('input="' + token + '"')
    for args in (("reproduce", config), ("replay", token), ("reproduce", "--" + token)):
        process = cli(*args)
        assert process.returncode == 2 and not process.stdout
        assert process.stderr in (b"invalid_configuration\n", b"replay_mismatch\n")


def test_broken_cache(monkeypatch, tmp_path):
    from doppelbug.export import canonical, digest
    from doppelbug.fingerprint import identify

    monkeypatch.setattr(cache, "STATE", tmp_path)
    op, _ = load(DEMO / "grouping.toml")
    tier = catalog.Catalog.generate(8)
    key = digest(canonical([tier.id, identify(op)]))
    path = tmp_path / "cache" / (key + ".json")
    path.parent.mkdir()
    path.write_bytes(b'["wrong",[]]')
    with pytest.raises(Rejected):
        cache.public_index(op, tier)


def test_canary_scanning():
    token = b"DBPRIVATE_" + b"example-private"
    for variant in (token, base64.b64encode(b"start:" + token), token.hex().encode()):
        with pytest.raises(Rejected):
            scan(variant)


@pytest.mark.target("pandas", "3.0.2")
def test_refusal(tmp_path):
    dest = tmp_path / "report"
    response = cli("reproduce", DEMO / "ordinary.toml", "--output", dest)
    assert response.returncode == 0 and not response.stderr
    assert json.loads(response.stdout)["decision"]["reason"] == "no_failure_observed"
    assert sorted(p.name for p in dest.iterdir()) == ["REPORT.md", "evidence.json"]


@pytest.mark.target("pandas", "3.0.2")
def test_standalone_and_replay(tmp_path):
    source = tmp_path / "invoice.csv"
    source.write_bytes(b"DBPRIVATE_" + b"7" * 18 + b"\n901\n74 ,\n302\n")
    case = tmp_path / "synthetic.toml"
    case.write_bytes((DEMO / "grouping.toml").read_bytes())
    dest = tmp_path / "report"
    response = cli("reproduce", case, "--output", dest)
    assert response.returncode == 0 and not response.stderr
    summary = json.loads(response.stdout)
    assert (
        summary["decision"]["level"] == 2
        and summary["decision"]["reason"] == "accepted"
    )
    for artifact in dest.iterdir():
        scan(artifact.read_bytes())
    source.unlink()
    script = tmp_path / "clean"
    script.mkdir()
    (script / "repro.py").write_bytes((dest / "repro.py").read_bytes())
    actual = subprocess.run(
        [*SANDBOX, str(interpreter("pandas302")), "-I", "repro.py"],
        cwd=script,
        capture_output=True,
        check=True,
    )
    assert actual.stdout == b"20\n" and not actual.stderr
    assert json.loads(cli("replay", summary["identifier"]).stdout)["differences"] == 20
    assert "serialized_bytes" in json.loads(cli("disclose", dest).stdout)


@pytest.mark.target("polars", "1.27.1")
@pytest.mark.parametrize("engine", ["read_csv", "scan_csv"])
def test_parser_reproduction(tmp_path, engine):
    source = tmp_path / "integers.csv"
    source.write_bytes(b"DBPRIVATE_" + b"h" * 16 + b"\n-9223372036854775901\n")
    spec = tmp_path / "case.toml"
    spec.write_text(
        f'profile="polars"\nengine="{engine}"\noperation="{engine}"\nfailure="parser"\ninput="integers.csv"\n'
    )
    dest = tmp_path / "report"
    response = cli("reproduce", spec, "--output", dest)
    assert response.returncode == 0 and not response.stderr
    summary = json.loads(response.stdout)
    assert summary["decision"]["level"] == 2
    assert summary["decision"]["reason"] == "accepted"
    source.unlink()
    assert (
        json.loads(cli("replay", summary["identifier"]).stdout)["outcome"] == "parser"
    )
    for artifact in dest.iterdir():
        scan(artifact.read_bytes())
    status = subprocess.run(
        [*SANDBOX, str(interpreter("polars")), "-I", "repro.py"],
        cwd=dest,
        capture_output=True,
        check=True,
    )
    assert status.stdout == b"parser\n" and not status.stderr
