"""Read-only computation. Never start a parser or a matcher from this module."""

import json
from collections import Counter
from pathlib import Path

METHODS = ("adaptive", "type", "layout", "symptom")
OUTCOMES = ("correct", "wrong", "unresolved", "refusal", "timeout", "infrastructure")
N = 30


def compute(rows):
    invalid = {"status": "INVALID", "denominator": N}
    if not isinstance(rows, list) or len(rows) > N:
        return invalid
    counts = {method: Counter() for method in METHODS}
    seen = set()
    offline = clean = fast = 0
    for row in rows:
        if (
            not isinstance(row, dict)
            or type(row.get("index")) is not int
            or row["index"] in seen
            or not 0 <= row["index"] < N
        ):
            return invalid
        seen.add(row["index"])
        if row.get("integrity") is not True:
            return invalid
        for method in METHODS:
            if row.get(method) not in OUTCOMES:
                return invalid
            counts[method][row[method]] += 1
        offline += row.get("offline") is True
        clean += row.get("canary_clean") is True
        elapsed = row.get("warm_ms")
        fast += type(elapsed) is int and 0 <= elapsed <= 120000
    totals = {}
    for method, counter in counts.items():
        totals[method] = {key: counter[key] for key in OUTCOMES}
        totals[method].update(
            attempts=len(rows), accepted=sum(counter[key] for key in OUTCOMES[:3])
        )
    primary = counts["adaptive"]
    wins = sum(primary["correct"] > counts[method]["correct"] for method in METHODS[1:])
    wins += primary["wrong"] < counts["symptom"]["wrong"]
    complete = len(rows) == N
    unresolved = any(c["unresolved"] or c["infrastructure"] for c in counts.values())

    def criterion(n, d, met, missing=False):
        return {
            "numerator": n,
            "denominator": d,
            "status": "INCONCLUSIVE"
            if not complete or missing
            else "PASS"
            if met
            else "FAIL",
        }

    checks = {
        "coverage": criterion(primary["correct"], N, primary["correct"] >= 15),
        "quality": criterion(
            primary["wrong"],
            totals["adaptive"]["accepted"],
            not primary["wrong"],
            bool(primary["unresolved"]) and not primary["wrong"],
        ),
        "utility": criterion(wins, 4, wins == 4, unresolved),
        "local": criterion(
            offline,
            N,
            offline == N,
            any(type(r.get("offline")) is not bool for r in rows),
        ),
        "privacy": criterion(
            clean,
            N,
            clean == N,
            any(type(r.get("canary_clean")) is not bool for r in rows),
        ),
        "performance": criterion(
            fast,
            N,
            fast == N,
            any(type(r.get("warm_ms")) is not int or r["warm_ms"] < 0 for r in rows),
        ),
    }
    statuses = {c["status"] for c in checks.values()}
    if any(r.get("canary_clean") is False for r in rows):
        verdict = "FAIL"
    elif "INCONCLUSIVE" in statuses or unresolved:
        verdict = "INCONCLUSIVE"
    elif "FAIL" in statuses:
        verdict = "FAIL"
    else:
        verdict = "PASS"
    return {
        "status": verdict,
        "criteria": checks,
        "methods": totals,
        "enrolled": len(rows),
        "denominator": N,
    }


def report():
    root = Path(__file__).parent
    development = json.loads((root / "verification.json").read_bytes())
    evidence = root / "pilot-results.json"
    summary = compute(json.loads(evidence.read_bytes()) if evidence.is_file() else [])
    summary["development_verified"] = sum(
        item["verified"] is True for item in development.values()
    )
    return summary
