"""Blind matcher entry point, run once in a fresh interpreter per decision."""

import base64
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from bench.baselines import symptom_index
from bench.study2.records import require
from bench.study2.retrieve import choose, select_entry
from doppelbug import pipeline
from doppelbug.case import load
from doppelbug.catalog import Catalog, catalog
from doppelbug.export import (
    Observation,
    Operation,
    Reason,
    Symbol,
    Synthetic,
    canonical,
    digest,
)
from doppelbug.fingerprint import MISSING, Vector, identify, matrix, observe
from doppelbug.match import classes
from doppelbug.perturb import localize
from doppelbug.report import standalone
from doppelbug.validate import LIMITS, Panel, panels

type Record = dict[str, Any]


@dataclass(frozen=True)
class Active:
    tier: Catalog
    ids: list[int]
    vectors: list[Vector]

    def regenerate(self, index: int) -> bytes:
        require(index in self.ids)
        return self.tier.regenerate(index)

    def replay_id(self, key: str, index: int) -> str:
        require(index in self.ids)
        return self.tier.replay_id(key, index)

    def groups(self, vectors: list[Vector]) -> dict[Vector, list[int]]:
        require(vectors is self.vectors)
        return {
            v: [self.ids[i] for i in positions]
            for v, positions in classes(vectors).items()
        }


def decode(op: Operation, cache: Record) -> Active:
    tier = catalog(8)
    ids = cache["ids"]
    require(
        ids == sorted(set(ids))
        and ids
        and min(ids) >= 0
        and max(ids) < len(tier.hashes)
    )
    require(
        cache["binding"] == identify(op)
        and cache["digest"] == digest(canonical([tier.id, ids]))
    )
    vectors = [tuple(Observation.decode(o) for o in row) for row in cache["vectors"]]
    require(
        len(ids) == len(vectors) and all(len(v) == len(matrix(op)) for v in vectors)
    )
    return Active(tier, ids, vectors)


def baseline(op: Operation, source: bytes, active: Active, method: str) -> Record:
    selected = choose(active.vectors, op.symptom)[0] if method == "selected" else None
    initial = observe(op, [source])[0]
    row: Record = {"initial": asdict(initial), "observations": {}, "stage": "initial"}

    def lost(obs: Observation) -> str:
        if obs.outcome == Symbol.TIMEOUT:
            return "timeout"
        return Reason.INSUFFICIENT if obs.outcome in MISSING else Reason.NO_FAILURE

    if initial != op.symptom:
        return row | {"reason": lost(initial)}
    if method == "symptom":
        position = symptom_index([v[0] for v in active.vectors], initial)
    else:
        localized = localize(op, source, LIMITS["localization_trials"])
        if len(localized) > 1 << 20:
            return row | {"stage": "localization", "reason": Reason.INSUFFICIENT}
        extra = {
            "selected": [] if selected is None else [selected],
            "strings": [1],
            "header": [4],
            "grouping_mark": [6],
            "two": [1, 6],
            "discovery": list(range(1, len(matrix(op)))),
        }[method]
        readings = {}
        row["stage"] = "discovery"
        for i in [0, *extra]:
            reading = observe(op, [localized], i)[0]
            row["observations"][str(i)] = asdict(reading)
            if reading.outcome in MISSING or (i == 0 and reading != op.symptom):
                return row | {"reason": lost(reading)}
            readings[i] = reading
        position = select_entry(
            active.vectors, [len(active.regenerate(i)) for i in active.ids], readings
        )
    if position is None:
        return row | {"reason": Reason.MISS}
    index = active.ids[position]
    Path("submission").write_bytes(active.regenerate(index))
    return row | {"reason": "submitted", "index": index, "stage": "proposal"}


def product(op: Operation, active: Active) -> Record:
    calls = []
    validation = []

    def read(operation: Operation, inputs: list[bytes], coordinate: int = 0) -> Vector:
        observations = observe(operation, inputs, coordinate)
        calls.append((coordinate, asdict(observations[0])))
        return observations

    def panel(operation: Operation, inputs: list[bytes]) -> list[Panel]:
        checks = panels(operation, inputs)
        validation.append([asdict(p) for p in checks])
        return checks

    # Only this one-shot process changes the pipeline's imported bindings.
    # The production search and decision still receive original catalog IDs.
    def restricted(tier: int) -> Active:
        require(tier == active.tier.tier)
        return active

    def public_index(operation: Operation, tier: Active) -> list[Vector]:
        require(operation == op and tier is active)
        return active.vectors

    vars(pipeline).update(
        catalog=restricted,
        public_index=public_index,
        classes=active.groups,
        observe=read,
        panels=panel,
    )
    report = Path("report")
    summary = pipeline.reproduce(Path("case.toml"), report)
    require([i for i, _ in calls[1:]] == list(summary.trace))
    decision = summary.decision
    row = asdict(decision) | {
        "id": summary.identifier,
        "trace": summary.trace,
        "initial": calls[0][1],
        "observations": {str(i): reading for i, reading in calls[1:]},
        "validation": validation,
    }
    if decision.reason == Reason.ACCEPT:
        script = (report / "repro.py").read_bytes()
        match = re.search(rb'csv_bytes = base64.b64decode\("([^"]+)"\)', script)
        if not match:
            return row | {"stage": "delivery", "artifact": "broken"}
        payload = base64.b64decode(match[1], validate=True)
        Path("submission").write_bytes(payload)
        return row | {
            "stage": "delivery",
            "artifact": "valid"
            if script == standalone(op, Synthetic(payload))
            else "broken",
            "replay": "passed",
        }
    stage = (
        "verification"
        if decision.reason == Reason.REPLAY
        else "validation"
        if validation
        else "discovery"
        if summary.trace
        else "initial"
        if decision.reason == Reason.NO_FAILURE
        else "localization"
    )
    return row | {"stage": stage}


if __name__ == "__main__":
    operation, content = load(Path("case.toml"))
    raw = Path("active").read_bytes()
    require(digest(raw) == sys.argv[2])
    candidates = decode(operation, json.loads(raw))
    method = sys.argv[1]
    evidence = (
        product(operation, candidates)
        if method == "full"
        else baseline(operation, content, candidates, method)
    )
    sys.stdout.buffer.write(canonical(evidence))
