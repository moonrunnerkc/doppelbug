import ast
import json
from pathlib import Path

import pytest

from bench.privateworld import embed
from bench.verify import BASE, CONTROL, qualify, record


@pytest.mark.parametrize("name", sorted(CONTROL))
@pytest.mark.target("pandas", "multiple")
def test_evidence(name):
    expected = json.loads((BASE / "verification.json").read_text())[name]
    assert qualify(name) == expected


def test_privateworld_independence():
    for path in Path("bench/privateworld").glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.ImportFrom):
                assert node.module in {"csv", "io", "random"}
            if isinstance(node, ast.Import):
                assert all(item.name in {"csv", "io", "random"} for item in node.names)
    _, public = record("nul")
    source, registry = embed(public, ",", rows=30)
    assert len(set(registry)) == 4 and all(token in source for token in registry)
    assert embed(public, ",", rows=30)[0] == source
    assert embed(public, ",", rows=30, seed=10)[0] != source
