"""One development run. Dispatch in locked order and close before scoring."""

import argparse
import fcntl
import json
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from bench.development import write_case
from bench.study2.qualify import OP
from bench.study2.records import (
    commit,
    read_checked,
    remaining,
    require,
    save,
    submission,
)
from bench.study2.retrieve import choose
from bench.study3.audit import fixture
from bench.study3.lock import verify
from bench.study3.plan import BASE, RUN, Record, view_hash
from doppelbug.catalog import catalog
from doppelbug.disclosure import scan
from doppelbug.export import Failure, Rejected, canonical, digest
from doppelbug.fingerprint import exhaustive, identify
from doppelbug.worker import SANDBOX, supervise


def prepare(ids: list[int]) -> Record:
    before = time.monotonic_ns()
    tier = catalog(8)
    vectors = exhaustive(OP, [tier.regenerate(i) for i in ids])
    selected, counts = choose(vectors, OP.symptom)
    cache = {
        "binding": identify(OP),
        "ids": ids,
        "digest": view_hash(tier, ids),
        "vectors": [[[o.outcome, o.differences] for o in v] for v in vectors],
    }
    return {
        "cache": cache,
        "selected": selected,
        "counts": counts,
        "ties": [i for i, c in enumerate(counts, 1) if c == max(counts)],
        "ms": round((time.monotonic_ns() - before) / 1e6),
    }


def measure(
    method: str, cache: Record, source: bytes, tokens: tuple[bytes, ...]
) -> tuple[Record, bytes | None]:
    with tempfile.TemporaryDirectory() as scratch:
        directory = Path(scratch).resolve()
        write_case(
            directory, {"affected": OP.profile, "kwargs": dict(OP.settings)}, source
        )
        raw = canonical(cache)
        scan(raw, tokens)
        (directory / "active").write_bytes(raw)
        command = [sys.executable, "-I", str(BASE / "matcher.py"), method, digest(raw)]
        start = time.monotonic_ns()
        status, peak, output = supervise(command, directory, b"", 300)
        elapsed = round((time.monotonic_ns() - start) / 1e6)
        scan(output, tokens)
        if status:
            raise Rejected(Failure.WORKER)
        decision = json.loads(output)
        path = directory / "submission"
        payload = path.read_bytes() if path.exists() else None
        if payload is not None:
            scan(payload, tokens)
        if method == "full":
            hashes = {}
            for path in sorted((directory / "report").iterdir()):
                content = path.read_bytes()
                scan(content, tokens)
                hashes[path.name] = digest(content)
            require(("repro.py" in hashes) == (decision["reason"] == "accepted"))
            decision["report_sha256"] = digest(canonical(hashes))
        return decision | {"ms": elapsed, "peak_bytes": peak}, payload


def attempt(
    folder: Path, job: Record, cache: Record, source: bytes, tokens: tuple[bytes, ...]
) -> Record:
    require(not folder.is_symlink() and cache["digest"] == job["view"])
    if (folder / "decision").exists():
        row = read_checked(folder / "decision")
        require(row["job"] == job)
        submission(folder, row)
        return row
    row = {
        "job": job,
        "sha256": None,
        "stage": "dispatch",
        "reason": "interrupted",
    }
    if not folder.exists():
        folder.mkdir(mode=0o700)
        if job["eligible"]:
            start = time.monotonic_ns()
            try:
                decision, payload = measure(job["method"], cache, source, tokens)
            except (TimeoutError, Rejected) as error:
                if isinstance(error, Rejected) and error.reason != Failure.WORKER:
                    raise
                row.update(
                    reason="timeout"
                    if isinstance(error, TimeoutError)
                    else "infrastructure",
                    stage="unknown",
                    ms=round((time.monotonic_ns() - start) / 1e6),
                )
            else:
                row.update(decision)
                if payload is not None:
                    save(folder / "payload", payload)
                    row["sha256"] = digest(payload)
        else:
            row["reason"] = "ineligible"
    scan(canonical(row), tokens)
    commit(folder / "decision", row)
    return row


def collect(root: Path, plan: Record) -> None:
    if not (root / "preparation").exists():
        save(root / "preparing", b"")
        prepared = {v["digest"]: prepare(v["ids"]) for v in plan["views"]}
        commit(root / "preparation", prepared)
    prepared = read_checked(root / "preparation")
    for view in plan["views"]:
        cache = prepared[view["digest"]]["cache"]
        require(cache["ids"] == view["ids"] and cache["binding"] == plan["binding"])
    rows: list[Record] = []
    with ThreadPoolExecutor(plan["concurrency"]) as pool:
        for slot, recipe in enumerate(plan["sources"]):
            content, registry = fixture(recipe["name"], recipe["seed"])
            require(all(t in content for t in registry))
            pending = []
            for n, job in enumerate(plan["schedule"]):
                if job["slot"] == slot:
                    require(remaining(root) > 300)
                    pending.append(
                        pool.submit(
                            attempt,
                            root / str(n),
                            job,
                            prepared[job["view"]]["cache"],
                            content,
                            registry,
                        )
                    )
            rows.extend(future.result() for future in pending)
    require([r["job"] for r in rows] == plan["schedule"])
    commit(
        root / "closed",
        {
            "plan": digest(canonical(plan)),
            "preparation": digest(canonical(prepared)),
            "decisions": digest(canonical(rows)),
        },
    )


def execute(resume: bool) -> None:
    os.umask(0o077)
    plan = verify()
    require(RUN.resolve() == RUN)
    if not resume:
        RUN.mkdir(mode=0o700)
        commit(RUN / "start", {"plan": digest(canonical(plan)), "seconds": time.time()})
    require(not RUN.stat().st_mode & 0o077)
    with (RUN / "start").open("rb") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        require(read_checked(RUN / "start")["plan"] == digest(canonical(plan)))
        require(not (RUN / "scoring").exists() and remaining(RUN) > 0)
        if not (RUN / "closed").exists():
            collect(RUN, plan)
        require(remaining(RUN) > 0)
        subprocess.run(
            [sys.executable, "-m", "bench.study3.score"],
            check=True,
            timeout=remaining(RUN),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    child = f"from bench.study3.run import execute; execute({args.resume})"
    raise SystemExit(
        subprocess.call([*SANDBOX, sys.executable, "-c", child], timeout=21600)
    )
