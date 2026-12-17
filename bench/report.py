"""Read-only computation. Never start a parser or a matcher from this module."""

import json
import tomllib
from collections import Counter
from pathlib import Path

from bench.integrity import checked_verdict, method_inventory, run_key
from doppelbug.export import Failure, Rejected, digest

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


def saved_rows(root, verified):
    freeze = root / "FREEZE.toml"
    loose = root / "pilot-results.json"
    if loose.exists() or loose.is_symlink() or freeze.is_symlink():
        raise Rejected(Failure.CONFIG)
    if not freeze.exists():
        return [], 0
    metadata = tomllib.loads(freeze.read_text())
    lock = root / "METHOD.json"
    key = run_key(metadata.get("method_sha256"), metadata.get("inventory_sha256"))
    inventory = method_inventory(root.parent)
    if (
        not 8 <= verified <= 12
        or lock.is_symlink()
        or lock.read_bytes() != inventory
        or digest(inventory) != metadata["method_sha256"]
    ):
        raise Rejected(Failure.CONFIG)
    run = root.parent / ".doppelbug/ledger" / key
    if run.resolve() != run.absolute():
        raise Rejected(Failure.CONFIG)
    if not run.exists():
        return [], 0
    allowed = {"claim", "count", *map(str, range(N))}
    if (
        (run / "claim").is_symlink()
        or (run / "count").is_symlink()
        or (run / "claim").read_bytes() != key.encode()
        or (run / "count").read_bytes() != str(N).encode()
        or any(p.name not in allowed for p in run.iterdir())
    ):
        raise Rejected(Failure.CONFIG)
    rows = []
    libraries = Counter()
    interrupted = 0
    for index in range(N):
        case = run / str(index)
        if case.is_symlink() or (case.exists() and not case.is_dir()):
            raise Rejected(Failure.CONFIG)
        if not case.exists():
            continue
        if (case / "complete").is_symlink():
            raise Rejected(Failure.CONFIG)
        if not (case / "complete").exists():
            interrupted += 1
            continue
        row = json.loads(checked_verdict(case))
        if (
            not isinstance(row, dict)
            or row.get("index") != index
            or row.get("library") not in ("pandas", "polars", "duckdb", "pyarrow")
        ):
            raise Rejected(Failure.CONFIG)
        libraries[row["library"]] += 1
        if row.get("designated_mac") is not True:
            row["warm_ms"] = None
        rows.append(row)
    if max(libraries.values(), default=0) > 18 or (
        len(rows) == N and len(libraries) < 3
    ):
        raise Rejected(Failure.CONFIG)
    return rows, interrupted


def report():
    root = Path(__file__).parent
    try:
        development = json.loads((root / "verification.json").read_bytes())
        if not isinstance(development, dict) or not all(
            isinstance(item, dict) and type(item.get("verified")) is bool
            for item in development.values()
        ):
            raise Rejected(Failure.CONFIG)
        verified = sum(item["verified"] for item in development.values())
        rows, interrupted = saved_rows(root, verified)
        summary = compute(rows)
        summary["interrupted"] = interrupted
        summary["completed"] = len(rows)
        if (root / "FREEZE.toml").is_file():
            summary["enrolled"] = N
        summary["development_verified"] = verified
    except (Rejected, OSError, ValueError, RecursionError):
        summary = {"status": "INVALID", "denominator": N}
    return summary
