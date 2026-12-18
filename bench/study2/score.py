"""Evaluate immutable submissions with no retrieval or product imports."""

import json
import time
from pathlib import Path
from typing import Any

from bench.study2.qualify import FAMILIES, OP, specification
from bench.study2.records import (
    LOCK,
    MASKS,
    PRODUCT,
    RUN,
    checked_rows,
    commit,
    read_checked,
    remaining,
    require,
    save,
    submission,
)
from bench.verify import score
from doppelbug.catalog import parse_id
from doppelbug.disclosure import scan
from doppelbug.export import Failure, Rejected, canonical, digest
from doppelbug.worker import run


def endpoints(content: bytes) -> dict[str, Any]:
    return {name: score(specification(name), [content])[0] for name in FAMILIES}


def evaluate(folder: Path, row: dict[str, Any], binding: str) -> dict[str, Any]:
    payload = submission(folder, row)
    evidence = row.copy()
    if row["method"] in MASKS:
        del evidence["sha256"]
    evidence["submitted"] = payload is not None
    if payload is None:
        return evidence
    try:
        evidence["endpoints"] = endpoints(payload)
        if row["method"] in PRODUCT:
            tier, key, index = parse_id(row["id"])
            require(key == binding and index == row["index"])
            original = tier.regenerate(index)
            reading = run(
                OP.profile, OP.engine, dict(OP.settings), [original], compare=True
            )
            evidence["original"] = {
                "matches": reading.observations == (OP.symptom,),
                "sha256": digest(original),
                "endpoints": endpoints(original),
            }
    except TimeoutError:
        evidence["unscored"] = "timeout"
    except Rejected as error:
        if error.reason != Failure.WORKER:
            raise
        evidence["unscored"] = "infrastructure"
    return evidence


def score_all(directory: Path, plan: dict[str, Any]) -> None:
    rows = checked_rows(directory, plan)
    for n, row in enumerate(rows):
        submission(directory / str(n), row)
    save(directory / "scoring", b"")
    start = time.monotonic_ns()
    verdicts = []
    for n, row in enumerate(rows):
        require(remaining(directory) > 0)
        verdict = evaluate(directory / str(n), row, plan["binding"])
        commit(directory / str(n) / "scored", verdict)
        verdicts.append(verdict)
    evidence = {
        "plan": digest(canonical(plan)),
        "preparation": read_checked(directory / "preparation"),
        "rows": verdicts,
        "scoring_ms": round((time.monotonic_ns() - start) / 1e6),
        "elapsed_seconds": round(6 * 3600 - remaining(directory), 2),
    }
    scan(canonical(evidence))
    commit(directory / "evidence", evidence)
    for n, row in enumerate(rows):
        if row["method"] in MASKS:
            (directory / str(n) / "payload").unlink(missing_ok=True)


if __name__ == "__main__":
    score_all(RUN, json.loads(LOCK.read_bytes()))
