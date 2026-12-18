"""Private comparators. Never persist a masked file."""

import csv
import io
import random
import re
from collections.abc import Sequence

from doppelbug.export import Observation


def layout_mask(source: bytes, seed: int = 40193) -> bytes:
    rng = random.Random(seed)

    def replace(match):
        value = match[0][0]
        base, width = (48, 10) if value < 58 else (65, 26) if value < 91 else (97, 26)
        return bytes([base + rng.randrange(width)])

    return re.sub(rb"[A-Za-z0-9]", replace, source)


def type_mask(source: bytes, sep: str, seed: int = 40193) -> bytes:
    rng = random.Random(seed)
    rows = csv.reader(
        io.StringIO(source.decode(), newline=""), delimiter=sep, strict=True
    )
    output = io.StringIO(newline="")
    writer = csv.writer(output, delimiter=sep, lineterminator="\n")
    for row in rows:
        masked = []
        for field in row:
            if not field:
                masked.append("")
            elif field.isdecimal():
                masked.append(str(rng.randrange(1, 100000)))
            elif re.fullmatch(r"[+-]?[0-9]+\.[0-9]+", field):
                masked.append(f"{rng.randrange(100)}.{rng.randrange(100):02d}")
            else:
                masked.append(f"v{rng.randrange(10000)}")
        writer.writerow(masked)
    return output.getvalue().encode()


def symptom_index(symptoms: Sequence[Observation], wanted: Observation) -> int | None:
    return next((i for i, value in enumerate(symptoms) if value == wanted), None)
