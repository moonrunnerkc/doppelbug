"""Read-only certification of the catalog, source assignments and schedule."""

import json
import random
from pathlib import Path
from typing import Any

from bench.study2.records import read_checked, require
from doppelbug.catalog import Catalog
from doppelbug.envs import ROOT, STATE
from doppelbug.export import Verdict, canonical, digest

BASE = Path(__file__).resolve().parent
LOCK = BASE / "manifest.json"
RUN = STATE / "study3"
FAMILIES = ("grouping", "nul")
METHODS = [
    "full",
    "selected",
    "strings",
    "header",
    "grouping_mark",
    "two",
    "discovery",
    "symptom",
]
SYMPTOM = {"outcome": "ok", "differences": 20, "signal": 0}
ABSENT = [Verdict.ABSENT] * 2
CHANGE = [Verdict.FAIL, Verdict.PASS]
type Record = dict[str, Any]


def family(check: Record) -> str:
    states = check["endpoints"]
    require(set(states) == set(FAMILIES))
    labels = {
        (True, False): "grouping",
        (False, True): "nul",
        (True, True): "dual",
        (False, False): "neither",
    }
    if any(v not in (ABSENT, CHANGE) for v in states.values()):
        return "excluded"
    return labels[states["grouping"] == CHANGE, states["nul"] == CHANGE]


def view_hash(tier: Catalog, indices: list[int]) -> str:
    require(bool(indices) and indices == sorted(set(indices)))
    return digest(canonical([tier.id, indices]))


def views(audit: Record, tier: Catalog) -> list[Record]:
    entries = audit["entries"]
    require(tier.id == audit["catalog"] and len(entries) == len(tier.hashes))
    seen: dict[str, Record] = {}
    for i, r in enumerate(entries):
        key = digest(tier.regenerate(i))
        require(i == r["index"] and key == r["sha256"] and family(r) == r["label"])
        check = {k: r[k] for k in ("initial", "endpoints")}
        require(seen.setdefault(key, check) == check)
    groups = audit["groups"]
    require(set(groups) == {*FAMILIES, "neither", "dual", "excluded"})
    for name, ids in groups.items():
        require(ids == [r["index"] for r in entries if family(r) == name])
    common = set(range(len(entries))).difference(groups["dual"], groups["excluded"])
    output = []
    for withdrawn in (None, *FAMILIES):
        ids = sorted(common.difference(groups.get(withdrawn, [])))
        for name in FAMILIES:
            witnesses = set(ids).intersection(groups[name])
            require(
                not witnesses
                if name == withdrawn
                else any(entries[i]["initial"] == SYMPTOM for i in witnesses)
            )
        output.append(
            {"withdrawn": withdrawn, "ids": ids, "digest": view_hash(tier, ids)}
        )
    return output


def sources(audit: Record) -> list[Record]:
    recipes = [(seed, n) for seed in (40192, 40301, 40302, 40303) for n in FAMILIES]
    require([(r["seed"], r["name"]) for r in audit["sources"]] == recipes)
    slots = []
    for r in audit["sources"]:
        name = r["name"]
        controls = audit["controls"][name]
        triggers = [r, controls["public"], controls["fresh"]]
        ok = all(
            family(c) == name and c["initial"] == SYMPTOM for c in triggers
        ) and all(
            controls[k]["endpoints"][name] == ABSENT for k in ("ordinary", "unrelated")
        )
        slots.append({"name": name, "seed": r["seed"], "eligible": ok})
    return slots


def schedule(slots: list[Record], catalogs: list[Record]) -> list[Record]:
    rng = random.Random(40304)
    methods = METHODS.copy()
    order = list(range(len(catalogs)))
    rng.shuffle(methods)
    rng.shuffle(order)
    rows = []
    for slot, source in enumerate(slots):
        for view in order:
            for method in methods:
                rows.append(
                    {
                        "slot": slot,
                        "method": method,
                        "view": catalogs[view]["digest"],
                        "eligible": source["eligible"],
                    }
                )
        order = order[1:] + order[:1]
        methods = methods[1:] + methods[:1]
    require(len({(r["slot"], r["method"], r["view"]) for r in rows}) == len(rows))
    return rows


def manifest(revision: str) -> Record:
    prior_path = BASE.parent / "study2/manifest.json"
    require(
        digest(prior_path.read_bytes())
        == "e3c62d0ebd7e415e70107934197d51827e683104e45f91cbfaff7c027555e42a"
    )
    prior = json.loads(prior_path.read_bytes())
    files = prior["files"]
    for name, sha in files.items():
        require(digest((ROOT / name).read_bytes()) == sha)
    for path in [
        prior_path,
        ROOT / "docs/absent-catalog-protocol.md",
        BASE / "audit.json",
        ROOT / "tests/test_study3.py",
        *BASE.glob("*.py"),
        *prior_path.parent.glob("*.py"),
        *(ROOT / "src/doppelbug").rglob("*.py"),
    ]:
        require(path.resolve() == path)
        files[path.relative_to(ROOT).as_posix()] = digest(path.read_bytes())
    audit = read_checked(BASE / "audit.json")
    require(audit["catalog"] == prior["catalog"])
    catalogs = views(audit, Catalog.generate(8))
    slots = sources(audit)
    return {
        **{
            k: prior[k]
            for k in (
                "profiles",
                "operation",
                "binding",
                "catalog",
                "matrix",
                "thresholds",
                "worker_bytes",
                "batch_bytes",
                "method_seconds",
                "read_seconds",
                "measurement_hours",
            )
        },
        "study": "development-3",
        "revision": revision,
        "protocol": "5479547dff32d52103fda728415a482ea91acebf",
        "files": files,
        "sources": slots,
        "views": catalogs,
        "methods": METHODS,
        "schedule": schedule(slots, catalogs),
        "order_seed": 40304,
        "concurrency": 8,
        "qualification_hours": 2,
    }


def checked() -> Record:
    plan: Record = json.loads(LOCK.read_bytes())
    require(plan == manifest(plan["revision"]))
    require(
        LOCK.read_bytes()
        == (json.dumps(plan, sort_keys=True, indent=2) + "\n").encode()
    )
    return plan
