import datetime as dt
import math
import unicodedata
from decimal import Decimal

import pytest
from hypothesis import given
from hypothesis import strategies as st

from doppelbug.export import Observation, Symbol
from doppelbug.observe import scalar
from doppelbug.worker import run


@given(st.text())
def test_normalization(text):
    assert scalar(text) == scalar(unicodedata.normalize("NFD", text))


@given(st.floats(allow_nan=False))
def test_exact_float(number):
    assert float.fromhex(scalar(number)[1]).hex() == number.hex()


def test_semantics():
    values = [
        None,
        False,
        0,
        0.0,
        -0.0,
        Decimal("0.0"),
        Decimal("0.00"),
        "0",
        b"0",
        math.inf,
        -math.inf,
        math.nan,
        dt.date(2025, 1, 1),
        dt.timedelta(days=1),
    ]
    assert len(set(map(scalar, values))) == len(values)
    now = dt.datetime(2026, 1, 1, tzinfo=dt.UTC)
    assert scalar(now) == scalar(now.astimezone(dt.timezone(dt.timedelta(hours=-7))))
    assert scalar(now) != scalar(now.replace(tzinfo=None))


@pytest.mark.target("pandas", "3.0.2")
def test_grouping_symptom():
    inputs = [b"x\n43 ,\n", b"x\n12\x00z\n", b"x\n23\n", b'x\n"unclosed']
    options = {"sep": ";", "thousands": ","}
    measurements = run("pandas302", "c", options, inputs, compare=True)
    assert measurements.observations == (
        Observation(Symbol.OK, 20),
        Observation(Symbol.OK, 20),
        Observation(Symbol.OK),
        Observation(Symbol.PARSE),
    )
    for content, expected in zip(inputs, measurements.observations, strict=True):
        assert run("pandas302", "c", options, [content], compare=True).observations == (
            expected,
        )


def test_case_options_and_paths(tmp_path):
    from doppelbug.case import load
    from doppelbug.export import Rejected

    config = tmp_path / "case.toml"
    public = tmp_path / "source"
    public.write_bytes(b"a\n21 ,\n")
    (tmp_path / "link").symlink_to(public)
    base = 'profile="pandas302"\nengine="c"\noperation="read_csv"\nreference="python"\nfailure="dtype_value"\ninput="source"\n[kwargs]\nsep=";"\nthousands=","'
    config.write_text(base)
    op, content = load(config)
    assert content == public.read_bytes() and op.symptom.differences == 20
    for name in ("link", "../source", "https://invalid.test", "*"):
        config.write_text(base.replace('"source"', f'"{name}"'))
        with pytest.raises(Rejected):
            load(config)
    for option in ('decimal="::"', 'converters="x"', "callback=1"):
        config.write_text(base + "\n" + option)
        with pytest.raises(Rejected):
            load(config)


@pytest.mark.target("pandas", "3.0.2")
def test_small_search_and_replay(tmp_path, monkeypatch):
    from doppelbug import catalog
    from doppelbug.case import operations
    from doppelbug.fingerprint import exhaustive, identify, replay
    from doppelbug.match import classes, nearest

    monkeypatch.setattr(catalog, "STATE", tmp_path)
    tier = catalog.catalog(8, build=True)
    op = next(
        item
        for item in operations("pandas302")
        if item.engine == "c"
        and dict(item.settings) == {"sep": ";", "thousands": ","}
        and item.symptom.differences == 20
    )
    public = [tier.regenerate(i) for i in range(32)]
    source, control, *patterns = exhaustive(
        op, [b"x\n43 ,\n", b"x\n12\x00z\n", *public]
    )
    assert source[0] == control[0] and source != control
    assert all(source[i] != control[i] for i in (1, 4, 6))
    matches = classes(patterns)[source]
    assert nearest(source, patterns, 1) == matches[:1]
    assert replay(tier.replay_id(identify(op), matches[0])) == source[0]


@pytest.mark.target("pandas", "3.0.2")
def test_conversion_overflow_preserves_batch():
    source = b"x\n" + b"8" * 309 + b"\n"
    for engine in ("c", "python"):
        readings = run(
            "pandas302", engine, {"sep": ";", "thousands": ","}, [source, b"x\n4\n"]
        )
        assert [item.outcome.value for item in readings.observations] == [
            "overflow",
            "ok",
        ]
