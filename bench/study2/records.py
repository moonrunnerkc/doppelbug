"""A fixed development run with one append-only directory per decision."""

import json
import time
from pathlib import Path
from typing import Any

from bench.integrity import record_once
from doppelbug.disclosure import scan
from doppelbug.envs import STATE
from doppelbug.export import Failure, Rejected, canonical, digest

BASE = Path(__file__).resolve().parent
LOCK = BASE / "manifest.json"
RUN = STATE / "study2"
MASKS = ("type", "layout")
PRODUCT = ("adaptive", "exhaustive")


def require(condition: bool) -> None:
    if not condition:
        raise Rejected(Failure.CONFIG)


def save(path: Path, content: bytes) -> None:
    record_once(path, content)
    path.chmod(0o400)


def schedule(plan: dict[str, Any]) -> list[tuple[int, str]]:
    return [
        (i, method) for i in range(len(plan["order"])) for method in plan["methods"]
    ]


def check_order(plan: dict[str, Any], rows: list[dict[str, Any]]) -> None:
    members = [name for a, b, _ in plan["pairs"] for name in (a, b)]
    require(
        len(set(members)) == len(members) and sorted(members) == sorted(plan["order"])
    )
    for i, (a, b, _) in enumerate(plan["pairs"]):
        require(set(plan["order"][2 * i : 2 * i + 2]) == {a, b})
    expected = schedule(plan)
    require(len(set(expected)) == len(expected))
    require([(row["slot"], row["method"]) for row in rows] == expected)


def read_checked(path: Path) -> dict[str, Any]:
    require(not path.is_symlink())
    checksum, entry = json.loads(path.read_bytes())
    require(digest(canonical(entry)) == checksum)
    if not isinstance(entry, dict):
        raise Rejected(Failure.CONFIG)
    return entry


def commit(path: Path, entry: dict[str, Any]) -> None:
    payload = canonical(entry)
    scan(payload)
    save(path, canonical([digest(payload), entry]))


def submission(folder: Path, row: dict[str, Any]) -> bytes | None:
    path = folder / "payload"
    require(not path.is_symlink())
    if row["sha256"] is None:
        require(not path.exists() or row["reason"] == "interrupted")
        return None
    content = path.read_bytes()
    require(digest(content) == row["sha256"])
    return content


def checked_rows(run: Path, plan: dict[str, Any]) -> list[dict[str, Any]]:
    rows = [read_checked(run / str(n) / "decision") for n in range(len(schedule(plan)))]
    check_order(plan, rows)
    require(
        read_checked(run / "closed")
        == {
            "plan": digest(canonical(plan)),
            "preparation": read_checked(run / "preparation"),
            "decisions": digest(canonical(rows)),
        }
    )
    return rows


def remaining(run: Path) -> float:
    return 6 * 3600 - (time.time() - float(read_checked(run / "start")["seconds"]))
