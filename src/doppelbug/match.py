from collections import defaultdict

from doppelbug.fingerprint import MISSING, Vector


def classes(fingerprints: list[Vector]) -> dict[Vector, list[int]]:
    groups: dict[Vector, list[int]] = defaultdict(list)
    for index, fp in enumerate(fingerprints):
        if fp and all(item.outcome not in MISSING for item in fp):
            groups[fp].append(index)
    return dict(groups)


def nearest(private: Vector, catalog: list[Vector], limit: int = 5) -> list[int]:
    def distance(index: int) -> int:
        return sum(a != b for a, b in zip(private, catalog[index], strict=True))

    return sorted(range(len(catalog)), key=lambda index: (distance(index), index))[
        :limit
    ]
