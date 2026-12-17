"""Development-only discovery measurements, without private inputs."""

import json
import statistics
import time

from doppelbug.case import operations
from doppelbug.catalog import catalog
from doppelbug.fingerprint import matrix
from doppelbug.match import classes
from doppelbug.worker import run


def measure(name, settings, size):
    op = next(
        item
        for item in operations(name)
        if item.engine == "c"
        and dict(item.settings) == settings
        and item.symptom.differences == 20
    )
    tier = catalog(8)
    files = [tier.regenerate(i) for i in range(size)]
    costs = []
    columns = []
    peaks = []
    for options in matrix(op):
        before = time.monotonic_ns()
        readings = run(name, "c", options, files, compare=True)
        costs.append(round((time.monotonic_ns() - before) / 1e6))
        columns.append(readings.observations)
        peaks.append(readings.peak_bytes)
    patterns = list(zip(*columns, strict=True))
    return {
        "catalog": tier.id,
        "profile": name,
        "settings": settings,
        "entries": size,
        "bytes": sum(map(len, files)),
        "milliseconds": costs,
        "median_ms": statistics.median(costs),
        "peak_worker_bytes": max(peaks),
        "distinct": {
            str(n): len(classes(patterns[:n]))
            for n in (8, 16, 32, 64, 128, 256)
            if n <= size
        },
    }


if __name__ == "__main__":
    print(
        json.dumps(
            [
                measure(name, opts, size)
                for size in (32, 256)
                for name, opts in (
                    ("pandas302", {"sep": ";", "thousands": ","}),
                    ("pandas303", {}),
                )
            ],
            indent=2,
        )
    )
