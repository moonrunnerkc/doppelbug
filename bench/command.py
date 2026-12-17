"""Trusted entry point for the offline development benchmark and read-only report."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from doppelbug.disclosure import scan
from doppelbug.export import canonical

if __name__ == "__main__":
    if sys.argv[1:] == ["report"]:
        from bench.report import report

        payload = canonical(report())
    elif sys.argv[1:] == ["dev"]:
        from bench.development import development

        payload = canonical(development())
    else:
        raise SystemExit(2)
    scan(payload)
    sys.stdout.buffer.write(payload + b"\n")
