import re
import tempfile
from dataclasses import dataclass
from pathlib import Path

from doppelbug import generator
from doppelbug.envs import STATE
from doppelbug.export import Failure, Rejected, canonical, digest

TIERS = (8, 12, 16)


def compact(tier: int, index: int) -> bytes:
    if tier not in TIERS or type(index) is not int or not 0 <= index < 1 << tier:
        raise Rejected(Failure.REPLAY)
    return index.to_bytes(1 if tier == 8 else 2, "big")


def expand(tier: int, encoded: bytes) -> int:
    index = int.from_bytes(encoded, "big")
    if compact(tier, index) != encoded:
        raise Rejected(Failure.REPLAY)
    return index


@dataclass(frozen=True)
class Catalog:
    tier: int
    hashes: tuple[str, ...]
    source: str

    @classmethod
    def generate(cls, tier: int) -> "Catalog":
        if tier not in TIERS:
            raise Rejected(Failure.CONFIG)
        return cls(
            tier,
            tuple(digest(generator.entry(i)) for i in range(1 << tier)),
            digest(Path(generator.__file__).read_bytes()),
        )

    def manifest(self) -> bytes:
        return (
            canonical(
                {
                    "tier": self.tier,
                    "grammar": generator.VERSION,
                    "source": self.source,
                    "sha256": self.hashes,
                }
            )
            + b"\n"
        )

    @property
    def id(self) -> str:
        return f"t{self.tier}-" + digest(self.manifest())

    def regenerate(self, index: int) -> bytes:
        compact(self.tier, index)
        content = generator.entry(index)
        if digest(content) != self.hashes[index]:
            raise Rejected(Failure.REPLAY)
        return content

    def replay_id(self, binding: str, index: int) -> str:
        if not re.fullmatch("[0-9a-f]{64}", binding):
            raise Rejected(Failure.REPLAY)
        return f"db1.{self.id}.{binding}.{compact(self.tier, index).hex()}"


def catalog(tier: int, *, build: bool = False) -> Catalog:
    expected = Catalog.generate(tier)
    path = STATE / "catalog" / f"tier-{tier}.json"
    if build:
        path.parent.mkdir(exist_ok=True, parents=True)
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as output:
            output.write(expected.manifest())
        Path(output.name).replace(path)
    if not path.is_file() or path.read_bytes() != expected.manifest():
        raise Rejected(Failure.REPLAY)
    return expected


def parse_id(identifier: str) -> tuple[Catalog, str, int]:
    match = re.fullmatch(
        r"db1\.t(8|12|16)-[0-9a-f]{64}\.([0-9a-f]{64})\.([0-9a-f]{2,4})", identifier
    )
    if not match:
        raise Rejected(Failure.REPLAY)
    tier, binding, code = match.groups()
    index = int(code, 16)
    manifest = catalog(int(tier))
    if manifest.replay_id(binding, index) != identifier:
        raise Rejected(Failure.REPLAY)
    return manifest, binding, index
