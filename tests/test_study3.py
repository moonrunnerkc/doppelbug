import pytest

from bench.study3.audit import disposition, endpoints
from bench.verify import ABSENT, TRANSITION


@pytest.mark.target("pandas", "multiple")
def test_bad_rows_do_not_label_neighbors():
    checks = endpoints(
        [
            b"a\n43 ,\n",
            b"a\n\xff\n",
            b'a\n"unclosed',
            b"a;b\n43 ,;16\x00q\n",
            b"a\n4\n",
            b"a\n15\x00r\n",
        ]
    )
    assert list(map(disposition, checks)) == [
        "grouping",
        "excluded",
        "excluded",
        "dual",
        "neither",
        "nul",
    ]
    assert (
        disposition({"grouping": TRANSITION, "nul": ["mixed", "correct"]}) == "excluded"
    )
    assert disposition({"grouping": ABSENT, "nul": ["worker", "worker"]}) == "excluded"


def test_census_and_withdrawal():
    from copy import deepcopy

    from bench.study3.plan import BASE, read_checked, views
    from doppelbug.catalog import Catalog
    from doppelbug.export import Rejected

    audit = read_checked(BASE / "audit.json")
    tier = Catalog.generate(8)
    base, left, right = views(audit, tier)
    assert len(set(tier.hashes)) < 256
    assert len(audit["groups"]["nul"]) > 1
    for key, withdrawal in (("grouping", left), ("nul", right)):
        assert set(base["ids"]) - set(withdrawal["ids"]) == set(audit["groups"][key])
    broken = deepcopy(audit)
    broken["entries"][audit["groups"]["nul"][0]]["label"] = "grouping"
    with pytest.raises(Rejected):
        views(broken, tier)
    for i in audit["groups"]["grouping"]:
        audit["entries"][i]["initial"]["differences"] = 0
    with pytest.raises(Rejected):
        views(audit, tier)


@pytest.mark.target("pandas", "3.0.2")
def test_adapter_parity_and_case_order(tmp_path):
    from bench.development import attempt, write_case
    from bench.study3.matcher import decode
    from bench.study3.run import OP, measure, prepare
    from doppelbug.export import Rejected

    cache = prepare(list(range(256)))["cache"]
    with pytest.raises(Rejected):
        decode(OP, cache | {"ids": cache["ids"][1:], "vectors": cache["vectors"][1:]})
    spec = {"affected": OP.profile, "kwargs": dict(OP.settings)}
    token = b"DBPRIVATE" + b"_disposable"
    examples = [token + b"\n89 ,\n", token + b"\n123\n"]
    for i, content in enumerate(examples):
        write_case(tmp_path, spec, content)
        expected, payload = attempt(tmp_path, f"check{i}", (token,))
        actual, submitted = measure("full", cache, content, (token,))
        assert actual["report_sha256"] == expected["report_sha256"]
        assert submitted == payload

    def order(sequence):
        return {
            case: measure("selected", cache, case, (token,))[1] for case in sequence
        }

    assert order(examples) == order(reversed(examples))


def test_noncontiguous_ids_and_false_lead():
    from bench.study3.matcher import Active
    from bench.study3.report import survivors
    from doppelbug.catalog import Catalog
    from doppelbug.export import Observation, Rejected, Symbol

    hit, other = Observation(Symbol.OK, 20), Observation(Symbol.OK)
    active = Active(
        Catalog.generate(8), [7, 42], [(hit, other, hit), (hit, other, other)]
    )
    assert active.groups(active.vectors)[hit, other, other] == [42]
    with pytest.raises(Rejected):
        active.regenerate(1)
    with pytest.raises(Rejected):
        active.replay_id("f" * 64, 1)
    from dataclasses import asdict

    row = {
        "job": {"method": "selected"},
        "initial": asdict(hit),
        "observations": {"0": asdict(hit), "1": asdict(other)},
    }
    vectors = {42: [["ok", 20], ["ok", 0], ["ok", 0]]}
    assert survivors(row, vectors) == [42]
    row["observations"]["2"] = asdict(hit)
    assert survivors(row, vectors) == []


def test_validation_collision_and_changed_trigger():
    from dataclasses import asdict, replace

    from bench.study3.report import outcome, refusal
    from doppelbug.decide import decide
    from doppelbug.export import Observation, Reason, Rejected, Symbol
    from doppelbug.validate import Panel

    hit = Observation(Symbol.OK, 20)
    source = Panel((True, False, True, None), (hit,) * 5)
    different = replace(source, reserved=(hit,) * 4 + (Observation(Symbol.OK),))
    reason = decide(
        source, {12: different}, lambda _: 3, lambda _: pytest.fail()
    ).reason
    assert reason == Reason.VALIDATION
    row = {"reason": reason, "validation": [[asdict(source)], [asdict(different)]]}
    assert refusal(row, [12]) == "refused"
    with pytest.raises(Rejected):
        refusal(row | {"validation": [[asdict(source)], [asdict(source)]]}, [12])
    first = {"endpoints": {"grouping": list(TRANSITION), "nul": list(ABSENT)}}
    second = {"endpoints": {"grouping": list(ABSENT), "nul": list(TRANSITION)}}
    assert outcome(first | {"original": second}, "grouping") == "recovery"
    assert outcome(second | {"original": first}, "grouping") == "wrong"


