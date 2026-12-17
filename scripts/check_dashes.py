"""Audit tracked authored text and local Markdown links without network access."""

import re
import subprocess
from pathlib import Path

from doppelbug.cli import parser


def check() -> None:
    paths = {
        Path(name)
        for name in subprocess.check_output(["git", "ls-files", "-z"])
        .decode()
        .split("\0")
        if name
    }
    for path in sorted(paths):
        if path.parts[0] == "legacy" or path.suffix in {".lock", ".bin", ".csv"}:
            continue
        content = path.read_text()
        if re.search(r"[\u2013\u2014]", content):
            raise SystemExit(f"forbidden punctuation in {path}")
        if path.suffix != ".md":
            continue
        if content.count("```") % 2:
            raise SystemExit(f"unclosed fence in {path}")
        for link in re.findall(r"\]\(([^)]+)\)", content):
            if link.startswith("https://"):
                continue
            file, _, anchor = link.partition("#")
            target = (
                (path.parent / file).resolve().relative_to(Path.cwd()) if file else path
            )
            if target not in paths:
                raise SystemExit(f"missing link in {path}")
            if anchor:
                headings = re.findall(r"^#+ (.*)$", target.read_text(), re.MULTILINE)
                if anchor not in {
                    re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-")
                    for h in headings
                }:
                    raise SystemExit(f"missing anchor in {path}")
        for line in content.splitlines():
            if line.startswith("uv run "):
                words = line.split()
                if "doppelbug" in words:
                    parser().parse_args(words[words.index("doppelbug") + 1 :])
                for word in words:
                    if word.endswith((".py", ".toml")) and Path(word) not in paths:
                        raise SystemExit(f"missing example in {path}")


if __name__ == "__main__":
    check()
