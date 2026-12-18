"""Rebuild development counts from public evidence without running readers."""

import json
from collections import Counter
from typing import Any

from bench.study2.records import BASE, LOCK, PRODUCT, check_order, read_checked, require
from doppelbug.export import Reason, Verdict, canonical, digest

OUTCOMES = (
    "correct",
    "wrong",
    "miss",
    "unresolved",
    "refused",
    "unsupported",
    "timeout",
    "interrupted",
    "infrastructure",
)
UNKNOWN = {"unresolved", "timeout", "interrupted", "infrastructure"}
TRANSITION = [Verdict.FAIL, Verdict.PASS]
ABSENT = [Verdict.ABSENT, Verdict.ABSENT]


def classify(row: dict[str, Any], intended: str, rival: str) -> str:
    if not row["submitted"]:
        reason = row["reason"]
        if reason in ("timeout", "interrupted", "infrastructure", "unsupported"):
            return str(reason)
        require(reason in set(Reason) - {Reason.ACCEPT})
        return "refused"
    if "unscored" in row:
        require(row["unscored"] in ("timeout", "infrastructure"))
        return str(row["unscored"])
    if row["method"] in PRODUCT:
        require(
            row["reason"] == Reason.ACCEPT
            and row["level"] == 2
            and row["replay"] == "passed"
        )
        if not row["original"]["matches"]:
            return "unresolved"
    else:
        require(row["reason"] == "submitted")
    own, other = (row["endpoints"][key] for key in (intended, rival))
    if own == TRANSITION and other == ABSENT:
        return "correct"
    if other == TRANSITION and own == ABSENT:
        return "wrong"
    if own == other == ABSENT:
        return "miss"
    return "unresolved"


def paired(a: list[str], b: list[str]) -> dict[str, Any]:
    require(len(a) == len(b) and len(a) % 2 == 0)
    counts = [0] * 4
    complete = 0
    for i in range(0, len(a), 2):
        x, y = a[i : i + 2], b[i : i + 2]
        counts[2 * (x != ["correct"] * 2) + (y != ["correct"] * 2)] += 1
        complete += not UNKNOWN.intersection(x + y)
    p = len(a) // 2
    return {
        "both_adaptiveOnly_selectedOnly_neither": counts,
        "complete": complete,
        "pairs": p,
        "advantage": (counts[1] - counts[2]) / p if p else None,
    }


def tables(plan: dict[str, Any], evidence: dict[str, Any]) -> dict[str, Any]:
    require(evidence["plan"] == digest(canonical(plan)))
    rows = evidence["rows"]
    check_order(plan, rows)
    order = plan["order"]
    outcomes = {}
    methods = {}
    for method in plan["methods"]:
        entries = [row for row in rows if row["method"] == method]
        labels = [
            classify(row, order[i], order[i ^ 1]) for i, row in enumerate(entries)
        ]
        outcomes[method] = labels
        counts = Counter(labels)
        methods[method] = {
            "counts": [counts[k] for k in OUTCOMES],
            "submitted": sum(r["submitted"] for r in entries),
            "unscored": sum("unscored" in r for r in entries),
            "worst_wrong": counts["wrong"]
            + sum(
                r["submitted"] and label in UNKNOWN
                for r, label in zip(entries, labels, strict=True)
            ),
            "ms": [r.get("ms") for r in entries],
            "probes": [r.get("probes") for r in entries],
            "peak_bytes": [r.get("core_peak_bytes") for r in entries],
        }
    separation = {}
    for i in range(1, len(plan["matrix"])):
        readings = [
            r.get("observations", {}).get(str(i))
            for r in rows
            if r["method"] == f"fixed{i}"
        ]
        comparison = [0, 0, 0]
        for a, b in zip(readings[::2], readings[1::2], strict=True):
            if any(
                not r or r["outcome"] in {"timeout", "unknown", "crash"} for r in (a, b)
            ):
                comparison[2] += 1
            else:
                comparison[int(a == b)] += 1
        separation[i] = comparison
    return {
        "preparation": evidence["preparation"],
        "columns": OUTCOMES,
        "order": order,
        "outcomes": outcomes,
        "methods": methods,
        "separated_same_unavailable": separation,
        "paired": paired(outcomes["adaptive"], outcomes["selected"]),
    }


if __name__ == "__main__":
    print(
        json.dumps(
            tables(json.loads(LOCK.read_bytes()), read_checked(BASE / "evidence.json")),
            indent=2,
        )
    )