def test_interruption_and_worker_failure(tmp_path, monkeypatch):
    from bench.study3 import run
    from bench.study3.score import score_all
    from doppelbug.export import Failure, Rejected

    job = {"view": "v", "eligible": True, "method": "full"}
    with pytest.raises(FileNotFoundError):
        score_all(tmp_path, {"schedule": [job]})
    assert not (tmp_path / "scoring").exists()

    def failed(*args):
        raise Rejected(Failure.WORKER)

    monkeypatch.setattr(run, "measure", failed)
    args = job, {"digest": "v"}, b"", ()
    (tmp_path / "0").mkdir()
    assert run.attempt(tmp_path / "0", *args)["reason"] == "interrupted"
    assert run.attempt(tmp_path / "1", *args)["reason"] == "infrastructure"
    monkeypatch.setattr(run, "measure", lambda *args: pytest.fail())
    assert run.attempt(tmp_path / "1", *args)["reason"] == "infrastructure"
    with pytest.raises(Rejected):
        run.attempt(tmp_path / "1", job | {"method": "two"}, *args[1:])


def test_import_boundaries_and_read_only(tmp_path):
    import subprocess
    import sys

    for module, forbidden in [
        (
            "matcher",
            (
                "bench.study3.plan",
                "bench.study3.audit",
                "bench.study2.qualify",
                "bench.verify",
                "bench.study3.score",
            ),
        ),
        (
            "score",
            (
                "bench.study3.matcher",
                "bench.study3.run",
                "doppelbug.pipeline",
                "doppelbug.select",
                "doppelbug.match",
            ),
        ),
        (
            "report",
            (
                "doppelbug.worker",
                "bench.study3.run",
                "bench.study3.score",
                "bench.study3.matcher",
                "bench.verify",
            ),
        ),
    ]:
        subprocess.run(
            [
                sys.executable,
                "-c",
                f"import sys,bench.study3.{module}; assert not set({forbidden!r}).intersection(sys.modules)",
            ],
            check=True,
        )


def test_schedule_and_evidence_integrity(tmp_path):
    from bench.study2.records import commit, read_checked
    from bench.study3.plan import manifest, schedule
    from bench.study3.report import tables
    from doppelbug.export import Rejected

    plan = manifest("test")
    assert len(plan["schedule"]) == 192
    with pytest.raises(Rejected):
        schedule(plan["sources"], plan["views"] * 2)
    path = tmp_path / "evidence"
    commit(path, {"seal": {}, "rows": []})
    path.chmod(0o600)
    path.write_bytes(path.read_bytes().replace(b"seal", b"swap"))
    with pytest.raises(Rejected):
        read_checked(path)
    with pytest.raises(Rejected):
        tables(plan, {"preparation": {}, "rows": [], "seal": {}})


@pytest.mark.target("pandas", "multiple")
def test_disposable_closure_and_analysis(tmp_path, monkeypatch):
    import time

    from bench.study2.records import commit, read_checked
    from bench.study3 import run
    from bench.study3.plan import manifest
    from bench.study3.report import tables
    from bench.study3.score import score_all
    from doppelbug.export import Rejected

    plan = manifest("disposable")
    from bench.study3.tally import tally

    plan["sources"] = plan["sources"][:2]
    plan["schedule"] = plan["schedule"][:48]
    for i, job in enumerate(plan["schedule"]):
        if (
            job["method"] == "symptom"
            and job["view"] == plan["views"][0]["digest"]
            and not job["slot"]
        ):
            submitted = i
        else:
            (tmp_path / str(i)).mkdir()
    token = b"DBPRIVATE" + b"_synthetic"
    monkeypatch.setattr(run, "fixture", lambda *args: (token + b"\n34 ,\n", (token,)))
    commit(tmp_path / "start", {"seconds": time.time()})
    run.collect(tmp_path, plan)
    score_all(tmp_path, plan)
    evidence = read_checked(tmp_path / "evidence")
    assert evidence["checks"][submitted]["submitted"]
    with pytest.raises(FileExistsError):
        score_all(tmp_path, plan)
    before = {p: p.stat().st_mtime_ns for p in tmp_path.rglob("*")}
    monkeypatch.setattr(run, "measure", lambda *args: pytest.fail())
    import subprocess

    monkeypatch.setattr(subprocess, "Popen", lambda *args, **kwargs: pytest.fail())
    assert tables(plan, evidence)["primary"]["symptom"]["base"]["counts"] == {
        "correct": 1,
        "interrupted": 1,
    }
    assert before == {p: p.stat().st_mtime_ns for p in tmp_path.rglob("*")}
    assert tally(plan, evidence)["paired"] == tables(plan, evidence)["paired"]
    evidence["rows"][submitted]["job"]["method"] = "full"
    with pytest.raises(Rejected):
        tables(plan, evidence)
