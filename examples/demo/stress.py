"""Generate the large stand-in locally and remove it before replay."""

import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from bench.development import write_case
from bench.privateworld import embed
from bench.verify import record
from doppelbug.disclosure import scan
from doppelbug.export import Failure, Rejected, canonical
from doppelbug.worker import supervise


def stress(rows=10_000_000):
    spec, public = record("grouping")
    source, registry = embed(public, ";", rows=rows)
    summary = {"rows": rows, "bytes": len(source)}
    with tempfile.TemporaryDirectory() as scratch:
        directory = Path(scratch).resolve()
        write_case(directory, spec, source)
        del source
        before = time.monotonic_ns()
        code, peak, output = supervise(
            [
                str(Path(sys.executable).with_name("doppelbug")),
                "reproduce",
                "case.toml",
                "--output",
                "report",
            ],
            directory,
            b"",
            300,
        )
        summary.update(
            ms=round((time.monotonic_ns() - before) / 1e6), core_peak_bytes=peak
        )
        scan(output, registry)
        if code:
            return {**summary, "reason": Failure.WORKER.value}
        for item in (directory / "report").iterdir():
            scan(item.read_bytes(), registry)
        evidence = json.loads(output)
        summary["decision"] = evidence["decision"]
    if evidence["identifier"]:
        replay = subprocess.run(
            ["doppelbug", "replay", evidence["identifier"]],
            capture_output=True,
            check=True,
        )
        scan(replay.stdout + replay.stderr, registry)
        if json.loads(replay.stdout)["differences"] != 20:
            raise Rejected(Failure.REPLAY)
        summary["replayed"] = True
        summary["identifier"] = evidence["identifier"]
    return summary


if __name__ == "__main__":
    print(canonical(stress()).decode())
