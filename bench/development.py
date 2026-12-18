"""Synthetic development-only runs. The independent scorer receives sealed submissions."""

import base64
import json
import re
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from bench.baselines import layout_mask, symptom_index, type_mask
from bench.privateworld import embed
from bench.verify import BASE, TRANSITION, record, score
from doppelbug.cache import public_index
from doppelbug.case import load
from doppelbug.catalog import catalog
from doppelbug.disclosure import scan
from doppelbug.envs import STATE
from doppelbug.export import Failure, Rejected, canonical, digest
from doppelbug.worker import supervise


def write_case(directory: Path, spec: dict[str, Any], source: bytes) -> Path:
    path = directory / "case.toml"
    path.write_text(
        f'''profile = "{spec["affected"]}"
operation = "read_csv"
engine = "c"
reference = "python"
failure = "dtype_value"
input = "source.csv"
[kwargs]
'''
        + "".join(
            f"{key} = {json.dumps(value)}\n" for key, value in spec["kwargs"].items()
        )
    )
    (directory / "source.csv").touch(mode=0o600)
    (directory / "source.csv").write_bytes(source)
    return path


def attempt(
    directory: Path, label: str, registry: tuple[bytes, ...]
) -> tuple[dict[str, Any], bytes | None]:
    command = [
        str(Path(sys.executable).with_name("doppelbug")),
        "reproduce",
        "case.toml",
        "--output",
        label,
    ]
    if label == "exhaustive":
        command.append("--exhaustive")
    before = time.monotonic_ns()
    status, peak, output = supervise(command, directory, b"", 300)
    elapsed = round((time.monotonic_ns() - before) / 1e6)
    scan(output, registry)
    if status:
        raise Rejected(Failure.WORKER)
    report = directory / label
    files = {path.name: path.read_bytes() for path in sorted(report.iterdir())}
    for content in files.values():
        scan(content, registry)
    summary = json.loads(output)
    submission = None
    if summary["decision"]["reason"] == "accepted":
        payload = re.search(
            rb'csv_bytes = base64.b64decode\("([^"]+)"\)', files["repro.py"]
        )
        if not payload:
            raise Rejected(Failure.EXPORT)
        submission = base64.b64decode(payload[1], validate=True)
        scan(submission, registry)
    hashes = {name: digest(content) for name, content in files.items()}
    return {
        "decision": summary["decision"],
        "id": summary["identifier"],
        "probes": len(summary["trace"]),
        "ms": elapsed,
        "core_peak_bytes": peak,
        "report_sha256": digest(canonical(hashes)),
    }, submission


def run_case(name):
    spec, public = record(name)
    sep = spec["kwargs"].get("sep", ",")
    source, registry = embed(public, sep)
    with tempfile.TemporaryDirectory() as scratch:
        directory = Path(scratch).resolve()
        op, _ = load(write_case(directory, spec, source))
        tier = catalog(8)
        public_index(op, tier)
        trials = {}
        submissions = {}
        for label in ("adaptive", "repeat", "exhaustive"):
            trials[label], submission = attempt(directory, label, registry)
            if submission is not None:
                submissions[label] = submission
        if (
            trials["adaptive"]["report_sha256"] != trials["repeat"]["report_sha256"]
            or trials["adaptive"]["decision"] != trials["exhaustive"]["decision"]
        ):
            raise Rejected(Failure.WORKER)
        for label, fn in (
            ("type", lambda: type_mask(source, sep)),
            ("layout", lambda: layout_mask(source)),
            ("symptom", lambda: retrieve(op, tier)),
        ):
            start = time.monotonic_ns()
            masked = fn()
            trials[label] = {"ms": round((time.monotonic_ns() - start) / 1e6)}
            if masked is not None:
                submissions[label] = masked
        # Keep exact submissions in this private directory until scoring ends.
        for label, content in submissions.items():
            target = directory / (label + ".bin")
            target.touch(mode=0o600)
            target.write_bytes(content)
        submitted = tuple(submissions)
        frozen = [(directory / (label + ".bin")).read_bytes() for label in submitted]
        endpoints = score(spec, [source, *frozen])
        if endpoints[0] != TRANSITION:
            raise Rejected(Failure.WORKER)
        for label, pair in zip(submitted, endpoints[1:], strict=True):
            trials[label]["endpoints"] = pair
            trials[label]["correct"] = pair == TRANSITION
        for path in (STATE / "cache").glob("*.json"):
            scan(path.read_bytes(), registry)
        scan(canonical(trials), registry)
        return trials


def retrieve(op, tier):
    from doppelbug.fingerprint import observe

    files = [tier.regenerate(i) for i in range(len(tier.hashes))]
    index = symptom_index(observe(op, files), op.symptom)
    return files[index] if index is not None else None


def development():
    verified = json.loads((BASE / "verification.json").read_bytes())
    return {
        name: run_case(name) for name in sorted(verified) if verified[name]["verified"]
    }


if __name__ == "__main__":
    print(json.dumps(development(), sort_keys=True, indent=2))
