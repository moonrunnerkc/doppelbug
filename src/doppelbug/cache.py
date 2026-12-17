"""Only catalog bytes regenerated here may enter the persistent index."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from doppelbug.catalog import Catalog
from doppelbug.envs import STATE
from doppelbug.export import (
    Failure,
    Observation,
    Operation,
    Rejected,
    canonical,
    digest,
)
from doppelbug.fingerprint import Vector, exhaustive, identify, matrix


def public_index(op: Operation, tier: Catalog) -> list[Vector]:
    key = digest(canonical([tier.id, identify(op)]))
    directory = STATE / "cache"
    path = directory / (key + ".json")
    if path.is_file():
        try:
            raw = path.read_bytes()
            if len(raw) > 8 << 20:
                raise ValueError
            checksum, rows = json.loads(raw)
            if (
                checksum != digest(canonical([key, rows]))
                or len(rows) != len(tier.hashes)
                or any(len(row) != len(matrix(op)) for row in rows)
            ):
                raise ValueError
            return [tuple(Observation.decode(obs) for obs in row) for row in rows]
        except (ValueError, TypeError, RecursionError, Rejected):
            raise Rejected(Failure.REPLAY) from None
    vectors = exhaustive(op, [tier.regenerate(i) for i in range(len(tier.hashes))])
    rows = [[[obs.outcome.value, obs.differences] for obs in fp] for fp in vectors]
    directory.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=directory, delete=False) as out:
        out.write(canonical([digest(canonical([key, rows])), rows]))
    Path(out.name).replace(path)
    return vectors
