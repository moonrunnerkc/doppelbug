import pytest

from bench.study3.audit import disposition, endpoints
from bench.verify import ABSENT, TRANSITION


@pytest.mark.target("pandas", "multiple")
def test_bad_rows_do_not_label_neighbors():
    checks = endpoints(
        [
            b"a\n43 ,\n",
            b"a\n\xff\n",
            b'a\n"unclosed',
            b"a;b\n43 ,;16\x00q\n",
            b"a\n4\n",
            b"a\n15\x00r\n",
        ]
    )
    assert list(map(disposition, checks)) == [
        "grouping",
        "excluded",
        "excluded",
        "dual",
        "neither",
        "nul",
    ]
    assert (
        disposition({"grouping": TRANSITION, "nul": ["mixed", "correct"]}) == "excluded"
    )
    assert disposition({"grouping": ABSENT, "nul": ["worker", "worker"]}) == "excluded"


def test_census_and_withdrawal():
    from copy import deepcopy

    from bench.study3.plan import BASE, read_checked, views
    from doppelbug.catalog import Catalog
    from doppelbug.export import Rejected

    audit = read_checked(BASE / "audit.json")
    tier = Catalog.generate(8)
    base, left, right = views(audit, tier)
    assert len(set(tier.hashes)) < 256
    assert len(audit["groups"]["nul"]) > 1
    for key, withdrawal in (("grouping", left), ("nul", right)):
        assert set(base["ids"]) - set(withdrawal["ids"]) == set(audit["groups"][key])
    broken = deepcopy(audit)
    broken["entries"][audit["groups"]["nul"][0]]["label"] = "grouping"
    with pytest.raises(Rejected):
        views(broken, tier)
    for i in audit["groups"]["grouping"]:
        audit["entries"][i]["initial"]["differences"] = 0
    with pytest.raises(Rejected):
        views(audit, tier)
