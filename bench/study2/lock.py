"""Build the public method description without evaluating any candidate."""

import json
import random
import subprocess
from dataclasses import asdict
from typing import Any

from bench.study2.qualify import FAMILIES, OP, specification
from bench.study2.records import BASE, LOCK, require
from doppelbug.catalog import catalog
from doppelbug.envs import ROOT, profile
from doppelbug.export import canonical, digest
from doppelbug.fingerprint import identify, matrix
from doppelbug.validate import LIMITS
from doppelbug.worker import RSS_LIMIT
from doppelbug.worker.protocol import MAX_INPUT


def manifest(revision: str) -> dict[str, Any]:
    qualification = json.loads((BASE / "qualification.json").read_bytes())
    require(qualification["selected"] == [[*FAMILIES, profile(OP.profile).id]])
    for name in FAMILIES:
        case = qualification["families"][name]
        require(
            case["verified"]
            and case["key"] == name
            and case["fixed"] == specification(name)["fixed"]
        )
        require(canonical(case["operation"]) == canonical(asdict(OP)))
    paths = [
        "docs/same-symptom-protocol.md",
        "bench/study2/qualification.json",
        "bench/study2/collection.md",
        "src/doppelbug/thresholds.toml",
        "pyproject.toml",
        "uv.lock",
        "envs/profiles.toml",
    ]
    for pattern in (
        "src/doppelbug/**/*.py",
        "bench/*.py",
        "bench/study2/*.py",
        "bench/baselines/*.py",
        "bench/privateworld/*.py",
        "bench/predicates/*.py",
        "tests/*.py",
        "envs/locks/*.lock",
    ):
        paths.extend(p.relative_to(ROOT).as_posix() for p in ROOT.glob(pattern))
    for name in FAMILIES:
        paths.extend(
            [f"bench/defects/{name}.toml", specification(name)["reproduction"]]
        )
    files = {p: digest((ROOT / p).read_bytes()) for p in sorted(paths)}
    order = list(FAMILIES)
    random.Random(40201).shuffle(order)
    return {
        "study": "development-2",
        "revision": revision,
        "files": files,
        "profiles": {
            p: json.loads(profile(p).descriptor)
            for p in [OP.profile, *(specification(k)["fixed"] for k in FAMILIES)]
        },
        "operation": asdict(OP),
        "binding": identify(OP),
        "catalog": catalog(8).id,
        "matrix": matrix(OP),
        "thresholds": LIMITS,
        "worker_bytes": RSS_LIMIT,
        "batch_bytes": MAX_INPUT,
        "method_seconds": 300,
        "read_seconds": 60,
        "measurement_hours": 6,
        "seeds": [40191, 40192, 40193, 40194, 40201, 40202],
        "pairs": qualification["selected"],
        "order": order,
        "methods": [
            "adaptive",
            "selected",
            *(f"fixed{i}" for i in range(1, len(matrix(OP)))),
            "symptom",
            "type",
            "layout",
            "exhaustive",
            "discovery",
        ],
    }


if __name__ == "__main__":
    require(not LOCK.exists())
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    plan = manifest(revision)
    subprocess.run(["git", "diff", "--quiet", "HEAD"], check=True)
    subprocess.run(
        ["git", "ls-files", "--error-unmatch", "--", *plan["files"]],
        stdout=subprocess.DEVNULL,
        check=True,
    )
    with LOCK.open("x") as output:
        output.write(json.dumps(plan, sort_keys=True, indent=2) + "\n")
