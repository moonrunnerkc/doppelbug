"""Reconstruct decisions and observed gates without launching readers."""

import argparse
import json
from collections import Counter
from itertools import combinations
from statistics import median

from bench.study2.records import read_checked, require
from bench.study3.plan import BASE, METHODS, RUN, SYMPTOM, Record, checked, family
from doppelbug.catalog import Catalog
from doppelbug.export import Reason, canonical, digest

MISSING = {"unknown", "timeout", "crash"}


def symbol(reading: Record) -> list[str | int]:
    return [reading["outcome"], reading["differences"]]


def check_cache(
    prepared: Record, view: Record, plan: Record, audit: Record
) -> dict[int, list[list[str | int]]]:
    cache = prepared["cache"]
    require(
        cache["ids"] == view["ids"]
        and cache["binding"] == plan["binding"]
        and cache["digest"] == view["digest"]
    )
    vectors = dict(zip(cache["ids"], cache["vectors"], strict=True))
    for i, v in vectors.items():
        require(
            len(v) == len(plan["matrix"])
            and v[0] == symbol(audit["entries"][i]["initial"])
        )
    eligible = [v for v in vectors.values() if v[0] == symbol(SYMPTOM)]
    gains = [
        sum(
            a != b
            for a, b in combinations(
                [v[k] for v in eligible if v[k][0] not in MISSING], 2
            )
        )
        for k in range(1, len(plan["matrix"]))
    ]
    ties = [k for k, gain in enumerate(gains, 1) if gain == max(gains)]
    require(
        prepared["counts"] == gains
        and prepared["ties"] == ties
        and prepared["selected"] == ties[0]
    )
    return vectors


def survivors(row: Record, vectors: dict[int, list[list[str | int]]]) -> list[int]:
    full = row["job"]["method"] == "full"
    observations = {int(k): symbol(r) for k, r in row["observations"].items()}
    if not full:
        observations.setdefault(0, symbol(row["initial"]))
    return [
        i
        for i, v in vectors.items()
        if (not full or all(o[0] not in MISSING for o in v))
        and all(v[k] == obs for k, obs in observations.items())
    ]


def validated(row: Record, matches: list[int]) -> list[int]:
    (source,), panels = row["validation"]
    invariants = source["invariants"]
    require(
        True in invariants
        and False in invariants
        and sum(i is not None for i in invariants) >= 3
    )
    require(len(source["reserved"]) == 5 and all(p["reserved"] for p in panels))
    return [i for i, p in zip(matches, panels, strict=True) if p == source]


def refusal(row: Record, matches: list[int]) -> str:
    reason = row["reason"]
    if reason == Reason.MISS:
        require(not matches)
    elif reason == Reason.VALIDATION:
        require(bool(matches) and not validated(row, matches))
    else:
        require(
            reason
            in {
                "ineligible",
                "interrupted",
                "timeout",
                "infrastructure",
                "unsupported",
                Reason.REPLAY,
                Reason.BUDGET,
                Reason.AMBIGUOUS,
                Reason.INSUFFICIENT,
                Reason.NO_FAILURE,
            }
        )
        return str(reason)
    return "refused"


def outcome(check: Record, name: str) -> str:
    label = family(check)
    if label == name:
        if "original" in check and family(check["original"]) != name:
            return (
                "unresolved"
                if family(check["original"]) in ("dual", "excluded")
                else "recovery"
            )
        return "correct"
    if label == "neither":
        return "miss"
    if label in ("grouping", "nul"):
        return "wrong"
    return "unresolved"


def classify(
    row: Record,
    check: Record,
    name: str,
    vectors: dict[int, list[list[str | int]]],
    tier: Catalog,
    plan: Record,
    selected: int,
    audit: Record,
) -> str:
    method = row["job"]["method"]
    require(check["submitted"] == (row["sha256"] is not None))
    if row.get("artifact") == "broken":
        return "delivery_failure"
    if row["reason"] not in (
        Reason.MISS,
        Reason.VALIDATION,
        Reason.ACCEPT,
        "submitted",
    ):
        require(not check["submitted"])
        return refusal(row, [])
    require(row["initial"] == SYMPTOM)
    readings = row["observations"]
    require(all(o["outcome"] not in MISSING for o in readings.values()))
    if method == "full":
        require(sorted(row["trace"]) == sorted(map(int, readings)))
        if row["reason"] != Reason.MISS:
            require(len(readings) == len(plan["matrix"]) and readings["0"] == SYMPTOM)
    else:
        extra = {
            "strings": [1],
            "header": [4],
            "grouping_mark": [6],
            "two": [1, 6],
            "selected": [selected],
            "discovery": list(range(1, len(plan["matrix"]))),
        }
        require(
            sorted(map(int, readings))
            == ([] if method == "symptom" else [0, *extra[method]])
        )
        if readings:
            require(readings["0"] == SYMPTOM)
    matches = survivors(row, vectors)
    if not check["submitted"]:
        return refusal(row, matches)
    index = row["index"]
    require(index in matches)
    if method == "full":
        require(
            row["level"] == 2
            and row["reason"] == Reason.ACCEPT
            and row["artifact"] == "valid"
            and row["replay"] == "passed"
        )
        require(row["id"] == tier.replay_id(plan["binding"], index))
        original = check["original"]
        require(
            original["sha256"] == tier.hashes[index]
            and digest(bytes.fromhex(check["hex"])) == row["sha256"]
        )
        if not original["matches"]:
            return "unresolved"
        matches = validated(row, matches)
        require(row["count"] == len(matches))
    else:
        require(row["reason"] == "submitted" and row["sha256"] == tier.hashes[index])
        original = check
    if family(original) not in ("dual", "excluded"):
        require(original["endpoints"] == audit["entries"][index]["endpoints"])
    expected = (
        min(matches)
        if method == "symptom"
        else min(matches, key=lambda i: (len(tier.regenerate(i)), i))
    )
    require(index == expected)
    return outcome(check, name)


