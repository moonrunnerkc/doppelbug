"""Worker entry point. Values are returned only for public replay."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from doppelbug.legacy import CATALOG, SAMPLES, SETTINGS, example
from doppelbug.targets.readers import legacy_pair
from doppelbug.worker.protocol import read_handle


def projection(text: str, public_replay: bool = False) -> list[list[object]]:
    readings = []
    for _, kwargs in SETTINGS:
        left, right = legacy_pair(text, kwargs)
        if public_replay:
            readings.append([left.tolist()[0], right.tolist()[0], left.equals(right)])
        else:
            readings.append([str(left.dtype), str(right.dtype), left.equals(right)])
    return readings


def main() -> None:
    mode, number = json.loads(sys.stdin.buffer.readline(128))
    if mode == "replay" and type(number) is int and 1 <= number <= len(CATALOG):
        print(json.dumps(projection(example(CATALOG[number - 1]), True)))
        return
    if mode not in {"demo", "catalog", "large", "sample"}:
        raise ValueError
    for cell in CATALOG:
        print(json.dumps(projection(example(cell, mode == "large"))))
    if mode == "sample":
        print(json.dumps(projection(example(read_handle(0).decode(), True))))
    if mode == "demo":
        for cell in SAMPLES.values():
            print(json.dumps(projection(example(cell, True))))


if __name__ == "__main__":
    main()
