"""Second paired tally from the endpoint arrays, independent of report.py."""

import json

from bench.study2.records import read_checked, require
from bench.study3.plan import BASE, Record, checked
from doppelbug.export import canonical, digest


def tally(plan: Record, saved: Record) -> Record:
    rows = saved["rows"]
    require(saved["seal"]["plan"] == digest(canonical(plan)))
    require(saved["seal"]["decisions"] == digest(canonical(rows)))
    require(saved["seal"]["preparation"] == digest(canonical(saved["preparation"])))
    require([row["job"] for row in rows] == plan["schedule"])
    removed = {v["digest"]: v["withdrawn"] for v in plan["views"]}
    passed = {}
    for row, check in zip(rows, saved["checks"], strict=True):
        job = row["job"]
        slot, method, key = job["slot"], job["method"], job["view"]
        if slot > 1 or method not in ("full", "selected"):
            continue
        name = plan["sources"][slot]["name"]
        other = "nul" if name == "grouping" else "grouping"
        if removed[key] == other:
            continue
        if removed[key] is None:
            correct = check.get("endpoints") == {
                name: ["failure", "correct"],
                other: ["not_applicable"] * 2,
            }
            if method == "full":
                correct = (
                    correct
                    and row["level"] == 2
                    and row.get("replay") == "passed"
                    and row["artifact"] == "valid"
                    and check["original"]["matches"]
                )
            passed[slot, method, 0] = correct
        else:
            declined = not check["submitted"] and row["sha256"] is None
            if row["reason"] == "no_candidate":
                probes = row["observations"]
                vectors = saved["preparation"][key]["cache"]["vectors"]
                declined = declined and all(
                    any(
                        v[int(k)] != [o["outcome"], o["differences"]]
                        for k, o in probes.items()
                    )
                    for v in vectors
                )
            elif row["reason"] == "validation_disagreed":
                (expected,), panels = row["validation"]
                declined = (
                    declined
                    and bool(panels)
                    and all(p != expected and p["reserved"] for p in panels)
                )
            else:
                declined = False
            passed[slot, method, 1] = declined
    directions = [
        [all(passed[i, m, j] for j in (0, 1)) for m in ("full", "selected")]
        for i in range(2)
    ]
    return {"paired": directions, "difference": sum(a - b for a, b in directions)}


if __name__ == "__main__":
    print(json.dumps(tally(checked(), read_checked(BASE / "evidence.json"))))
