"""Evaluate the two prespecified transitions without entering retrieval."""

import json
import os
import subprocess
import sys
import tempfile
import time
from dataclasses import asdict
from pathlib import Path
from typing import Any

from bench.privateworld import embed
from bench.study2.qualify import FAMILIES, OP, specification
from bench.study2.records import commit, require
from bench.verify import ABSENT, CONTROL, TRANSITION, record
from doppelbug.catalog import catalog
from doppelbug.disclosure import scan
from doppelbug.envs import interpreter, profile
from doppelbug.export import canonical
from doppelbug.worker import SANDBOX, run, supervise
from doppelbug.worker.protocol import MAX_BATCH, MAX_INPUT

BASE = Path(__file__).resolve().parent
SEEDS = (40192, 40301, 40302, 40303)
type Record = dict[str, Any]


def endpoints(inputs: list[bytes]) -> list[Record]:
    require(0 < len(inputs) <= MAX_BATCH and sum(map(len, inputs)) <= MAX_INPUT)
    checks: list[Record] = [{name: [] for name in FAMILIES} for _ in inputs]
    with tempfile.TemporaryDirectory() as scratch:
        directory = Path(scratch)
        for i, content in enumerate(inputs):
            with os.fdopen(
                os.open(
                    directory / str(i), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600
                ),
                "wb",
            ) as stream:
                stream.write(content)
        for key, families in [
            (OP.profile, FAMILIES),
            *((specification(n)["fixed"], (n,)) for n in FAMILIES),
        ]:
            profile(key)
            try:
                status, _, output = supervise(
                    [str(interpreter(key)), "-I", str(BASE / "endpoint.py")],
                    directory,
                    canonical([dict(OP.settings), families, len(inputs)]) + b"\n",
                    60,
                )
            except TimeoutError:
                readings = [["timeout"] * len(families)] * len(inputs)
            else:
                if status or len(output.splitlines()) != len(inputs):
                    readings = [["worker"] * len(families)] * len(inputs)
                else:
                    readings = [json.loads(line) for line in output.splitlines()]
            for check, reading in zip(checks, readings, strict=True):
                for name, value in zip(families, reading, strict=True):
                    check[name].append(value)
    return checks


def disposition(check: Record) -> str:
    first, second = (tuple(check[n]) for n in FAMILIES)
    if first == second == TRANSITION:
        return "dual"
    if first == second == ABSENT:
        return "neither"
    if first == TRANSITION and second == ABSENT:
        return FAMILIES[0]
    if first == ABSENT and second == TRANSITION:
        return FAMILIES[1]
    return "excluded"


def inspect_files(inputs: list[bytes]) -> list[Record]:
    pairs = endpoints(inputs)
    readings = run(OP.profile, OP.engine, dict(OP.settings), inputs, compare=True)
    return [
        {"endpoints": pair, "label": disposition(pair), "initial": asdict(obs)}
        for pair, obs in zip(pairs, readings.observations, strict=True)
    ]


def fixture(name: str, seed: int) -> tuple[bytes, tuple[bytes, ...]]:
    return embed(CONTROL[name][-1], dict(OP.settings)["sep"], seed=seed)


def qualify() -> Record:
    start = time.monotonic()
    prior = json.loads((BASE.parent / "study2/manifest.json").read_bytes())
    tier = catalog(8)
    require(tier.id == prior["catalog"])
    for name, descriptor in prior["profiles"].items():
        require(json.loads(profile(name).descriptor) == descriptor)
    checks = inspect_files([tier.regenerate(i) for i in range(256)])
    entries = [
        dict(index=i, sha256=tier.hashes[i], **check) for i, check in enumerate(checks)
    ]
    groups = {
        label: [r["index"] for r in entries if r["label"] == label]
        for label in (*FAMILIES, "neither", "dual", "excluded")
    }
    sources = []
    controls = {}
    for name in FAMILIES:
        _, public = record(name)
        controls[name] = dict(
            zip(
                ("public", "ordinary", "unrelated", "fresh"),
                inspect_files([public, *CONTROL[name]]),
                strict=True,
            )
        )
    for seed in SEEDS:
        for name in FAMILIES:
            content, tokens = fixture(name, seed)
            require(all(t in content for t in tokens))
            check = inspect_files([content])[0]
            sources.append(dict(name=name, seed=seed, **check))
            scan(canonical(sources), tokens)
    return {
        "catalog": tier.id,
        "entries": entries,
        "groups": groups,
        "controls": controls,
        "sources": sources,
        "seconds": round(time.monotonic() - start, 2),
    }


def save_audit() -> None:
    os.umask(0o077)
    path = BASE / "audit.json"
    require(not path.exists())
    commit(path, qualify())


if __name__ == "__main__":
    if sys.argv[1:]:
        raise SystemExit(2)
    raise SystemExit(
        subprocess.call(
            [
                *SANDBOX,
                sys.executable,
                "-c",
                "from bench.study3.audit import save_audit; save_audit()",
            ],
            timeout=7200,
        )
    )
