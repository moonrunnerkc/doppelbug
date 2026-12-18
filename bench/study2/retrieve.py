"""One blind development submission. The only source is the current case."""

import sys
from dataclasses import asdict
from itertools import combinations
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from bench.baselines import layout_mask, symptom_index, type_mask
from doppelbug.cache import public_index
from doppelbug.case import load
from doppelbug.catalog import catalog
from doppelbug.export import Observation, Operation, Reason, Symbol, canonical
from doppelbug.fingerprint import MISSING, Vector, matrix, observe
from doppelbug.perturb import localize
from doppelbug.validate import LIMITS


def choose(vectors: list[Vector], symptom: Observation) -> tuple[int, list[int]]:
    eligible = [v for v in vectors if v[0] == symptom]
    counts = [
        sum(
            a != b
            for a, b in combinations(
                (v[i] for v in eligible if v[i].outcome not in MISSING), 2
            )
        )
        for i in range(1, len(vectors[0]))
    ]
    return 1 + counts.index(max(counts)), counts


def select_entry(
    vectors: list[Vector], lengths: list[int], readings: dict[int, Observation]
) -> int | None:
    if any(item.outcome in MISSING for item in readings.values()):
        return None
    matches = (
        i
        for i, v in enumerate(vectors)
        if all(v[k] == value for k, value in readings.items())
    )
    return min(matches, key=lambda i: (lengths[i], i), default=None)


def retrieve(
    op: Operation, content: bytes, method: str, selected: int
) -> tuple[dict[str, Any], bytes | None]:
    if method == "type":
        return {"reason": "submitted"}, type_mask(content, dict(op.settings)["sep"])
    if method == "layout":
        return {"reason": "submitted"}, layout_mask(content)
    initial = observe(op, [content])[0]
    if initial != op.symptom:
        if initial.outcome == Symbol.TIMEOUT:
            return {"reason": "timeout"}, None
        return {
            "reason": Reason.INSUFFICIENT
            if initial.outcome in MISSING
            else Reason.NO_FAILURE
        }, None
    tier = catalog(LIMITS["tier"])
    vectors = public_index(op, tier)
    readings: dict[int, Observation] = {}
    if method == "symptom":
        index = symptom_index([v[0] for v in vectors], op.symptom)
    else:
        localized = localize(op, content, LIMITS["localization_trials"])
        if len(localized) > 1 << 20:
            return {"reason": Reason.INSUFFICIENT}, None
        extra = (
            range(1, len(matrix(op)))
            if method == "discovery"
            else [
                selected if method == "selected" else int(method.removeprefix("fixed"))
            ]
        )
        readings[0] = observe(op, [localized])[0]
        if readings[0] == op.symptom:
            for i in extra:
                readings[i] = observe(op, [localized], i)[0]
        index = select_entry(
            vectors, [len(tier.regenerate(i)) for i in range(len(vectors))], readings
        )
    evidence = {
        "observations": {str(i): asdict(value) for i, value in readings.items()}
    }
    if any(item.outcome == Symbol.TIMEOUT for item in readings.values()):
        return evidence | {"reason": "timeout"}, None
    if any(item.outcome in MISSING for item in readings.values()):
        return evidence | {"reason": Reason.INSUFFICIENT}, None
    if readings and readings[0] != op.symptom:
        return evidence | {"reason": Reason.NO_FAILURE}, None
    if index is None:
        return evidence | {"reason": Reason.MISS}, None
    return evidence | {"reason": "submitted", "index": index}, tier.regenerate(index)


if __name__ == "__main__":
    operation, source = load(Path("case.toml"))
    evidence, submission = retrieve(operation, source, sys.argv[1], int(sys.argv[2]))
    if submission is not None:
        with Path("submission").open("xb") as output:
            output.write(submission)
    sys.stdout.buffer.write(canonical(evidence))
