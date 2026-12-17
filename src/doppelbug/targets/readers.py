"""Imported only in the isolated interpreter."""

from __future__ import annotations

import io
from typing import Any

from doppelbug.export import Symbol
from doppelbug.observe import compare
from doppelbug.targets.parser import parse, read


def observe(
    library: str,
    engine: str,
    options: dict[str, Any],
    content: bytes,
    mode: str,
    handle: int,
) -> list[object]:
    family, frame = parse(library, engine, options, content, handle)
    if family != Symbol.OK.value:
        return [Symbol(family).value, 0]
    if mode == "compare":
        if library != "pandas" or engine not in ("c", "python"):
            raise ValueError
        reference = "python" if engine == "c" else "c"
        try:
            other = read(
                library,
                reference,
                {k: v for k, v in options.items() if k != "low_memory"},
                content,
                handle,
            )
        except (ValueError, OverflowError):
            return [Symbol.UNKNOWN.value, 0]
        return [Symbol.OK.value, compare(frame, other)]
    if mode == "smoke":
        shape = (len(frame[2]), len(frame[0])) if library == "duckdb" else frame.shape
        if shape != (1, 2):
            raise RuntimeError
    return [Symbol.OK.value, 0]


def legacy_pair(text: str, options: dict[str, str]) -> tuple[Any, Any]:
    import pandas as pd

    left, right = (
        pd.read_csv(io.StringIO(text), engine=engine, sep=";", **options).iloc[:, 0]
        for engine in ("c", "python")
    )
    return left, right
