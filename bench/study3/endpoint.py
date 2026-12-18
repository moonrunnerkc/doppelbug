"""Isolated field checks. Preserve mixed verdicts and per-file parse failures."""

from __future__ import annotations

import csv
import io
import json
import sys
from collections.abc import Callable
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from bench.predicates.check import judge
from doppelbug.export import Verdict
from doppelbug.targets.parser import parse
from doppelbug.worker.protocol import read_handle, validate

field_verdict: Callable[[str, str, object], Verdict | None] = judge


def inspect_csv(
    content: bytes, options: dict[str, str], families: list[str]
) -> list[str]:
    status, frame = parse("pandas", "c", options, content, 0)
    if status != "ok":
        return [status] * len(families)
    rows = csv.reader(
        io.StringIO(content.decode(), newline=""), delimiter=options["sep"], strict=True
    )
    header = next(rows, [])
    if not header or len(header) != len(frame.columns):
        return ["alignment"] * len(families)
    found: dict[str, set[Verdict]] = {family: set() for family in families}
    for fields, parsed in zip(
        rows, frame.itertuples(index=False, name=None), strict=True
    ):
        for cell, value in zip(fields, parsed, strict=True):
            for family in families:
                verdict = field_verdict(family, cell, value)
                if verdict:
                    found[family].add(verdict)
    return [
        "mixed" if len(group) > 1 else next(iter(group), Verdict.ABSENT)
        for group in found.values()
    ]


if __name__ == "__main__":
    options, families, count = json.loads(sys.stdin.buffer.readline(2048))
    validate("pandas", "c", options)
    for index in range(count):
        try:
            verdicts = inspect_csv(read_handle(index), options, families)
        except UnicodeError:
            verdicts = ["encoding"] * len(families)
        except (csv.Error, ValueError):
            verdicts = ["malformed"] * len(families)
        print(json.dumps(verdicts))
