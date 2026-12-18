"""Commit a new development manifest or check the installed runtime read-only."""

import argparse
import json
import subprocess

from bench.study2.qualify import OP
from bench.study2.records import require
from bench.study3.plan import LOCK, Record, checked, manifest
from doppelbug.catalog import catalog
from doppelbug.envs import profile
from doppelbug.fingerprint import identify, matrix
from doppelbug.validate import LIMITS
from doppelbug.worker import RSS_LIMIT
from doppelbug.worker.protocol import MAX_INPUT


def runtime(plan: Record) -> None:
    for key, descriptor in plan["profiles"].items():
        require(json.loads(profile(key).descriptor) == descriptor)
    require(plan["binding"] == identify(OP) and plan["catalog"] == catalog(8).id)
    require(plan["matrix"] == matrix(OP) and plan["thresholds"] == LIMITS)
    require(plan["worker_bytes"] == RSS_LIMIT and plan["batch_bytes"] == MAX_INPUT)


def verify() -> Record:
    plan = checked()
    require(
        subprocess.check_output(["git", "show", "HEAD:bench/study3/manifest.json"])
        == LOCK.read_bytes()
    )
    runtime(plan)
    return plan


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--create", action="store_true")
    if parser.parse_args().create:
        revision = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True
        ).strip()
        plan = manifest(revision)
        runtime(plan)
        subprocess.run(["git", "diff", "--quiet", "HEAD"], check=True)
        subprocess.run(
            ["git", "ls-files", "--error-unmatch", "--", *plan["files"]],
            check=True,
            stdout=subprocess.DEVNULL,
        )
        with LOCK.open("x") as output:
            output.write(json.dumps(plan, sort_keys=True, indent=2) + "\n")
    else:
        verify()
