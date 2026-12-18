"""Measure the locked development methods before launching independent scoring."""

import argparse
import fcntl
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from bench.development import attempt, write_case
from bench.study2.lock import manifest
from bench.study2.qualify import OP, source
from bench.study2.records import (
    BASE,
    LOCK,
    MASKS,
    PRODUCT,
    RUN,
    check_order,
    commit,
    read_checked,
    remaining,
    require,
    save,
    submission,
)
from bench.study2.retrieve import choose
from doppelbug.cache import public_index
from doppelbug.catalog import catalog
from doppelbug.disclosure import scan
from doppelbug.envs import ROOT, STATE
from doppelbug.export import Failure, Rejected, canonical, digest
from doppelbug.fingerprint import exhaustive
from doppelbug.worker import SANDBOX, supervise


def prepare() -> dict[str, Any]:
    before = time.monotonic_ns()
    tier = catalog(8)
    vectors = exhaustive(OP, [tier.regenerate(i) for i in range(len(tier.hashes))])
    selected, counts = choose(vectors, OP.symptom)
    elapsed = time.monotonic_ns() - before
    require(public_index(OP, tier) == vectors)
    return {
        "ms": round(elapsed / 1e6),
        "selected": selected,
        "counts": counts,
        "eligible": sum(v[0] == OP.symptom for v in vectors),
    }


def measure(
    directory: Path, method: str, selected: int, registry: tuple[bytes, ...]
) -> tuple[dict[str, Any], bytes | None]:
    if method in PRODUCT:
        trial, payload = attempt(directory, method, registry)
        decision = trial.pop("decision")
        return trial | decision, payload
    command = [sys.executable, "-I", str(BASE / "retrieve.py"), method, str(selected)]
    start = time.monotonic_ns()
    status, peak, output = supervise(command, directory, b"", 300)
    elapsed = round((time.monotonic_ns() - start) / 1e6)
    scan(output, registry)
    if status:
        raise Rejected(Failure.WORKER)
    decision = json.loads(output)
    payload = (
        (directory / "submission").read_bytes()
        if decision["reason"] == "submitted"
        else None
    )
    if payload is not None and method not in MASKS:
        scan(payload, registry)
    return decision | {
        "probes": len(decision.get("observations", {})),
        "ms": elapsed,
        "core_peak_bytes": peak,
    }, payload


def decide_once(
    folder: Path,
    slot: int,
    method: str,
    content: bytes,
    registry: tuple[bytes, ...],
    selected: int,
) -> dict[str, Any]:
    require(not folder.is_symlink())
    if (folder / "decision").exists():
        row = read_checked(folder / "decision")
        submission(folder, row)
        return row
    row = {
        "slot": slot,
        "method": method,
        "sha256": None,
        "level": None,
        "replay": "none",
    }
    if folder.exists():
        row["reason"] = "interrupted"
    else:
        folder.mkdir(mode=0o700)
        with tempfile.TemporaryDirectory() as scratch:
            directory = Path(scratch).resolve()
            write_case(
                directory,
                {"affected": OP.profile, "kwargs": dict(OP.settings)},
                content,
            )
            start = time.monotonic_ns()
            try:
                decision, payload = measure(directory, method, selected, registry)
            except (TimeoutError, Rejected) as error:
                if isinstance(error, Rejected) and error.reason != Failure.WORKER:
                    raise
                row.update(
                    reason="timeout"
                    if isinstance(error, TimeoutError)
                    else "infrastructure",
                    ms=round((time.monotonic_ns() - start) / 1e6),
                )
            else:
                row.update(decision)
                if payload is not None:
                    save(folder / "payload", payload)
                    row["sha256"] = digest(payload)
                if method in PRODUCT:
                    if row["reason"] == "accepted":
                        row["replay"] = "passed"
                    elif row["reason"] == "replay_mismatch":
                        row["replay"] = "failed"
    commit(folder / "decision", row)
    return row


def collect(run: Path, plan: dict[str, Any]) -> None:
    if not (run / "preparation").exists():
        require(not (run / "preparing").exists())
        save(run / "preparing", b"")
        commit(run / "preparation", prepare())
    preparation = read_checked(run / "preparation")
    rows: list[dict[str, Any]] = []
    for slot, name in enumerate(plan["order"]):
        content, registry = source(name)
        for method in plan["methods"]:
            require(remaining(run) > 300)
            rows.append(
                decide_once(
                    run / str(len(rows)),
                    slot,
                    method,
                    content,
                    registry,
                    preparation["selected"],
                )
            )
        for path in (STATE / "cache").glob("*.json"):
            scan(path.read_bytes(), registry)
    check_order(plan, rows)
    commit(
        run / "closed",
        {
            "plan": digest(canonical(plan)),
            "preparation": preparation,
            "decisions": digest(canonical(rows)),
        },
    )


def execute(resume: bool) -> None:
    os.umask(0o077)
    plan = json.loads(LOCK.read_bytes())
    require(canonical(plan) == canonical(manifest(plan["revision"])))
    require(RUN.resolve() == RUN and RUN.parent == ROOT / ".doppelbug")
    if not resume:
        RUN.mkdir(mode=0o700)
        commit(RUN / "start", {"plan": digest(canonical(plan)), "seconds": time.time()})
    with (RUN / "start").open("rb") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        require(read_checked(RUN / "start")["plan"] == digest(canonical(plan)))
        require(not (RUN / "scoring").exists())
        if not (RUN / "closed").exists():
            collect(RUN, plan)
        require(remaining(RUN) > 0)
        subprocess.run(
            [sys.executable, "-m", "bench.study2.score"],
            check=True,
            timeout=remaining(RUN),
        )


def main(resume: bool) -> None:
    try:
        execute(resume)
    except (OSError, Rejected, ValueError, subprocess.SubprocessError):
        raise SystemExit("Development run blocked or incomplete") from None


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--resume", action="store_true", help="Skip started development decisions"
    )
    args = parser.parse_args()
    child = f"from bench.study2.run import main; main({args.resume})"
    raise SystemExit(
        subprocess.call([*SANDBOX, sys.executable, "-c", child], timeout=6 * 3600)
    )
