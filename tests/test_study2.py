import json
from dataclasses import replace
from pathlib import Path

import pytest

from bench.study2.qualify import OP, Family, eligible, qualify, select
from bench.verify import ABSENT, TRANSITION
from doppelbug.export import Observation, Symbol

BASE = Path("bench/study2")


def test_eligibility():
    first = Family("a", "fix1", OP, "env", True, "b", ABSENT)
    second = Family("b", "fix2", OP, "env", True, "a", ABSENT)
    assert eligible(first, second)
    for change in (
        {"key": "a"},
        {"fix": "fix1"},
        {"rival": "c"},
        {"environment": "other"},
        {"operation": replace(OP, settings=())},
        {"operation": replace(OP, symptom=Observation(Symbol.OK, 16))},
        {"exclusion": TRANSITION},
        {"verified": False},
    ):
        assert not eligible(first, replace(second, **change))


def test_matching_avoids_greedy_trap():
    ab, ac, bd = ("a", "b", "z"), ("a", "c", "z"), ("b", "d", "z")
    assert select([ab, bd, ac, ac]) == (ac, bd)
    assert select([ac, ab]) == (ab,)
    assert not select([])


@pytest.mark.target("pandas", "multiple")
def test_common_profile():
    assert json.loads(json.dumps(qualify())) == json.loads(
        (BASE / "qualification.json").read_bytes()
    )
