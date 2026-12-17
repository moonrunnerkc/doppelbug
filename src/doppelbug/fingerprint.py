from __future__ import annotations

import itertools
from dataclasses import asdict
from pathlib import Path

from doppelbug.case import operations
from doppelbug.envs import SPECS, profile, profile_set
from doppelbug.export import (
    Failure,
    Observation,
    Operation,
    Rejected,
    Symbol,
    canonical,
    digest,
)
from doppelbug.worker import run
from doppelbug.worker.protocol import MAX_BATCH

type Vector = tuple[Observation, ...]
MISSING = {Symbol.UNKNOWN, Symbol.TIMEOUT, Symbol.CRASH}


def matrix(op: Operation) -> list[dict[str, object]]:
    library = SPECS[op.profile]["library"]
    settings: dict[str, object] = dict(op.settings)
    probes: list[dict[str, object]] = []
    if library == "pandas" and op.engine != "pyarrow":
        probes = [
            {"dtype": "str"},
            {"keep_default_na": False},
            {"quoting": 3},
            {"header": None},
            {"decimal": ","},
            {"thousands": ","},
            {"thousands": "\u202f"},
            {"decimal": "\u066b"},
        ]
        if op.engine == "c":
            probes.append({"low_memory": False})
    elif library == "polars":
        probes.extend({"infer_schema_length": n} for n in (0, 1, 10, None))
        probes += [{"has_header": False}]
    elif library == "duckdb":
        probes = [{"sample_size": -1}, {"sample_size": 2048}, {"all_varchar": True}]
    else:
        probes = [{"sep": s} for s in (",", ";", "|", "\t")]
    ordered = [settings]
    for extra in probes:
        candidate = settings | extra
        if candidate not in ordered:
            ordered.append(candidate)
    return ordered


def binding(op: Operation, environment: str) -> str:
    package = Path(__file__).parent
    sources = {
        file.name: digest(file.read_bytes()) for file in sorted(package.glob("*.py"))
    }
    sources["thresholds.toml"] = digest((package / "thresholds.toml").read_bytes())
    return digest(canonical([1, environment, asdict(op), matrix(op), sources]))


def identify(op: Operation) -> str:
    return binding(op, profile_set([profile(op.profile)]))


def resolve_operation(identifier: str) -> Operation:
    for name in SPECS:
        env = profile_set([profile(name)])
        for op in operations(name):
            if binding(op, env) == identifier:
                return op
    raise Rejected(Failure.REPLAY)


def observe(op: Operation, inputs: list[bytes], coordinate: int = 0) -> Vector:
    options = matrix(op)[coordinate]
    readings: list[Observation] = []
    for batch in itertools.batched(inputs, MAX_BATCH):
        readings.extend(
            run(
                op.profile, op.engine, options, list(batch), compare=bool(op.reference)
            ).observations
        )
    return tuple(readings)


def exhaustive(op: Operation, inputs: list[bytes]) -> list[Vector]:
    return list(
        zip(*(observe(op, inputs, i) for i in range(len(matrix(op)))), strict=True)
    )


def replay(identifier: str) -> Observation:
    from doppelbug.catalog import parse_id

    manifest, key, index = parse_id(identifier)
    op = resolve_operation(key)
    return observe(op, [manifest.regenerate(index)])[0]
