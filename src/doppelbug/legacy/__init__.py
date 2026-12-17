"""Legacy-v0 printable catalog and legacy-5 observation projection."""

from __future__ import annotations

import csv
import io
import json
import re
import tempfile
from pathlib import Path

from doppelbug.envs import interpreter, profile
from doppelbug.export import Failure, Rejected, canonical
from doppelbug.worker import supervise

SETTINGS: tuple[tuple[str, dict[str, str]], ...] = (
    ("default", {}),
    ("thousands U+202F", {"thousands": "\u202f"}),
    ("decimal U+066B", {"decimal": "\u066b"}),
    ("decimal comma", {"decimal": ","}),
    ("thousands comma", {"thousands": ","}),
)
CATALOG = tuple(
    f"2{chr(code)}7{suffix}"
    for suffix in ("", "e+1", "e-1")
    for code in range(32, 127)
    if not 48 <= code <= 57
)
SAMPLES = {
    "Slash": "457/859",
    "Embedded NUL": "738\x00649",
    "Signed exponent": "845,02E+2",
    "Letter k": "28k34",
    "Ordinary number": "457859",
}
type Signature = tuple[tuple[str, str, bool], ...]


def example(cell: str, large: bool = False) -> str:
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, delimiter=";", lineterminator="\r\n")
    writer.writerow(["reference" if large else "v"])
    if large:
        writer.writerows([cell if i == 5000 else str(400000 + i)] for i in range(10000))
    else:
        writer.writerow([cell])
    return buffer.getvalue()


def match(catalog: list[Signature], sample: Signature, one: bool = False) -> str:
    coordinates = (1,) if one else tuple(range(5))
    if all(sample[i][2] for i in coordinates):
        return "NO DISAGREEMENT"
    ids = [
        index
        for index, pattern in enumerate(catalog, 1)
        if all(pattern[i] == sample[i] for i in coordinates)
    ]
    if not ids:
        return "NO MATCH"
    if len(ids) > 1:
        return f"AMBIGUOUS ({len(ids)} candidates)"
    return f"0x{ids[0]:02X}"


def signatures(mode: str, cell: str | None = None) -> list[Signature]:
    reply = invoke(mode, cell)
    patterns = []
    for line in reply.splitlines():
        pattern = json.loads(line)
        if len(pattern) != 5:
            raise Rejected(Failure.WORKER)
        for left, right, equal in pattern:
            if (
                not {left, right} <= {"object", "int64", "float64", "bool", "uint64"}
                or type(equal) is not bool
            ):
                raise Rejected(Failure.WORKER)
        patterns.append(tuple((left, right, equal) for left, right, equal in pattern))
    expected = len(CATALOG) + (
        len(SAMPLES) if mode == "demo" else int(mode == "sample")
    )
    if len(patterns) != expected:
        raise Rejected(Failure.WORKER)
    return patterns


def invoke(mode: str, cell: str | None = None, number: int = 0) -> bytes:
    profile("legacy")
    with tempfile.TemporaryDirectory() as scratch:
        directory = Path(scratch)
        if cell is not None:
            path = directory / "0"
            path.touch(mode=0o600)
            path.write_bytes(cell.encode())
        status, _, reply = supervise(
            [
                str(interpreter("legacy")),
                "-I",
                str(Path(__file__).with_name("project.py")),
            ],
            directory,
            canonical([mode, number]) + b"\n",
            120,
        )
    if status or len(reply) > 65536:
        raise Rejected(Failure.WORKER)
    return reply


def replay(hex_id: str) -> str:
    if (
        not re.fullmatch(r"(?:0[xX])?[0-9a-fA-F]{1,2}", hex_id)
        or not 1 <= int(hex_id, 16) <= 255
    ):
        raise Rejected(Failure.CONFIG)
    number = int(hex_id, 16)
    public = example(CATALOG[number - 1])
    rows = [
        f"Public example 0x{number:02X}   CSV {public!r}",
        f"{'Setting':<20}{'C reader':<18}{'Python reader':<18}Outcome",
    ]
    readings = json.loads(invoke("replay", number=number))
    for (label, _), (left, right, equal) in zip(SETTINGS, readings, strict=True):
        if type(equal) is not bool or any(
            type(v) not in (float, int, str)
            or (isinstance(v, str) and v != CATALOG[number - 1])
            for v in (left, right)
        ):
            raise Rejected(Failure.WORKER)
        rows.append(
            f"{label:<20}{left!r:<18}{right!r:<18}{'agree' if equal else 'differ'}"
        )
    return "\n".join(rows)


def demo() -> str:
    patterns = signatures("demo")
    catalog = patterns[: len(CATALOG)]
    rows = [
        f"{len(catalog)} public inputs, {len(set(catalog))} distinct observed patterns.",
        "Each synthetic source has 10,000 rows. Columns show candidate IDs.\n",
        f"{'Synthetic sample':<20}{SETTINGS[1][0]:<22}All five settings",
    ]
    for label, sig in zip(SAMPLES, patterns[len(catalog) :], strict=True):
        rows.append(f"{label:<20}{match(catalog, sig, True):<22}{match(catalog, sig)}")
    return "\n".join([*rows, "", replay("10")])


def sample(cell: str) -> str:
    if not 1 <= len(cell) <= 100 or not cell.isprintable():
        raise Rejected(Failure.CONFIG)
    patterns = signatures("sample", cell)
    return match(patterns[:-1], patterns[-1])
