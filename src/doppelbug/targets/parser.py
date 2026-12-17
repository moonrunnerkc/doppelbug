"""CSV calls shared by workers and standalone parser reproductions."""

from __future__ import annotations

import io
from typing import Any


class ParserFailure(ValueError):
    pass


class EmptyInput(ValueError):
    pass


def configure(library: str, engine: str) -> None:
    if library == "pyarrow" or engine == "pyarrow":
        import pyarrow as pa

        pa.set_cpu_count(1)
        pa.set_io_thread_count(1)
        if (pa.cpu_count(), pa.io_thread_count()) != (1, 1):
            raise RuntimeError


def read(
    library: str, engine: str, options: dict[str, Any], content: bytes, handle: int
) -> Any:
    # DuckDB opens the validated numeric handle directly inside scratch.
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
        try:
            if engine == "scan_csv":
                return pl.scan_csv(stream, separator=sep, **kwargs).collect()
            return pl.read_csv(stream, separator=sep, **kwargs)
        except pl.exceptions.NoDataError:
            raise EmptyInput from None
        except (pl.exceptions.ComputeError, pl.exceptions.ShapeError):
            raise ParserFailure from None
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
            try:
                relation = connection.read_csv(str(handle), delimiter=sep, **kwargs)
                return (relation.columns, relation.types, relation.fetchall())
            except (duckdb.InvalidInputException, duckdb.ConversionException):
                raise ParserFailure from None
    import pyarrow.csv as arrow

    return arrow.read_csv(
        stream,
        read_options=arrow.ReadOptions(use_threads=False),
        parse_options=arrow.ParseOptions(delimiter=sep),
    )


def parse(
    library: str, engine: str, options: dict[str, Any], content: bytes, handle: int
) -> tuple[str, Any]:
    try:
        return "ok", read(library, engine, options, content, handle)
    except OverflowError:
        return "overflow", None
    except UnicodeError:
        return "encoding", None
    except ValueError as error:
        family = {
            "ParserError": "parser",
            "ParserFailure": "parser",
            "EmptyInput": "empty",
            "EmptyDataError": "empty",
            "ArrowInvalid": "parser",
            "ValueError": "value_error",
        }.get(type(error).__name__, "unknown")
        return family, None
