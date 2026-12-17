import pytest

from doppelbug.decide import decide
from doppelbug.export import Decision, Observation, Reason, Rejected, Summary, Symbol
from doppelbug.select import search
from doppelbug.validate import Panel

OK = Observation(Symbol.OK)
DIFF = Observation(Symbol.OK, 20)
PANEL = Panel((True, None, False, True), (DIFF,) * 5)


@pytest.mark.parametrize("adaptive", [True, False])
def test_last_probe_and_budget(adaptive):
    groups = {(DIFF, OK, DIFF): [1]}

    def probe(i):
        return (DIFF, OK, OK)[i]

    assert search(groups, probe, [1] * 3, 3, adaptive) == (None, (0, 1, 2), Reason.MISS)
    assert search(groups, probe, [1] * 3, 2, adaptive)[2] == Reason.BUDGET


def test_probe_cost_and_class_prior():
    groups = {(OK, OK): list(range(50)), (OK, DIFF): [50], (DIFF, OK): [51]}
    target = (DIFF, OK)
    assert search(groups, target.__getitem__, [2, 1], 2, True) == (target, (1, 0), None)
    assert search(groups, target.__getitem__, [1, 1], 2, True) == (target, (0, 1), None)


def test_evidence_requirements():
    entries = {2: PANEL, 4: PANEL, 1: PANEL}
    sizes = {1: 5, 2: 3, 4: 3}
    assert decide(PANEL, entries, sizes.__getitem__, lambda i: i == 2) == Decision(
        Reason.ACCEPT, 2, 3, 2
    )
    assert (
        decide(PANEL, entries, sizes.__getitem__, lambda i: False).reason
        == Reason.REPLAY
    )
    for missing in (
        Panel((True, True, True, None), PANEL.reserved),
        Panel(PANEL.invariants, (DIFF,) * 4),
        Panel(PANEL.invariants, (Observation(Symbol.TIMEOUT),) * 5),
    ):
        assert (
            decide(missing, entries, sizes.__getitem__, lambda i: True).reason
            == Reason.INSUFFICIENT
        )
    other = Panel(PANEL.invariants, (OK,) * 5)
    assert (
        decide(PANEL, {1: other}, sizes.__getitem__, lambda i: True).reason
        == Reason.VALIDATION
    )


def test_summary_rejects_unapproved_fields():
    with pytest.raises(Rejected):
        Summary(Decision(Reason.ACCEPT, 2, 1, 0), (0,), "raw-input")
    with pytest.raises(Rejected):
        Summary(Decision(Reason.MISS, 1), (9001,))
    with pytest.raises(Rejected):
        Summary(Decision(Reason.ACCEPT, 1, 1, 0), (0,))
