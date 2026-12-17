from pathlib import Path

import pytest

from doppelbug.disclosure import scan
from doppelbug.envs import STATE


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item, call):
    report = yield
    for label, content in report.sections:
        if label.startswith("Captured"):
            scan(content.encode())
    return report


@pytest.fixture(scope="session", autouse=True)
def inspect_test_outputs(tmp_path_factory):
    yield
    roots = (
        tmp_path_factory.getbasetemp(),
        STATE / "cache",
        STATE / "catalog",
        Path("reports"),
    )
    for root in roots:
        for path in root.rglob("*"):
            if path.is_symlink() or not path.is_file():
                continue
            if path.name in (
                "REPORT.md",
                "repro.py",
                "evidence.json",
            ) or path.suffix in (".log", ".json", ".jsonl"):
                scan(path.read_bytes())
