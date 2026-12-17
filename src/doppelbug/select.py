"""Uniform prior over distinct complete vectors, independent of multiplicity."""

from collections import Counter
from collections.abc import Callable, Sequence
from decimal import Decimal, localcontext

from doppelbug.export import Observation, Reason
from doppelbug.fingerprint import MISSING, Vector


def choose(survivors: Sequence[Vector], remaining: list[int], costs: list[int]) -> int:
    def gain(i: int) -> Decimal:
        counts = Counter(fp[i] for fp in survivors)
        n = Decimal(len(survivors))
        terms = [Decimal(k) / n for k in sorted(counts.values())]
        return -sum((p * p.ln() for p in terms), Decimal(0)) / Decimal(costs[i])

    with localcontext() as context:
        context.prec = 28
        return min(remaining, key=lambda i: (-gain(i), i))


def search(
    groups: dict[Vector, list[int]],
    probe: Callable[[int], Observation],
    costs: list[int],
    budget: int,
    adaptive: bool,
) -> tuple[Vector | None, tuple[int, ...], Reason | None]:
    if not costs or any(cost <= 0 for cost in costs):
        raise ValueError
    remaining = list(range(len(costs)))
    survivors = list(groups)
    trace: list[int] = []
    while remaining:
        if len(trace) >= budget:
            return None, tuple(trace), Reason.BUDGET
        coordinate = (
            choose(survivors, remaining, costs)
            if adaptive and survivors
            else remaining[0]
        )
        observed = probe(coordinate)
        trace.append(coordinate)
        if observed.outcome in MISSING:
            return None, tuple(trace), Reason.INSUFFICIENT
        survivors = [fp for fp in survivors if fp[coordinate] == observed]
        remaining.remove(coordinate)
        if adaptive and not survivors:
            break
    if not survivors:
        return None, tuple(trace), Reason.MISS
    return survivors[0], tuple(trace), None