def summarize(entries: list[Record]) -> Record:
    counts = Counter(e["outcome"] for e in entries)
    submitted = sum(e["submitted"] for e in entries)
    wrong = counts["wrong"] + counts["miss"]
    unknown = sum(
        e["submitted"] and e["outcome"] in ("unresolved", "delivery_failure")
        for e in entries
    )
    return {
        "trials": len(entries),
        "submitted": submitted,
        "counts": dict(counts),
        "incorrect_bounds": [wrong, wrong + unknown],
        "unscored": sum(e["unscored"] for e in entries),
    }


def tables(plan: Record, evidence: Record) -> Record:
    prepared = evidence["preparation"]
    rows = evidence["rows"]
    require(
        evidence["seal"]
        == {
            "plan": digest(canonical(plan)),
            "preparation": digest(canonical(prepared)),
            "decisions": digest(canonical(rows)),
        }
    )
    require([row["job"] for row in rows] == plan["schedule"])
    audit = read_checked(BASE / "audit.json")
    tier = Catalog.generate(8)
    views = {v["digest"]: v for v in plan["views"]}
    require(set(views) == set(prepared))
    caches = {k: check_cache(prepared[k], v, plan, audit) for k, v in views.items()}
    labels = {}
    entries = []
    gates: dict[int, Record] = {}
    for row, check in zip(rows, evidence["checks"], strict=True):
        job = row["job"]
        slot, key, method = job["slot"], job["view"], job["method"]
        name = plan["sources"][slot]["name"]
        removed = views[key]["withdrawn"]
        role = "base" if not removed else "absent" if removed == name else "control"
        vectors = caches[key]
        label = classify(
            row, check, name, vectors, tier, plan, prepared[key]["selected"], audit
        )
        require((label != "ineligible") == job["eligible"])
        labels[slot, role, method] = label
        if not job["eligible"]:
            continue
        unscored = any(
            v in ("timeout", "worker")
            for pair in check.get("endpoints", {}).values()
            for v in pair
        )
        entries.append(
            {
                "slot": slot,
                "method": method,
                "role": role,
                "outcome": label,
                "submitted": check["submitted"],
                "unscored": unscored,
                "ms": row.get("ms"),
                "peak": row.get("peak_bytes"),
                "probes": len(row.get("observations", {})),
            }
        )
        if (
            role == "absent"
            and method in ("selected", "discovery", "full")
            and row.get("observations")
        ):
            rivals = {
                i
                for i, v in vectors.items()
                if v[0] == symbol(SYMPTOM)
                and audit["entries"][i]["label"] not in (name, "neither")
            }
            gate = gates.setdefault(slot, {"initial": len(rivals), "reserved": None})
            matches = survivors(row, vectors)
            gate[method] = [len(matches), len(rivals.intersection(matches))]
            if (
                method == "full"
                and row.get("validation")
                and row["reason"] in (Reason.ACCEPT, Reason.VALIDATION)
            ):
                supported = validated(row, matches)
                gate["reserved"] = [len(supported), len(rivals.intersection(supported))]
    output: Record = {
        "gates": gates,
        "preparation": {
            k: {a: b for a, b in p.items() if a != "cache"} for k, p in prepared.items()
        },
        "scoring_ms": evidence["scoring_ms"],
        "elapsed_seconds": evidence["elapsed_seconds"],
    }
    for cohort, primary in (("primary", True), ("sensitivity", False)):
        methods = {}
        for method in METHODS:
            subset = [
                e
                for e in entries
                if e["method"] == method and (e["slot"] < 2) == primary
            ]
            groups = {
                role: summarize([e for e in subset if e["role"] == role])
                for role in ("base", "absent", "control")
            }
            times = [e["ms"] for e in subset if e["ms"] is not None]
            methods[method] = groups | {
                "median_ms": median(times) if times else None,
                "total_ms": sum(times),
                "peak_bytes": max(
                    (e["peak"] for e in subset if e["peak"]), default=None
                ),
                "probes": dict(Counter(e["probes"] for e in subset)),
            }
        output[cohort] = methods
    output["paired"] = [
        [
            labels[i, "base", m] == "correct" and labels[i, "absent", m] == "refused"
            for m in ("full", "selected")
        ]
        for i in (0, 1)
    ]
    output["warm_ms"] = sum(e["ms"] or 0 for e in entries)
    output["differences"] = [
        [slot, role, method, label, labels[slot, role, "full"]]
        for (slot, role, method), label in labels.items()
        if label != labels[slot, role, "full"]
    ]
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--local", action="store_true")
    path = RUN / "evidence" if parser.parse_args().local else BASE / "evidence.json"
    print(json.dumps(tables(checked(), read_checked(path)), indent=2))
