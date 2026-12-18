"""Independent common-profile checks on previously verified development cases."""

import json
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from itertools import combinations
from typing import Any

from bench.privateworld import embed
from bench.verify import ABSENT, CONTROL, TRANSITION, record, score
from doppelbug.case import SYMPTOMS
from doppelbug.disclosure import scan
from doppelbug.envs import profile
from doppelbug.export import Failure, Operation, Rejected, Verdict, canonical
from doppelbug.worker import run

FAMILIES = ("grouping", "nul")
OPTIONS = {"sep": ";", "thousands": ","}
OP = Operation(
    "pandas302", "c", "python", tuple(sorted(OPTIONS.items())), SYMPTOMS["dtype_value"]
)


def specification(name: str) -> dict[str, Any]:
    if name not in FAMILIES:
        raise Rejected(Failure.CONFIG)
    spec, _ = record(name)
    return dict(
        spec,
        affected=OP.profile,
        kwargs=dict(OP.settings),
        locks=[f"envs/locks/{OP.profile}.lock", spec["locks"][1]],
    )


def source(name: str) -> tuple[bytes, tuple[bytes, ...]]:
    return embed(CONTROL[name][-1], OPTIONS["sep"])


@dataclass(frozen=True)
class Family:
    key: str
    fix: str
    operation: Operation
    environment: str
    verified: bool
    rival: str
    exclusion: tuple[Verdict, Verdict]


def eligible(a: Family, b: Family) -> bool:
    return (
        a.key != b.key
        and a.fix != b.fix
        and a.verified
        and b.verified
        and a.operation == b.operation
        and a.environment == b.environment
        and (a.rival, b.rival) == (b.key, a.key)
        and a.exclusion == b.exclusion == ABSENT
    )


type Edge = tuple[str, str, str]


def select(edges: Iterable[Edge]) -> tuple[Edge, ...]:
    ordered = sorted(set(edges))
    for size in range(min(6, len(ordered)), 0, -1):
        for matching in combinations(ordered, size):
            if len({key for a, b, _ in matching for key in (a, b)}) == 2 * size:
                return matching
    return ()


def qualify() -> dict[str, Any]:
    families = []
    checks = {}
    for name, rival in (FAMILIES, FAMILIES[::-1]):
        spec = specification(name)
        _, public = record(name)
        embedded, registry = source(name)
        if not all(token in embedded for token in registry):
            raise Rejected(Failure.CONFIG)
        readings = run(
            OP.profile, OP.engine, dict(OP.settings), [embedded], compare=True
        )
        symptom = readings.observations[0]
        endpoints = score(spec, [public, embedded, *CONTROL[name]])
        exclusion = score(specification(rival), [embedded])[0]
        verified = (
            endpoints == [TRANSITION, TRANSITION, ABSENT, ABSENT, TRANSITION]
            and symptom == OP.symptom
        )
        family = Family(
            name, spec["fix"], OP, profile(OP.profile).id, verified, rival, exclusion
        )
        families.append(family)
        checks[name] = {
            **asdict(family),
            "observed": asdict(symptom),
            "fixed": spec["fixed"],
            "checks": dict(
                zip(
                    ("public", "embedded", "ordinary", "unrelated", "fresh"),
                    endpoints,
                    strict=True,
                )
            ),
        }
        scan(canonical(checks), registry)
    edges = [
        (a.key, b.key, a.environment)
        for a, b in combinations(families, 2)
        if eligible(a, b)
    ]
    return {"families": checks, "edges": edges, "selected": select(edges)}


if __name__ == "__main__":
    print(json.dumps(qualify(), indent=2, sort_keys=True))
