# /// script
# requires-python = ">=3.11,<3.14"
# dependencies = ["pandas==2.2.3", "numpy==2.3.5"]
# ///
"""Doppelbug. A small experiment in matching CSV parsing behavior.

With Python 3.12, pandas 2.2.3 and NumPy 2.3.5 installed, run
    python doppelbug.py
    python doppelbug.py --replay 10
    python doppelbug.py --sample '987/654'

Alternatively, uv run doppelbug.py can install the pinned dependencies.

Use synthetic values only. The script is a local experiment, has no privacy
guarantee, and never contacts a maintainer. A match means the same observed
types and agreement pattern under five settings. It cannot identify a cause.
The two hex digits refer to this exact catalog and environment.

The settings and examples were chosen after reading pandas issues 71158 and
72900. This is a demonstration, not a held-out evaluation.
https://github.com/pandas-dev/pandas/issues/71158
https://github.com/pandas-dev/pandas/issues/72900
"""
from __future__ import annotations

import argparse
import csv
import io
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass

import numpy as np
import pandas as pd

SETTINGS = (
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
    if not chr(code).isdigit()
)
ROWS = 10_000


@dataclass(frozen=True)
class Observation:
    c_dtype: str
    python_dtype: str
    agree: bool


Signature = tuple[Observation, ...]
Index = dict[Signature, list[int]]


def make_csv(cells: Iterable[str], header: str) -> str:
    """Write a single column with CSV escaping, including quotes and semicolons."""
    buffer = io.StringIO(newline="")
    writer = csv.writer(buffer, delimiter=";")
    writer.writerow([header])
    writer.writerows((cell,) for cell in cells)
    return buffer.getvalue()


def synthetic_source(cell: str) -> str:
    """Insert one unusual cell into an otherwise numeric test column."""
    values = (cell if i == ROWS // 2 else str(400_000 + i) for i in range(ROWS))
    return make_csv(values, "reference")


def read_pair(data: str, options: dict[str, str]) -> tuple[pd.Series, pd.Series]:
    """Parse identical text with each of the two readers."""
    def read(engine: str) -> pd.Series:
        frame = pd.read_csv(io.StringIO(data), sep=";", engine=engine, **options)
        return frame.iloc[:, 0]

    return read("c"), read("python")


def observe(data: str) -> Signature:
    """Keep only the column types and the equality bit for each setting."""
    results = []
    for _, options in SETTINGS:
        left, right = read_pair(data, options)
        results.append(Observation(str(left.dtype), str(right.dtype), left.equals(right)))
    return tuple(results)


def build_index() -> Index:
    """Generate and run every public input independently of the sample."""
    index: Index = defaultdict(list)
    for number, value in enumerate(CATALOG, start=1):
        index[observe(make_csv([value], "v"))].append(number)
    return dict(index)


def single_setting_index(index: Index, position: int) -> Index:
    """Project the full catalog onto just one parser setting as a baseline."""
    projected: Index = defaultdict(list)
    for signature, ids in index.items():
        projected[(signature[position],)].extend(ids)
    return dict(projected)


def match(index: Index, signature: Signature) -> str:
    """Return an ID only when the parsers disagree and exactly one example fits."""
    if all(obs.agree for obs in signature):
        return "NO DISAGREEMENT"
    matches = index.get(signature, [])
    if not matches:
        return "NO MATCH"
    if len(matches) > 1:
        return f"AMBIGUOUS ({len(matches)} candidates)"
    return f"0x{matches[0]:02X}"


def replay(number: int) -> None:
    """Show only the one-row public CSV and what the two readers return."""
    data = make_csv([CATALOG[number - 1]], "v")
    print(f"Public example 0x{number:02X}   CSV {data!r}")
    print(f"{'Setting':<20}{'C reader':<18}{'Python reader':<18}Outcome")
    for name, options in SETTINGS:
        left, right = read_pair(data, options)
        outcome = "agree" if left.equals(right) else "differ"
        print(f"{name:<20}{left.tolist()[0]!r:<18}{right.tolist()[0]!r:<18}{outcome}")


def demo(index: Index) -> None:
    """Check two matches and three reasons to withhold an ID."""
    examples = (
        ("Slash", "457/859", "0x10", "0x10"),
        ("Embedded NUL", "738\x00649", "0x10", "NO MATCH"),
        ("Signed exponent", "845,02E+2", "NO DISAGREEMENT", "0x62"),
        ("Letter k", "28k34", "NO DISAGREEMENT", "AMBIGUOUS (3 candidates)"),
        ("Ordinary number", "457859", "NO DISAGREEMENT", "NO DISAGREEMENT"),
    )
    baseline = single_setting_index(index, 1)
    print(f"{len(CATALOG)} public inputs, {len(index)} distinct observed patterns.")
    print(f"Each synthetic source has {ROWS:,} rows. Columns show candidate IDs.\n")
    print(f"{'Synthetic sample':<20}{SETTINGS[1][0]:<22}All five settings")
    for label, cell, expected_one, expected_all in examples:
        signature = observe(synthetic_source(cell))
        one = match(baseline, (signature[1],))
        full = match(index, signature)
        print(f"{label:<20}{one:<22}{full}")
        if (one, full) != (expected_one, expected_all):
            raise RuntimeError(f"Unexpected result for {label}. Check the environment.")
    print()
    replay(0x10)


def main() -> None:
    """Run the experiment or replay an ID using the pinned libraries."""
    parser = argparse.ArgumentParser(description="Match synthetic CSV examples locally.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--replay", metavar="HEX", help="public example ID from 01 to FF")
    mode.add_argument("--sample", metavar="CELL", help="one invented value, never real data")
    args = parser.parse_args()
    if (pd.__version__, np.__version__) != ("2.2.3", "2.3.5"):
        parser.error("This demo requires pandas 2.2.3 and NumPy 2.3.5.")
    if args.replay is not None:
        try:
            number = int(args.replay, 16)
        except ValueError:
            parser.error("Expected a hexadecimal ID from 01 to FF.")
        if not 1 <= number <= len(CATALOG):
            parser.error("ID outside the catalog. Use 01 to FF.")
        replay(number)
    elif args.sample is not None:
        if not 1 <= len(args.sample) <= 100 or not args.sample.isprintable():
            parser.error("Use 1 to 100 printable characters.")
        print(match(build_index(), observe(synthetic_source(args.sample))))
    else:
        demo(build_index())


if __name__ == "__main__":
    main()
