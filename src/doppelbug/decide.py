"""Only a complete, unique supported class with working replay can pass."""

from collections.abc import Callable

from doppelbug.export import Decision, Reason
from doppelbug.validate import LIMITS, Panel


def decide(
    source: Panel,
    candidates: dict[int, Panel],
    length: Callable[[int], int],
    verify: Callable[[int], bool],
) -> Decision:
    count = len(candidates)
    if count > LIMITS["candidate_limit"]:
        return Decision(Reason.BUDGET, 1)
    if not source.sufficient() or not count:
        return Decision(Reason.INSUFFICIENT, 1)
    supported = []
    for index, panel in candidates.items():
        if panel == source:
            supported.append(index)
        elif not panel.reserved:
            return Decision(Reason.INSUFFICIENT, 1)
    if not supported:
        return Decision(Reason.VALIDATION, 1)
    chosen = min(supported, key=lambda index: (length(index), index))
    if not verify(chosen):
        return Decision(Reason.REPLAY, 2, len(supported))
    return Decision(Reason.ACCEPT, 2, len(supported), chosen)
