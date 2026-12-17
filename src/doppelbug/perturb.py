"""Private CSV localization and shared, deterministic perturbations."""

from __future__ import annotations

import csv
import io
import re
from array import array
from collections.abc import Callable

from doppelbug.export import Operation
from doppelbug.fingerprint import observe

BOM = b"\xef\xbb\xbf"
type Rows = list[list[str]]


def render(rows: Rows, sep: str, *, quote: bool = False, eol: str = "\n") -> bytes:
    output = io.StringIO(newline="")
    csv.writer(
        output,
        delimiter=sep,
        lineterminator=eol,
        quoting=csv.QUOTE_ALL if quote else csv.QUOTE_MINIMAL,
    ).writerows(rows)
    return output.getvalue().encode()


def parse(content: bytes, sep: str) -> Rows | None:
    try:
        rows = list(
            csv.reader(
                io.StringIO(content.decode("utf-8-sig"), newline=""),
                delimiter=sep,
                strict=True,
            )
        )
    except (csv.Error, UnicodeError):
        return None
    if len(rows) < 2 or not rows[0] or any(len(row) != len(rows[0]) for row in rows):
        return None
    return rows


def localize(op: Operation, content: bytes, budget: int = 64) -> bytes:
    """Retain record boundaries and only replace slices after a real read."""
    sep = dict(op.settings).get("sep", ",")

    def persists(candidate: bytes) -> bool:
        nonlocal budget
        if budget <= 0:
            return False
        budget -= 1
        return observe(op, [candidate])[0] == op.symptom

    # Latin-1 maps every byte one to one, including invalid UTF-8.
    stream = io.StringIO(content.decode("latin1"), newline="")
    offsets = array("Q", [0])
    try:
        for _ in csv.reader(stream, delimiter=sep, strict=True):
            offsets.append(stream.tell())
    except csv.Error:
        return content
    if len(offsets) < 3:
        return content
    original = content
    start, end = 1, len(offsets) - 1
    header = content[: offsets[1]]
    while end - start > 1 and budget >= 2:
        mid = (start + end) // 2
        for a, b in ((start, mid), (mid, end)):
            candidate = header + content[offsets[a] : offsets[b]]
            if persists(candidate):
                start, end = a, b
                break
        else:
            break
    if start != 1 or end != len(offsets) - 1:
        content = header + original[offsets[start] : offsets[end]]
    if len(content) > 1 << 20:
        return content
    rows = parse(content, sep)
    if rows is None:
        return content
    if start > 1:
        padding = render([["1"] * len(rows[0])], sep)
        if not persists(header + padding * (start - 1) + content[len(header) :]):
            return original
    while len(rows[0]) > 1 and budget >= 2:
        mid = len(rows[0]) // 2
        for block in (slice(mid), slice(mid, None)):
            reduced = [row[block] for row in rows]
            candidate = render(reduced, sep)
            if persists(candidate):
                rows, content = reduced, candidate
                break
        else:
            break
    return content


def variants(content: bytes, sep: str) -> tuple[bytes | None, ...]:
    rows = parse(content, sep)
    if rows is None:
        return (None,) * 9

    def change(transform: Callable[[str], str]) -> bytes | None:
        changed = [rows[0], *[[transform(cell) for cell in row] for row in rows[1:]]]
        return render(changed, sep) if changed != rows else None

    def shift(char: str) -> str:
        if char.isascii() and char.isalpha():
            base = 65 if char.isupper() else 97
            return chr(base + (ord(char) - base + 7) % 26)
        return char

    digits = change(
        lambda cell: re.sub("[0-9]", lambda m: str((int(m[0]) + 3) % 10), cell)
    )
    letters = change(lambda cell: "".join(map(shift, cell)))
    punctuation = change(
        lambda cell: re.sub("[^a-zA-Z0-9]", lambda m: "!" if m[0] != "!" else "?", cell)
    )
    length = change(lambda cell: re.sub("([0-9A-Za-z])", r"\1\1", cell, count=1))
    newline = "\n" if b"\r" in content else "\r\n"
    quoted = render(rows, sep, quote=True)
    if content == quoted:
        quoted = render(rows, sep)
    final = (
        content.removesuffix(b"\r\n")
        if content.endswith(b"\r\n")
        else content[:-1]
        if content.endswith((b"\n", b"\r"))
        else content + b"\n"
    )
    panel = (
        content[len(BOM) :] if content.startswith(BOM) else BOM + content,
        render(rows, sep, eol=newline),
        final,
        quoted,
        render([*rows, *rows[1:]], sep),
    )
    return (
        digits,
        letters,
        punctuation,
        length,
        *(item if item != content else None for item in panel),
    )
