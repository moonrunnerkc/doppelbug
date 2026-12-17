"""Imported only in the isolated interpreter."""

from __future__ import annotations

import io
from typing import Any

from doppelbug.export import Symbol
from doppelbug.observe import compare


def read(library: str, engine: str, options: dict[str, Any], content: bytes) -> Any:
    stream = io.BytesIO(content)
    sep = options.get("sep", ",")
    if library == "pandas":
        import pandas as pd

        return pd.read_csv(stream, engine=engine, **options)
    kwargs = {key: value for key, value in options.items() if key != "sep"}
    if library == "polars":
        import polars as pl

        if pl.thread_pool_size() != 1:
            raise RuntimeError
        if engine == "scan_csv":
            return pl.scan_csv(stream, separator=sep, **kwargs).collect()
        return pl.read_csv(stream, separator=sep, **kwargs)
    if library == "duckdb":
        import duckdb

        with duckdb.connect(
            config={
                "threads": 1,
                "autoinstall_known_extensions": False,
                "autoload_known_extensions": False,
                "memory_limit": "1GB",
                "temp_directory": ".",
            }
        ) as connection:
            if connection.execute(
                "SELECT current_setting('threads'), current_setting('autoload_known_extensions'), current_setting('autoinstall_known_extensions')"
            ).fetchone() != (1, False, False):
                raise RuntimeError
            if engine == "explicit":
                kwargs.update(header=True, quotechar=chr(34), escapechar=chr(34))
            with open("staged.csv", "wb") as staged:
                staged.write(content)
            relation = connection.read_csv("staged.csv", delimiter=sep, **kwargs)
            return (relation.columns, relation.types, relation.fetchall())
    import pyarrow.csv as arrow

    return arrow.read_csv(
        stream,
        read_options=arrow.ReadOptions(use_threads=False),
        parse_options=arrow.ParseOptions(delimiter=sep),
    )


def observe(
    library: str, engine: str, options: dict[str, Any], content: bytes, mode: str
) -> list[object]:
    try:
        frame = read(library, engine, options, content)
    except OverflowError:
        return [Symbol.OVERFLOW.value, 0]
    except UnicodeError:
        return [Symbol.ENCODING.value, 0]
    except (ValueError, RuntimeError) as error:
        family = {
            "ParserError": Symbol.PARSE,
            "EmptyDataError": Symbol.EMPTY,
            "ArrowInvalid": Symbol.PARSE,
            "ValueError": Symbol.VALUE,
        }.get(type(error).__name__)
        if family is None and isinstance(error, RuntimeError):
            raise
        return [(family or Symbol.UNKNOWN).value, 0]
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
