"""Render exclusively from public operation descriptors and checked synthetic bytes."""

import base64
import json
import tempfile
from dataclasses import asdict
from pathlib import Path

from doppelbug.case import operations
from doppelbug.disclosure import scan
from doppelbug.envs import SETTINGS, SPECS, interpreter, profile
from doppelbug.export import (
    Failure,
    Operation,
    Reason,
    Rejected,
    Summary,
    Synthetic,
    canonical,
)
from doppelbug.worker import supervise


def expected_output(op: Operation) -> str:
    return str(op.symptom.differences) if op.reference else op.symptom.outcome.value


def standalone(op: Operation, synthetic: Synthetic) -> bytes:
    if op not in operations(op.profile):
        raise Rejected(Failure.EXPORT)
    payload = base64.b64encode(synthetic.content).decode()
    settings = dict(op.settings)
    if not op.reference:
        library = SPECS[op.profile]["library"]
        adapter = Path(__file__).parent / "targets/parser.py"
        return (
            adapter.read_text()
            + f'''
import base64
import os
import tempfile
import time
from contextlib import chdir
from pathlib import Path

os.environ.update({SETTINGS!r})
time.tzset()
os.umask(0o077)
configure({library!r}, {op.engine!r})
csv_bytes = base64.b64decode("{payload}")
with tempfile.TemporaryDirectory() as scratch, chdir(scratch):
    if {library!r} == "duckdb":
        Path("0").write_bytes(csv_bytes)
    observed, _ = parse({library!r}, {op.engine!r}, {settings!r}, csv_bytes, 0)
print(observed)
if observed != {expected_output(op)!r}:
    raise SystemExit(1)
'''
        ).encode()
    code = Path(__file__).with_name("observe.py").read_text()
    return (
        code
        + f'''
import base64
import io
import pandas as pd

csv_bytes = base64.b64decode("{payload}")
options = {settings!r}
target = pd.read_csv(io.BytesIO(csv_bytes), engine={op.engine!r}, **options)
reference = pd.read_csv(io.BytesIO(csv_bytes), engine={op.reference!r}, **options)
difference = compare(target, reference)
print(difference)
if difference != {op.symptom.differences}:
    raise SystemExit(1)
'''
    ).encode()


def independent(op: Operation, synthetic: Synthetic) -> bool:
    script = standalone(op, synthetic)
    with tempfile.TemporaryDirectory() as scratch:
        directory = Path(scratch)
        (directory / "repro.py").write_bytes(script)
        status, _, output = supervise(
            [str(interpreter(op.profile)), "-I", "repro.py"], directory, b"", 60
        )
        return status == 0 and output == f"{expected_output(op)}\n".encode()


def publish(
    destination: Path, op: Operation, summary: Summary, synthetic: Synthetic | None
) -> None:
    if (
        destination.exists()
        or destination.is_symlink()
        or op not in operations(op.profile)
    ):
        raise Rejected(Failure.EXPORT)
    decision = summary.decision
    accepted = decision.reason == Reason.ACCEPT
    if accepted != (synthetic is not None) or accepted != (
        summary.identifier is not None
    ):
        raise Rejected(Failure.EXPORT)
    level = f"L{decision.level}" if decision.level is not None else "none"
    evidence = asdict(summary)
    files = {}
    report = [
        "# CSV reproduction",
        "",
        f"Decision **{decision.reason.value}**. Evidence level **{level}**.",
        "",
    ]
    if accepted and synthetic is not None:
        descriptor = json.loads(profile(op.profile).descriptor)
        evidence.update(environment=descriptor, operation=asdict(op))
        files["repro.py"] = standalone(op, synthetic)
        packages = " ".join(descriptor["packages"])
        call = (
            f"pandas.read_csv with {op.engine} versus {op.reference}"
            if op.reference
            else f"{SPECS[op.profile]['library']} CSV reader ({op.engine})"
        )
        report.extend(
            [
                f"Public replay ID `{summary.identifier}` selects the original catalog file.",
                f"{decision.count} candidate(s) share the supported evidence.",
                "The complete discovery vector, applicable invariants and five reserved probes matched.",
                "Fresh replay and standalone execution passed. No independent cause or fixed release is established.",
                "",
                "## Reproduce",
                "",
                f"On macOS {descriptor['os']} {descriptor['machine']}, prepare the environment online. Run the last command offline.",
                "",
                "```sh",
                f"uv venv --python {descriptor['python'].split()[0]} .venv",
                f"uv pip install --python .venv/bin/python --only-binary :all: {packages}",
                ".venv/bin/python -I repro.py",
                "```",
                "",
                f"{call} and settings `{canonical(dict(op.settings)).decode()}` printed {expected_output(op)}.",
                "The difference bits are 1 shape, 2 header, 4 dtype, 8 null and 16 value."
                if op.reference
                else "The parser exception family identifies the symptom only.",
                "The standalone bytes below were reduced after selection. Replay always regenerates the original entry.",
                "",
                f"Escaped bytes `{synthetic.content!r}`",
                "",
                f"Base64 `{base64.b64encode(synthetic.content).decode()}`",
                "",
                "The agreed tier 8 index can select among 256 files (8 bits). Catalog, environment, evidence, trace and reduced bytes can convey additional information.",
            ]
        )
    else:
        report.append(
            "No supported reproduction is available. No candidate bytes are included."
        )
    report.extend(
        [
            "",
            "Serialized sizes can be measured separately. Joint leakage is unknown. No differential privacy guarantee.",
            "",
        ]
    )
    files["REPORT.md"] = "\n".join(report).encode()
    files["evidence.json"] = canonical(evidence) + b"\n"
    destination.parent.mkdir(exist_ok=True, parents=True)
    with tempfile.TemporaryDirectory(dir=destination.parent) as staging:
        for name, content in files.items():
            scan(content)
            (Path(staging) / name).write_bytes(content)
        Path(staging).rename(destination)
