from bench.report import compute


def cohort():
    return [
        {
            "index": i,
            "adaptive": "correct" if i < 15 else "refusal",
            "type": "refusal",
            "layout": "refusal",
            "symptom": "wrong",
            "offline": True,
            "canary_clean": True,
            "warm_ms": 120000,
            "integrity": True,
        }
        for i in range(30)
    ]


def test_criteria():
    assert compute([])["status"] == "INCONCLUSIVE"
    assert compute(cohort()[:-1])["status"] == "INCONCLUSIVE"
    assert compute(cohort())["status"] == "PASS"
    for key, value, expected in [
        ("index", 1, "INVALID"),
        ("integrity", False, "INVALID"),
        ("adaptive", "wrong", "FAIL"),
        ("adaptive", "unresolved", "INCONCLUSIVE"),
        ("offline", False, "FAIL"),
        ("canary_clean", False, "FAIL"),
        ("warm_ms", 120001, "FAIL"),
        ("warm_ms", None, "INCONCLUSIVE"),
    ]:
        rows = cohort()
        rows[0][key] = value
        assert compute(rows)["status"] == expected


def test_ties_and_denominator():
    rows = cohort()
    for row in rows:
        row["layout"] = row["adaptive"]
        row["symptom"] = "refusal"
    rows[-1]["adaptive"] = "timeout"
    summary = compute(rows)
    assert summary["criteria"]["coverage"]["denominator"] == 30
    assert summary["criteria"]["utility"]["numerator"] == 2
    assert summary["methods"]["adaptive"]["timeout"] == 1
    assert summary["status"] == "FAIL"


def test_report_and_sealed_guard():
    import json
    import subprocess

    report = subprocess.check_output(["doppelbug", "bench", "report"])
    assert json.loads(report)["status"] == "INCONCLUSIVE"
    assert report == subprocess.check_output(["doppelbug", "bench", "report"])
    denied = subprocess.run(
        ["doppelbug", "bench", "run", "--split", "heldout"],
        capture_output=True,
        check=False,
    )
    assert denied.returncode == 2 and denied.stderr == b"invalid_configuration\n"
