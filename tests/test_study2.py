import json
from dataclasses import replace
from pathlib import Path

import pytest

from bench.study2.qualify import OP, Family, eligible, qualify, select
from bench.verify import ABSENT, TRANSITION
from doppelbug.export import Observation, Symbol

BASE = Path("bench/study2")


def test_eligibility():
    first = Family("a", "fix1", OP, "env", True, "b", ABSENT)
    second = Family("b", "fix2", OP, "env", True, "a", ABSENT)
    assert eligible(first, second)
    for change in (
        {"key": "a"},
        {"fix": "fix1"},
        {"rival": "c"},
        {"environment": "other"},
        {"operation": replace(OP, settings=())},
        {"operation": replace(OP, symptom=Observation(Symbol.OK, 16))},
        {"exclusion": TRANSITION},
        {"verified": False},
    ):
        assert not eligible(first, replace(second, **change))


def test_matching_avoids_greedy_trap():
    ab, ac, bd = ("a", "b", "z"), ("a", "c", "z"), ("b", "d", "z")
    assert select([ab, bd, ac, ac]) == (ac, bd)
    assert select([ac, ab]) == (ab,)
    assert not select([])


@pytest.mark.target("pandas", "multiple")
def test_common_profile():
    assert json.loads(json.dumps(qualify())) == json.loads(
        (BASE / "qualification.json").read_bytes()
    )


def test_catalog_choice_and_retrieval():
    from bench.study2.retrieve import choose, select_entry

    a, b, missing = OP.symptom, Observation(Symbol.OK), Observation(Symbol.TIMEOUT)
    public = [(a, a, a), (a, a, b), (a, b, b), (a, missing, b), (b, b, a)]
    assert choose(public, a) == (2, [2, 3])
    assert choose(public[:3], a) == (1, [2, 2])
    lengths = [10, 6, 6, 7, 5]
    assert select_entry(public, lengths, {0: a, 2: b}) == 1
    assert select_entry(public, lengths, {0: a, 1: b, 2: b}) == 2
    assert select_entry(public, lengths, {0: a, 1: missing}) is None
    assert select_entry(public, lengths, {0: a, 1: b, 2: a}) is None


def test_exclusive_transitions():
    from bench.study2.report import classify, paired
    from doppelbug.export import Rejected, Verdict

    row = {
        "submitted": True,
        "reason": "accepted",
        "replay": "passed",
        "level": 2,
        "method": "adaptive",
        "original": {"matches": True},
    }
    for own, rival, label in [
        (TRANSITION, ABSENT, "correct"),
        (ABSENT, TRANSITION, "wrong"),
        (TRANSITION, TRANSITION, "unresolved"),
        (ABSENT, ABSENT, "miss"),
        ((Verdict.OTHER, Verdict.PASS), ABSENT, "unresolved"),
    ]:
        row["endpoints"] = {"a": list(own), "b": list(rival)}
        assert classify(row, "a", "b") == label
    with pytest.raises(Rejected):
        classify(row | {"level": 1}, "a", "b")
    assert classify(row | {"unscored": "timeout"}, "a", "b") == "timeout"
    assert paired([], [])["advantage"] is None
    summary = paired(
        ["correct", "correct", "correct", "wrong"],
        ["correct", "unresolved", "miss", "refused"],
    )
    assert summary["complete"] == 1 and summary["advantage"] == 0.5


@pytest.mark.target("pandas", "multiple")
def test_score_final_bytes(tmp_path):
    from bench.study2.report import classify
    from bench.study2.score import evaluate
    from doppelbug.catalog import catalog
    from doppelbug.export import digest

    tier = catalog(8)
    row = {
        "method": "adaptive",
        "reason": "accepted",
        "replay": "passed",
        "level": 2,
        "id": tier.replay_id("a" * 64, 3),
        "index": 3,
    }
    for payload, label in [(b"x;y\n35 ,;55\0q\n", "unresolved"), (b"x\n35\n", "miss")]:
        (tmp_path / "payload").write_bytes(payload)
        scored = evaluate(tmp_path, row | {"sha256": digest(payload)}, "a" * 64)
        assert classify(json.loads(json.dumps(scored)), "grouping", "nul") == label


