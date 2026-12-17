import base64
import binascii
import re
from pathlib import Path

from doppelbug.export import Failure, Rejected


def scan(content: bytes, tokens: tuple[bytes, ...] = ()) -> None:
    def contaminated(block: bytes) -> bool:
        return b"DBPRIVATE_" in block or any(token in block for token in tokens)

    if contaminated(content):
        raise Rejected(Failure.EXPORT)
    for match in re.finditer(rb"[a-zA-Z0-9+/]{12,}={0,2}", content):
        encoded = match[0]
        try:
            decoded = base64.b64decode(encoded + b"===")
        except binascii.Error:
            continue
        if contaminated(decoded):
            raise Rejected(Failure.EXPORT)
    for match in re.finditer(rb"[0-9a-fA-F]{20,}", content):
        if len(match[0]) % 2 == 0 and contaminated(bytes.fromhex(match[0].decode())):
            raise Rejected(Failure.EXPORT)


def sizes(directory: Path) -> dict[str, int]:
    files = {}
    for name in ("REPORT.md", "evidence.json", "repro.py"):
        path = directory / name
        if not path.exists() and name == "repro.py":
            continue
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 1048576:
            raise Rejected(Failure.EXPORT)
        content = path.read_bytes()
        scan(content)
        files[name] = len(content)
    return files
