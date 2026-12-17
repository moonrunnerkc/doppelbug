"""Offline inventory and one-run primitives exercised on disposable cohorts."""

import fcntl
import hashlib
import os
import re
from contextlib import contextmanager
from pathlib import Path

from doppelbug.export import Failure, Rejected, canonical, digest


def commitment(root: Path) -> str:
    """Bind every relative name and byte without exposing per-file records."""
    if root.is_symlink() or not root.is_dir():
        raise Rejected(Failure.CONFIG)
    entries = []
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise Rejected(Failure.CONFIG)
        if path.is_dir():
            continue
        if not path.is_file() or path.stat().st_nlink != 1:
            raise Rejected(Failure.CONFIG)
        with path.open("rb") as stream:
            entries.append(
                (
                    path.relative_to(root).as_posix(),
                    hashlib.file_digest(stream, "sha256").hexdigest(),
                )
            )
    if not entries:
        raise Rejected(Failure.CONFIG)
    return digest(canonical(entries))


def record_once(path: Path, content: bytes) -> None:
    with os.fdopen(
        os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), "wb"
    ) as stream:
        stream.write(content)
        stream.flush()
        os.fsync(stream)
    directory = os.open(path.parent, os.O_DIRECTORY | os.O_RDONLY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)


@contextmanager
def claim(parent: Path, method: str, inventory: str, *, resume: bool = False):
    """A permanent claim identifies one immutable pair. Only one owner may resume."""
    if not all(re.fullmatch("[a-f0-9]{64}", value) for value in (method, inventory)):
        raise Rejected(Failure.CONFIG)
    if (
        parent.is_symlink()
        or parent.stat().st_mode & 0o077
        or parent.stat().st_uid != os.getuid()
    ):
        raise Rejected(Failure.CONFIG)
    key = digest(canonical([method, inventory]))
    run = parent / key
    if not resume:
        run.mkdir(mode=0o700)
        record_once(run / "claim", key.encode())
    if (
        run.is_symlink()
        or not (run / "claim").is_file()
        or (run / "claim").read_bytes() != key.encode()
    ):
        raise Rejected(Failure.CONFIG)
    with (run / "claim").open("rb") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield run


def evaluate(run: Path, count: int, submit, score):
    """Persist each phase before dispatch. Never call either stage twice."""
    if type(count) is not int or count <= 0:
        raise Rejected(Failure.CONFIG)
    total = run / "count"
    if not total.exists():
        record_once(total, str(count).encode())
    if total.read_bytes() != str(count).encode():
        raise Rejected(Failure.CONFIG)
    complete = interrupted = 0
    for number in range(count):
        case = run / str(number)
        if case.is_symlink():
            raise Rejected(Failure.CONFIG)
        if case.exists():
            marker = case / "complete"
            if marker.is_file():
                frozen = (case / "submission").read_bytes()
                verdict = (case / "verdict").read_bytes()
                if (case / "digest").read_bytes() != digest(
                    frozen
                ).encode() or marker.read_bytes() != digest(verdict).encode():
                    raise Rejected(Failure.CONFIG)
                complete += 1
            else:
                interrupted += 1
            continue
        case.mkdir(mode=0o700)
        record_once(case / "started", b"1")
        submission = submit(number)
        record_once(case / "submission", submission)
        record_once(case / "digest", digest(submission).encode())
        record_once(case / "scoring", b"1")
        frozen = (case / "submission").read_bytes()
        if frozen != submission:
            raise Rejected(Failure.CONFIG)
        verdict = score(number, frozen)
        record_once(case / "verdict", verdict)
        record_once(case / "complete", digest(verdict).encode())
        complete += 1
    return complete, interrupted
