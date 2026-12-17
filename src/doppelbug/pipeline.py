from pathlib import Path

from doppelbug.cache import public_index
from doppelbug.case import load
from doppelbug.catalog import catalog
from doppelbug.decide import decide
from doppelbug.export import (
    Decision,
    Failure,
    Observation,
    Reason,
    Rejected,
    Summary,
    Synthetic,
)
from doppelbug.fingerprint import MISSING, identify, matrix, observe, replay
from doppelbug.match import classes
from doppelbug.perturb import localize
from doppelbug.report import independent, publish
from doppelbug.select import search
from doppelbug.validate import LIMITS, consistent, minimize, panels


def reproduce(path: Path, destination: Path, *, adaptive: bool = True) -> Summary:
    op, content = load(path)
    key = identify(op)
    trace: tuple[int, ...] = ()

    def refuse(reason: Reason, level: int | None = None) -> Summary:
        summary = Summary(Decision(reason, level), trace)
        publish(destination, op, summary, None)
        return summary

    initial = observe(op, [content])[0]
    if initial.outcome in MISSING:
        raise Rejected(Failure.WORKER)
    if initial != op.symptom:
        return refuse(Reason.NO_FAILURE)
    localized = localize(op, content, LIMITS["localization_trials"])
    if len(localized) > 1 << 20 or not op.reference:
        return refuse(Reason.INSUFFICIENT)
    tier = catalog(LIMITS["tier"])
    groups = classes(public_index(op, tier))

    def probe(i: int) -> Observation:
        return observe(op, [localized], i)[0]

    vector, trace, reason = search(
        groups,
        probe,
        [LIMITS["probe_cost_ms"]] * len(matrix(op)),
        LIMITS["discovery_limit"],
        adaptive,
    )
    if reason or vector is None:
        return refuse(reason or Reason.INSUFFICIENT)
    if vector[0] != op.symptom:
        return refuse(Reason.NO_FAILURE)
    members = groups[vector]
    if len(members) > LIMITS["candidate_limit"]:
        return refuse(Reason.BUDGET, 1)
    expected = panels(op, [localized])[0]
    public = {i: tier.regenerate(i) for i in members}
    checks = dict(zip(members, panels(op, list(public.values())), strict=True))
    selected: Synthetic | None = None
    identifier: str | None = None

    def verify(index: int) -> bool:
        nonlocal selected, identifier
        original = public[index]
        candidate = minimize(op, original, vector, expected)
        replay_id = tier.replay_id(key, index)
        if replay(replay_id) != op.symptom or not consistent(
            op, candidate, vector, expected
        ):
            return False
        submission = Synthetic(candidate)
        if not independent(op, submission):
            return False
        selected, identifier = submission, replay_id
        return True

    decision = decide(expected, checks, lambda i: len(public[i]), verify)
    summary = Summary(decision, trace, identifier)
    publish(destination, op, summary, selected)
    return summary
