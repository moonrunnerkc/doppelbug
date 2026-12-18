"""Check immutable deliveries before evaluating either predicate."""

import time
from pathlib import Path

from bench.study2.qualify import OP
from bench.study2.records import (
    commit,
    read_checked,
    remaining,
    require,
    save,
    submission,
)
from bench.study3.audit import endpoints
from bench.study3.plan import RUN, Record, checked
from doppelbug.catalog import catalog, parse_id
from doppelbug.export import canonical, digest
from doppelbug.worker import run


def closed(root: Path, plan: Record) -> tuple[list[Record], Record, Record]:
    seal = read_checked(root / "closed")
    prepared = read_checked(root / "preparation")
    rows = []
    for n, job in enumerate(plan["schedule"]):
        folder = root / str(n)
        require(not folder.is_symlink())
        row = read_checked(folder / "decision")
        require(row["job"] == job)
        submission(folder, row)
        rows.append(row)
    require(
        seal
        == {
            "plan": digest(canonical(plan)),
            "preparation": digest(canonical(prepared)),
            "decisions": digest(canonical(rows)),
        }
    )
    return rows, prepared, seal


def score_all(root: Path, plan: Record) -> None:
    start = time.monotonic_ns()
    rows, prepared, seal = closed(root, plan)
    tier = catalog(8)
    views = {v["digest"]: v["ids"] for v in plan["views"]}
    require(set(views) == set(prepared))
    for key, ids in views.items():
        cache = prepared[key]["cache"]
        require(
            cache["ids"] == ids
            and cache["digest"] == key
            and cache["binding"] == plan["binding"]
        )
    checks: list[Record] = []
    targets = []
    inputs = []
    originals = []
    for n, row in enumerate(rows):
        job = row["job"]
        payload = submission(root / str(n), row)
        check: Record = {"submitted": payload is not None}
        checks.append(check)
        if payload is None:
            require(row.get("index") is None or row.get("artifact") == "broken")
            continue
        index = row["index"]
        require(index in views[job["view"]])
        original = tier.regenerate(index)
        if job["method"] == "full":
            require(parse_id(row["id"]) == (tier, plan["binding"], index))
            require(
                row["reason"] == "accepted"
                and row["level"] == 2
                and row["replay"] == "passed"
            )
            check["hex"] = payload.hex()
            check["original"] = {"sha256": digest(original)}
            originals.append((original, check["original"]))
            targets.append(check["original"])
            inputs.append(original)
        else:
            require(payload == original and row["reason"] == "submitted")
        targets.append(check)
        inputs.append(payload)
    save(root / "scoring", b"")
    if originals:
        readings = run(
            OP.profile,
            OP.engine,
            dict(OP.settings),
            [item[0] for item in originals],
            compare=True,
        )
        for (_, entry), observation in zip(
            originals, readings.observations, strict=True
        ):
            entry["matches"] = observation == OP.symptom
    if inputs:
        for target, pair in zip(targets, endpoints(inputs), strict=True):
            target["endpoints"] = pair
    require(remaining(root) > 0)
    evidence = {
        "seal": seal,
        "preparation": prepared,
        "rows": rows,
        "checks": checks,
        "scoring_ms": round((time.monotonic_ns() - start) / 1e6),
        "elapsed_seconds": round(21600 - remaining(root), 2),
    }
    commit(root / "evidence", evidence)


if __name__ == "__main__":
    score_all(RUN, checked())
