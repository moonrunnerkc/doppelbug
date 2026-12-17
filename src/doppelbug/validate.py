import tomllib
from dataclasses import dataclass
from pathlib import Path

from doppelbug.export import Operation
from doppelbug.fingerprint import MISSING, Vector, exhaustive, observe
from doppelbug.perturb import variants

LIMITS: dict[str, int] = tomllib.loads(
    Path(__file__).with_name("thresholds.toml").read_text()
)


@dataclass(frozen=True)
class Panel:
    invariants: tuple[bool | None, ...]
    reserved: Vector

    def sufficient(self) -> bool:
        return (
            sum(item is not None for item in self.invariants)
            >= LIMITS["minimum_invariants"]
            and True in self.invariants
            and False in self.invariants
            and len(self.reserved) == LIMITS["validation_count"]
            and all(item.outcome not in MISSING for item in self.reserved)
        )


def panels(op: Operation, inputs: list[bytes]) -> list[Panel]:
    sep = dict(op.settings).get("sep", ",")
    probes = [variants(content, sep) for content in inputs]
    available = [item for group in probes for item in group if item is not None]
    observations = iter(observe(op, available))
    output = []
    for group in probes:
        readings = [next(observations) if item is not None else None for item in group]
        if any(item is not None and item.outcome in MISSING for item in readings):
            output.append(Panel((), ()))
            continue
        signature = tuple(
            item == op.symptom if item is not None else None for item in readings[:4]
        )
        output.append(
            Panel(signature, tuple(item for item in readings[4:] if item is not None))
        )
    return output


def consistent(op: Operation, content: bytes, vector: Vector, panel: Panel) -> bool:
    return exhaustive(op, [content]) == [vector] and panels(op, [content]) == [panel]


def minimize(op: Operation, public: bytes, vector: Vector, panel: Panel) -> bytes:
    remaining = LIMITS["minimization_trials"]
    divisions = 2
    while len(public) > 1 and remaining > 0:
        size = (len(public) + divisions - 1) // divisions
        proposals = list(
            dict.fromkeys(
                public[:start] + public[start + size :]
                for start in range(0, len(public), size)
            )
        )[:remaining]
        remaining -= len(proposals)
        symptoms = observe(op, proposals)
        eligible = [
            candidate
            for candidate, reading in zip(proposals, symptoms, strict=True)
            if reading == op.symptom
        ]
        if eligible:
            vectors = exhaustive(op, eligible)
            exact = [
                entry
                for entry, fp in zip(eligible, vectors, strict=True)
                if fp == vector
            ]
            if exact:
                for candidate, validation in zip(exact, panels(op, exact), strict=True):
                    if validation == panel:
                        public = candidate
                        divisions = max(2, divisions - 1)
                        break
                else:
                    exact = []
                if exact:
                    continue
        if size == 1:
            break
        divisions = min(len(public), divisions * 2)
    return public
