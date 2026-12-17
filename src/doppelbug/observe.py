"""Private scalar comparisons. No raw values leave the worker."""

from __future__ import annotations

import datetime as dt
import math
import unicodedata
from decimal import Decimal
from typing import Any

SHAPE, HEADER, DTYPE, NULL, VALUE = 1, 2, 4, 8, 16


def scalar(value: object) -> tuple[object, ...]:
    if value is None or type(value).__name__ in {"NAType", "NaTType"}:
        return ("null",)
    if isinstance(value, bool):
        return ("boolean", value)
    if isinstance(value, int):
        return ("integer", str(value))
    if isinstance(value, Decimal):
        return ("decimal", value.as_tuple())
    if isinstance(value, float):
        return ("float", "nan" if math.isnan(value) else value.hex())
    if isinstance(value, bytes):
        return ("bytes", value)
    if isinstance(value, str):
        return ("text", unicodedata.normalize("NFC", value))
    if isinstance(value, dt.datetime):
        if value.utcoffset() is not None:
            value = value.astimezone(dt.UTC)
        return ("datetime", value.isoformat(), getattr(value, "unit", "us"))
    if isinstance(value, dt.date):
        return ("date", value.isoformat())
    if isinstance(value, dt.timedelta):
        return (
            "duration",
            value.days,
            value.seconds,
            value.microseconds,
            getattr(value, "nanoseconds", 0),
        )
    if hasattr(value, "item"):
        return scalar(value.item())
    raise TypeError


def compare(left: Any, right: Any) -> int:
    mask = SHAPE if left.shape != right.shape else 0
    if tuple(map(scalar, left.columns)) != tuple(map(scalar, right.columns)):
        mask |= HEADER
    if tuple(map(str, left.dtypes)) != tuple(map(str, right.dtypes)):
        mask |= DTYPE
    for row, other in zip(
        left.itertuples(index=False, name=None),
        right.itertuples(index=False, name=None),
    ):
        for a, b in zip(row, other):
            x, y = scalar(a), scalar(b)
            if x == y:
                continue
            if x in (("null",), ("float", "nan")) or y in (("null",), ("float", "nan")):
                if not (
                    x in (("null",), ("float", "nan"))
                    and y in (("null",), ("float", "nan"))
                ):
                    mask |= NULL
            elif (
                x[0] in ("integer", "float")
                and y[0] in ("integer", "float")
                and x[0] != y[0]
                and a == b
            ):
                continue
            else:
                mask |= VALUE
    return mask
