"""Exploratory disclosure on independent synthetic families. Export aggregates only."""

import json
import math
import random
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

from bench.development import attempt, write_case
from doppelbug.case import load
from doppelbug.fingerprint import exhaustive

SEED = 40194
FAMILIES = 8
MEMBERS = 2


def entropy(values):
    n = len(values)
    counts = Counter(values)
    plugin = -sum(k / n * math.log2(k / n) for k in sorted(counts.values()))
    return plugin + (len(counts) - 1) / (2 * n * math.log(2))


def estimates(train, test):
    pairs = train + test
    x, y = zip(*pairs, strict=True)
    information = entropy(x) + entropy(y) - entropy(pairs)
    by_output = defaultdict(Counter)
    labels = Counter()
    for attribute, observed in train:
        labels[attribute] += 1
        by_output[observed][attribute] += 1

    def majority(counts):
        return min(counts, key=lambda label: (-counts[label], label))

    default = majority(labels)
    predicted = [
        majority(by_output[value]) if value in by_output else default
        for _, value in test
    ]
    actual = [label for label, _ in test]
    return (
        information,
        sum(a == b for a, b in zip(predicted, actual, strict=True)) / len(test),
        actual.count(default) / len(test),
    )


def intervals(groups, draws=500):
    rng = random.Random(SEED)
    train = groups[::2]
    test = groups[1::2]

    def flatten(blocks):
        return [pair for block in blocks for pair in block]

    observed = estimates(flatten(train), flatten(test))
    samples = [
        estimates(
            flatten(rng.choices(train, k=len(train))),
            flatten(rng.choices(test, k=len(test))),
        )
        for _ in range(draws)
    ]
    summary = {}
    for label, point, column in zip(
        ("bits", "accuracy", "majority"),
        observed,
        zip(*samples, strict=True),
        strict=True,
    ):
        ordered = sorted(column)
        summary[label] = [
            round(x, 4)
            for x in (point, ordered[int(draws * 0.025)], ordered[int(draws * 0.975)])
        ]
    return summary


def population(family, member):
    rng = random.Random((SEED * FAMILIES + family) * MEMBERS + member)
    width = rng.choice([2, 4])
    length = rng.choice([4, 10])
    high = rng.randrange(2)
    comma = rng.randrange(2)
    marker = "." if comma else ","

    def amount():
        return str(rng.randrange(10000, 90000) if high else rng.randrange(10, 90))

    shape = family // 2
    suffix = (
        marker + "50",
        " " * (1 + family % 2) + ",",
        "\0" + ("Z" if family % 2 else "K"),
        "/" + amount(),
    )[shape]
    position = rng.randrange(length)
    token = f"DBPRIVATE_{rng.getrandbits(80):020x}"
    header = [token + "A", token + "B", *["tax" + str(i) for i in range(width - 2)]]
    rows = [";".join(header)]
    for row in range(length):
        value = amount() + (suffix if row == position else "")
        rows.append(
            ";".join([value, token + str(row), *[amount() for _ in range(width - 2)]])
        )
    attrs = {
        "shape": shape,
        "wide": int(width > 2),
        "long": int(length > 4),
        "high": high,
        "comma": comma,
    }
    return ("\n".join(rows) + "\n").encode(), (token.encode(),), attrs


def experiment():
    cells = defaultdict(lambda: defaultdict(lambda: [[] for _ in range(FAMILIES)]))
    for family in range(FAMILIES):
        for member in range(MEMBERS):
            content, registry, attrs = population(family, member)
            kwargs = {
                "sep": ";",
                "thousands": "," if attrs["comma"] else ".",
                "decimal": "." if attrs["comma"] else ",",
            }
            with tempfile.TemporaryDirectory() as scratch:
                directory = Path(scratch).resolve()
                spec = {"affected": "pandas302", "kwargs": kwargs}
                op, _ = load(write_case(directory, spec, content))
                fp = exhaustive(op, [content])[0]
                trial, _ = attempt(directory, "disclosure", registry)
            outputs = {
                "id": trial["id"],
                "refusal": trial["decision"]["reason"],
                "fingerprint": fp,
                "combined": trial["report_sha256"],
            }
            for key, attribute in attrs.items():
                for name, observed in outputs.items():
                    cells[key][name][family].append((attribute, observed))
    return {
        key: {name: intervals(groups) for name, groups in values.items()}
        for key, values in cells.items()
    }


if __name__ == "__main__":
    print(json.dumps(experiment(), sort_keys=True, indent=2))