def test_ledger_rejects_tampering_and_duplicates(tmp_path):
    from bench.study2.records import check_order, commit, read_checked, submission
    from doppelbug.export import Rejected, digest

    plan = {
        "order": ["a", "b"],
        "pairs": [["a", "b", "binding"]],
        "methods": ["layout"],
    }
    rows = [{"slot": i, "method": "layout"} for i in range(2)]
    check_order(plan, rows)
    for broken in (rows[:1], rows + rows, [rows[0], rows[0]]):
        with pytest.raises(Rejected):
            check_order(plan, broken)
    with pytest.raises(Rejected):
        check_order(plan | {"order": ["a", "a"]}, rows)
    p = tmp_path / "record"
    commit(p, rows[0])
    with pytest.raises(FileExistsError):
        commit(p, rows[1])
    p.chmod(0o600)
    p.write_bytes(p.read_bytes().replace(b"layout", b"other"))
    with pytest.raises(Rejected):
        read_checked(p)
    (tmp_path / "payload").write_bytes(b"changed")
    with pytest.raises(Rejected):
        submission(tmp_path, {"sha256": digest(b"original")})


def test_study_separation():
    import subprocess
    import sys

    for module, forbidden in [
        (
            "retrieve",
            (
                "bench.verify",
                "bench.study2.qualify",
                "bench.study2.score",
                "bench.development",
            ),
        ),
        (
            "score",
            (
                "bench.study2.retrieve",
                "doppelbug.pipeline",
                "doppelbug.match",
                "doppelbug.fingerprint",
            ),
        ),
        (
            "report",
            (
                "bench.verify",
                "doppelbug.worker",
                "bench.study2.run",
                "doppelbug.pipeline",
            ),
        ),
    ]:
        subprocess.run(
            [
                sys.executable,
                "-c",
                f"import sys, bench.study2.{module}; assert not set({forbidden!r}).intersection(sys.modules)",
            ],
            check=True,
        )
    proc = subprocess.run(
        [sys.executable, "-m", "bench.study2.run", "--split", "heldout"],
        check=False,
        capture_output=True,
    )
    assert proc.returncode == 2 and b"unrecognized arguments" in proc.stderr


@pytest.mark.target("pandas", "multiple")
def test_disposable_run(tmp_path, monkeypatch):
    import time

    from bench.study2 import run
    from bench.study2.records import commit, read_checked
    from bench.study2.report import tables
    from bench.study2.score import score_all

    plan = {
        "methods": ["adaptive", "selected", "type"],
        "order": ["nul", "grouping"],
        "pairs": [["grouping", "nul", "test"]],
        "binding": "test",
        "matrix": [{}],
    }
    token = b"DBPRIVATE" + b"_disposable"
    monkeypatch.setattr(run, "source", lambda _: (token + b"\n43\n", (token,)))
    commit(tmp_path / "start", {"seconds": time.time()})
    commit(tmp_path / "preparation", {"selected": 1})
    (tmp_path / "0").mkdir()
    with pytest.raises(FileNotFoundError):
        score_all(tmp_path, plan)
    run.collect(tmp_path, plan)
    score_all(tmp_path, plan)
    evidence = read_checked(tmp_path / "evidence")
    counts = tables(plan, evidence)
    assert counts["outcomes"] == {
        "adaptive": ["interrupted", "refused"],
        "selected": ["refused", "refused"],
        "type": ["miss", "miss"],
    }
    assert not (tmp_path / "2" / "payload").exists()
    assert all("sha256" not in r for r in evidence["rows"] if r["method"] == "type")
    with pytest.raises(FileExistsError):
        commit(tmp_path / "closed", {})
