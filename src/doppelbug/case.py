import os
import stat
from pathlib import Path

from doppelbug.export import Failure, Rejected


def local_file(path: Path, limit: int) -> bytes:
    if (
        any(character in str(path) for character in "*?[]:")
        or ".." in path.parts
        or any(parent.is_symlink() for parent in path.parents)
    ):
        raise Rejected(Failure.CONFIG)
    try:
        with os.fdopen(
            os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW), "rb"
        ) as source:
            info = os.fstat(source.fileno())
            if not stat.S_ISREG(info.st_mode) or info.st_size > limit:
                raise Rejected(Failure.CONFIG)
            content = source.read(limit + 1)
            if len(content) > limit:
                raise Rejected(Failure.CONFIG)
            return content
    except (OSError, ValueError):
        raise Rejected(Failure.CONFIG) from None
