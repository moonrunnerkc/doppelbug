from __future__ import annotations

import os
import stat

READERS = {
    "pandas": ("c", "python", "pyarrow"),
    "polars": ("read_csv", "scan_csv"),
    "duckdb": ("auto", "explicit"),
    "pyarrow": ("read_csv",),
}
MODES = ("read", "smoke", "compare")
MAX_BATCH = 256
MAX_INPUT = 512 * 1024 * 1024
VERSION = 1


def validate(library: str, engine: str, options: dict[str, object]) -> None:
    if library not in READERS or engine not in READERS[library]:
        raise ValueError
    permitted: dict[str, tuple[object, ...]] = {"sep": (",", ";", "|", "\t")}
    if library == "pandas" and engine != "pyarrow":
        permitted.update(
            decimal=(".", ",", "\u066b", "\u062c"),
            thousands=(",", ".", "\u202f", "\u012f", "\u062c"),
            keep_default_na=(True, False),
            dtype=("str",),
            header=(None, 0),
            quoting=(0, 3),
        )
        if engine == "c":
            permitted["low_memory"] = (True, False)
    elif library == "polars":
        permitted.update(
            infer_schema_length=(0, 1, 10, 100, None), has_header=(True, False)
        )
    elif library == "duckdb":
        permitted.update(sample_size=(-1, 2048), all_varchar=(True, False))
    for key, value in options.items():
        if not any(
            type(value) is type(choice) and value == choice
            for choice in permitted.get(key, ())
        ):
            raise ValueError


def read_handle(handle: object) -> bytes:
    if type(handle) is not int or not 0 <= handle < MAX_BATCH:
        raise ValueError
    with os.fdopen(
        os.open(str(handle), os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb"
    ) as source:
        info = os.fstat(source.fileno())
        if (
            not stat.S_ISREG(info.st_mode)
            or info.st_uid != os.getuid()
            or info.st_mode & 0o077
            or info.st_nlink != 1
            or info.st_size > MAX_INPUT
        ):
            raise ValueError
        return source.read(MAX_INPUT + 1)
