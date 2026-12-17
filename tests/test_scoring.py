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


def test_unbound_rows_cannot_certify_a_pilot(tmp_path, monkeypatch):
    import json

    from bench import report

    monkeypatch.setattr(report, "__file__", str(tmp_path / "report.py"))
    (tmp_path / "verification.json").write_text("{}")
    (tmp_path / "pilot-results.json").write_text(json.dumps(cohort()))
    assert report.report()["status"] == "INVALID"


def test_read_only_claim_and_method_binding(tmp_path, monkeypatch):
    from bench import report
    from bench.integrity import claim, evaluate, method_inventory
    from doppelbug.export import canonical, digest

    bench = tmp_path / "bench"
    bench.mkdir()
    monkeypatch.setattr(report, "__file__", str(bench / "report.py"))
    for name in (
        "pyproject.toml",
        "uv.lock",
        "envs/profiles.toml",
        "docs/pilot.md",
        "docs/experiment_space.md",
        "bench/COLLECTION.md",
        "src/doppelbug/thresholds.toml",
        "src/doppelbug/cli.py",
        "envs/locks/example.lock",
        "tests/test_catalog.py",
        "bench/report.py",
        "bench/baselines/__init__.py",
        "bench/predicates/check.py",
        "bench/privateworld/__init__.py",
        *(f".doppelbug/catalog/tier-{tier}.json" for tier in (8, 12, 16)),
    ):
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"synthetic")
    (bench / "verification.json").write_bytes(
        canonical({str(i): {"verified": True} for i in range(8)})
    )
    lock = method_inventory(tmp_path)
    (bench / "METHOD.json").write_bytes(lock)
    method = digest(lock)
    inventory = digest(b"throwaway")
    (bench / "FREEZE.toml").write_text(
        f'method_sha256="{method}"\ninventory_sha256="{inventory}"\n'
    )
    ledger = tmp_path / ".doppelbug/ledger"
    ledger.mkdir(mode=0o700)
    assert report.report()["status"] == "INCONCLUSIVE"
    assert not list(ledger.iterdir())
    rows = cohort()

    def score(i, submission):
        return canonical(
            dict(
                rows[i],
                library=("polars", "duckdb", "pyarrow")[i % 3],
                designated_mac=True,
            )
        )

    with claim(ledger, method, inventory) as run:
        assert evaluate(run, 30, bytes, score) == (30, 0)
    assert report.report()["status"] == "PASS"
    assert report.report()["criteria"]["coverage"]["denominator"] == 30
    extra = bench / "unexpected.py"
    extra.touch()
    assert report.report()["status"] == "INVALID"
    extra.unlink()
    marker = run / "29/complete"
    content = marker.read_bytes()
    marker.unlink()
    partial = report.report()
    assert partial["status"] == "INCONCLUSIVE" and partial["interrupted"] == 1
    assert partial["enrolled"] == 30 and partial["completed"] == 29
    marker.write_bytes(content)
    (run / "1/verdict").write_bytes(b"{}")
    assert report.report()["status"] == "INVALID"
