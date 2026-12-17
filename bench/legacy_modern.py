"""Run all five known families through the ordinary synthetic case interface."""

import json
import tempfile
from pathlib import Path

from bench.development import attempt, write_case
from doppelbug.legacy import SAMPLES, example


def run_samples():
    outcomes = {}
    for label, cell in SAMPLES.items():
        settings = {"sep": ";"}
        if label == "Letter k":
            settings["decimal"] = "\u066b"
        elif label == "Signed exponent":
            settings["decimal"] = ","
        else:
            settings["thousands"] = "\u202f"
        source = example(cell, True).encode()
        with tempfile.TemporaryDirectory() as scratch:
            directory = Path(scratch).resolve()
            write_case(directory, {"affected": "legacy", "kwargs": settings}, source)
            trial, _ = attempt(directory, "modern", ())
            outcomes[label] = trial
    return outcomes


if __name__ == "__main__":
    print(json.dumps(run_samples(), sort_keys=True, indent=2))
