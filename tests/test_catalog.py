import ast
import os
import subprocess
import sys
from pathlib import Path

import pytest
from hypothesis import given
from hypothesis import strategies as st

from doppelbug import catalog, generator
from doppelbug.export import Rejected


@given(st.integers(0, 65535))
def test_entries(index):
    assert 1 < len(generator.entry(index)) < 32768
    assert catalog.expand(16, catalog.compact(16, index)) == index


@pytest.mark.parametrize("tier", [8, 12, 16])
def test_boundaries(tier):
    for number in [0, 127, 128, 255, 256, (1 << tier) - 1, 1 << tier]:
        if number >= 1 << tier:
            with pytest.raises(Rejected):
                catalog.compact(tier, number)
        else:
            encoded = catalog.compact(tier, number)
            assert len(encoded) == (1 if tier == 8 else 2)
            assert catalog.expand(tier, encoded) == number
            with pytest.raises(Rejected):
                catalog.expand(tier, b"\\0" + encoded)
    with pytest.raises(Rejected):
        catalog.expand(12, bytes.fromhex("1000"))


def test_independent_grammar():
    payloads = [p.read_bytes() for p in Path("bench/repros").iterdir() if p.is_file()]
    for path in Path(generator.__file__).parent.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Import):
                assert all(item.name == "hashlib" for item in node.names)
            assert not isinstance(node, ast.ImportFrom)
            if isinstance(node, ast.Constant) and isinstance(node.value, (bytes, str)):
                literal = (
                    node.value if isinstance(node.value, bytes) else node.value.encode()
                )
                for i in range(len(literal) - 2):
                    assert not any(literal[i : i + 3] in source for source in payloads)


def test_replay_binding(tmp_path, monkeypatch):
    monkeypatch.setattr(catalog, "STATE", tmp_path)
    tier = catalog.catalog(8, build=True)
    identifier = tier.replay_id("a" * 64, 128)
    assert catalog.parse_id(identifier) == (tier, "a" * 64, 128)
    for changed in (
        "62",
        identifier[:-2] + "100",
        identifier.upper(),
        identifier.replace("t8-", "t8-f"),
    ):
        with pytest.raises(Rejected):
            catalog.parse_id(changed)
    (tmp_path / "catalog/tier-8.json").write_bytes(b"{}")
    with pytest.raises(Rejected):
        catalog.parse_id(identifier)


def test_seed_independence():
    code = "from doppelbug.catalog import Catalog; print([Catalog.generate(t).id for t in (8,12,16)])"
    outputs = [
        subprocess.check_output(
            [sys.executable, "-c", code], env={**os.environ, "PYTHONHASHSEED": seed}
        )
        for seed in ("1", "274")
    ]
    assert outputs[0] == outputs[1]


def test_stream_vectors():
    assert [generator.word(i, i % 3) for i in (0, 1, 255, 65535)] == [
        14726607735586707750,
        38453438238309237,
        9622991308857700248,
        3877957857375255078,
    ]
