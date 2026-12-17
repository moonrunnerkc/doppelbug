import re

import pytest

from bench.baselines import layout_mask, symptom_index, type_mask
from doppelbug.case import operations
from doppelbug.perturb import localize, parse, variants


def test_record_boundaries():
    source = b'a;b\r\n"ab\nc";12\r\n'
    rows = parse(source, ";")
    assert rows == [["a", "b"], ["ab\nc", "12"]]
    assert parse(b'a\n"unterminated', ",") is None
    assert parse(b"a\n\xff", ",") is None
    changes = variants(source, ";")
    assert len(changes) == 9
    assert all(parse(probe, ";") == rows for probe in changes[4:8])
    assert len(parse(changes[8], ";")) == 3


@pytest.mark.target("pandas", "3.0.2")
def test_localize():
    op = next(
        item
        for item in operations("pandas302")
        if item.engine == "c"
        and dict(item.settings) == {"sep": ";", "thousands": ","}
        and item.symptom.differences == 20
    )
    source = b'charge;tag\n125;"before\nstart"\n28 ,;token\n4;after\n'
    assert localize(op, source) == b"charge\n28 ,\n"


def test_masks():
    original = b'a,b\r\n"36,52",x\r\n'
    masked = layout_mask(original)
    assert masked != original and len(masked) == len(original)
    assert re.sub(rb"[A-Za-z0-9]", b"_", masked) == re.sub(
        rb"[A-Za-z0-9]", b"_", original
    )
    assert type_mask(original, ",") != masked
    assert symptom_index([3, 1, 1], 1) == 1
    assert symptom_index([3, 1, 1], 2) is None
