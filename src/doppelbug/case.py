import os
import stat
import tomllib
from collections.abc import Iterator
from pathlib import Path

from doppelbug.envs import SPECS
from doppelbug.export import Failure, Observation, Operation, Rejected, Symbol
from doppelbug.worker.protocol import MAX_INPUT, READERS


def local_file(path: Path, limit: int) -> bytes:
    if (
        any(character in str(path) for character in "*?[]:")
        or ".." in path.parts
        or any(parent.is_symlink() for parent in path.parents)
    ):
        raise Rejected(Failure.CONFIG)
    try:
        with os.fdopen(
            os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW), "rb"
        ) as source:
            info = os.fstat(source.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
                raise Rejected(Failure.CONFIG)
            content = source.read(limit + 1)
            if len(content) > limit:
                raise Rejected(Failure.CONFIG)
            return content
    except (OSError, ValueError):
        raise Rejected(Failure.CONFIG) from None


PRESETS = (
    {"sep": ";", "thousands": ",", "decimal": "."},
    {"sep": ";", "thousands": ".", "decimal": ","},
    {},
    {"sep": ";"},
    {"sep": "|"},
    {"sep": "\t"},
    *(
        {"sep": ";", key: mark}
        for key, marks in (
            ("thousands", (",", "\u202f", "\u012f", "\u062c")),
            ("decimal", (",", "\u066b", "\u062c")),
        )
        for mark in marks
    ),
)
SYMPTOMS = {
    "dtype_value": Observation(Symbol.OK, 20),
    "value": Observation(Symbol.OK, 16),
    "null": Observation(Symbol.OK, 8),
    "parser": Observation(Symbol.PARSE),
}


def operations(name: str) -> Iterator[Operation]:
    if name not in SPECS:
        return
    library = SPECS[name]["library"]
    for engine in READERS[library]:
        for preset in PRESETS:
            if (library != "pandas" or engine == "pyarrow") and set(preset) - {"sep"}:
                continue
            for symptom in SYMPTOMS.values():
                reference = ""
                if symptom.outcome == Symbol.OK:
                    if library != "pandas" or engine == "pyarrow":
                        continue
                    reference = "python" if engine == "c" else "c"
                yield Operation(
                    name, engine, reference, tuple(sorted(preset.items())), symptom
                )


def load(path: Path) -> tuple[Operation, bytes]:
    try:
        case = tomllib.loads(local_file(path, 8192).decode())
        if set(case) - {
            "profile",
            "engine",
            "operation",
            "kwargs",
            "reference",
            "failure",
            "input",
        } or not all(
            isinstance(case.get(k), str)
            for k in ("profile", "operation", "engine", "failure", "input")
        ):
            raise ValueError
        name = case["profile"]
        expected = "scan_csv" if case["engine"] == "scan_csv" else "read_csv"
        if case["operation"] != expected:
            raise ValueError
        for op in operations(name):
            if (
                op.engine == case["engine"]
                and op.reference == case.get("reference", "")
                and op.symptom == SYMPTOMS.get(case["failure"])
                and dict(op.settings) == case.get("kwargs", {})
            ):
                return op, local_file(path.parent / case["input"], MAX_INPUT)
    except (ValueError, TypeError, RecursionError):
        raise Rejected(Failure.CONFIG) from None
    raise Rejected(Failure.CONFIG)
