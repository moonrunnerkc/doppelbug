"""Summarize nested public catalogs without processing private inputs."""

import json
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from doppelbug.case import operations
from doppelbug.catalog import catalog
from doppelbug.export import Observation, Symbol
from doppelbug.fingerprint import MISSING, exhaustive, observe
from doppelbug.perturb import variants
from doppelbug.worker.protocol import MAX_BATCH


def summarize(op, tier, start):
    files = [tier.regenerate(i) for i in range(start, start + MAX_BATCH)]
    patterns = exhaustive(op, files)
    edits = [
        variants(content, dict(op.settings).get("sep", ","))[:4] for content in files
    ]
    readings = iter(
        observe(
            op, [change for group in edits for change in group if change is not None]
        )
    )
    rows = []
    for fp, changes in zip(patterns, edits, strict=True):
        signature = []
        for candidate in changes:
            if candidate is None:
                signature.append("inapplicable")
            else:
                outcome = next(readings)
                signature.append(
                    "inconclusive"
                    if outcome.outcome in MISSING
                    else "persists"
                    if outcome == op.symptom
                    else "vanishes"
                )
        rows.append((fp, tuple(signature)))
    return rows


def measure(name, settings, bits, workers):
    tier = catalog(bits)
    op = next(
        item
        for item in operations(name)
        if item.engine == "c"
        and dict(item.settings) == settings
        and item.symptom.differences == 20
    )
    discovery = Counter()
    invariance = Counter()
    features = Counter()
    curve = {}
    before = time.monotonic()
    seen = 0
    with ThreadPoolExecutor(max_workers=workers) as pool:
        starts = range(0, len(tier.hashes), MAX_BATCH)
        for batch in pool.map(lambda start: summarize(op, tier, start), starts):
            for vector, signature in batch:
                if all(item.outcome not in MISSING for item in vector):
                    discovery[vector] += 1
                if "inconclusive" not in signature and "inapplicable" not in signature:
                    invariance[signature] += 1
                if any(item != Observation(Symbol.OK) for item in vector):
                    features[seen % 32] += 1
                seen += 1
                if seen >= 256 and seen & (seen - 1) == 0:
                    curve[str(seen)] = {
                        "distinct": len(discovery),
                        "comparable": discovery.total(),
                        "distinct_complete_invariance": len(invariance),
                        "complete_invariance": invariance.total(),
                        "always_agree_features": sorted(set(range(32)) - set(features)),
                    }
    return {
        "catalog": tier.id,
        "profile": name,
        "workers": workers,
        "elapsed_seconds": round(time.monotonic() - before, 3),
        "curve": curve,
    }


if __name__ == "__main__":
    for profile, settings in (
        ("pandas302", {"sep": ";", "thousands": ","}),
        ("pandas303", {}),
    ):
        print(json.dumps(measure(profile, settings, 16, 8), sort_keys=True), flush=True)
