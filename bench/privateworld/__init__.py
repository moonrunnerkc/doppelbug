"""Independent business file generator. Keep the registry local to the caller."""

import csv
import io
import random


def embed(
    public: bytes, sep: str, rows: int = 200_000, seed: int = 40192
) -> tuple[bytes, tuple[bytes, ...]]:
    rng = random.Random(seed)
    records = list(csv.reader(io.StringIO(public.decode(), newline=""), delimiter=sep))
    header, *trigger = records
    index = rng.randrange(rows - len(trigger) + 1)
    tokens = tuple(f"DBPRIVATE_{rng.getrandbits(80):020x}" for _ in range(4))
    output = io.StringIO(newline="")
    writer = csv.writer(output, delimiter=sep, lineterminator="\n")
    writer.writerow([tokens[0], *header[1:], tokens[1], "account"])
    for row in range(rows):
        if index <= row < index + len(trigger):
            measures = trigger[row - index]
        else:
            measures = [str(rng.randrange(100, 900000)) for _ in header]
        writer.writerow(
            [
                *measures,
                tokens[2] if row == 0 else "west",
                tokens[3] if row == 1 else f"C{row % 991}",
            ]
        )
    return output.getvalue().encode(), tuple(t.encode() for t in tokens)
