"""A separate worker tests the relationship between source and parsed cells."""

import csv
import io
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from doppelbug.export import Verdict
from doppelbug.targets.parser import read
from doppelbug.worker.protocol import read_handle, validate


def judge(family, cell, value):
    if (
        family == "overflow"
        and re.fullmatch(r"[1-9][0-9]*[eE]\+?[0-9]{4,}", cell)
        and int(re.split("[Ee]", cell)[1]) > 308
    ):
        if value == 0:
            return Verdict.FAIL
        if value == math.inf:
            return Verdict.PASS
        return Verdict.OTHER
    if family == "nul" and re.fullmatch("[1-9][0-9]*\x00.+", cell):
        prefix = cell.partition("\x00")[0]
    elif family == "grouping" and re.fullmatch("[1-9][0-9]* +,", cell):
        prefix = cell.rstrip(", ")
    else:
        return None
    if str(value) == prefix:
        return Verdict.FAIL
    return Verdict.PASS if value == cell else Verdict.OTHER


def evaluate(family, options, source):
    validate("pandas", "c", options)
    rows = csv.reader(
        io.StringIO(source.decode(), newline=""),
        delimiter=options.get("sep", ","),
        strict=True,
    )
    header = next(rows)
    frame = read("pandas", "c", options, source, 0)
    if len(header) != len(frame.columns):
        return Verdict.OTHER
    found = set()
    for fields, parsed in zip(
        rows, frame.itertuples(index=False, name=None), strict=True
    ):
        for cell, value in zip(fields, parsed, strict=True):
            verdict = judge(family, cell, value)
            if verdict:
                found.add(verdict)
    if Verdict.OTHER in found:
        return Verdict.OTHER
    if Verdict.FAIL in found:
        return Verdict.FAIL
    return Verdict.PASS if found else Verdict.ABSENT


if __name__ == "__main__":
    family, kwargs, count = json.loads(sys.stdin.buffer.readline(2048))
    for handle in range(count):
        print(evaluate(family, kwargs, read_handle(handle)).value)
