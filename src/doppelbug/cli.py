import argparse
import subprocess
import sys
from collections.abc import Sequence
from dataclasses import asdict
from pathlib import Path
from typing import Never

from doppelbug import legacy
from doppelbug.case import local_file
from doppelbug.catalog import TIERS, catalog
from doppelbug.disclosure import sizes
from doppelbug.envs import ROOT, SPECS, profile, sync
from doppelbug.export import Failure, Rejected, Symbol, canonical
from doppelbug.fingerprint import replay
from doppelbug.pipeline import reproduce
from doppelbug.worker import SANDBOX, run
from doppelbug.worker.protocol import READERS


class Parser(argparse.ArgumentParser):
    def error(self, message: str) -> Never:
        raise Rejected(Failure.CONFIG)


def parser() -> Parser:
    root = Parser(prog="doppelbug", allow_abbrev=False)
    actions = root.add_subparsers(dest="action", required=True)
    env = actions.add_parser("env", help="Provision or inspect isolated readers")
    env.add_argument("command", choices=("sync", "list"))
    original = actions.add_parser(
        "legacy", help="Run the original synthetic experiment"
    ).add_subparsers(dest="command", required=True)
    original.add_parser("demo")
    original.add_parser("replay").add_argument("hex_id")
    original.add_parser("sample").add_argument("--file", type=Path, required=True)
    catalogs = actions.add_parser("catalog").add_subparsers(
        dest="command", required=True
    )
    catalogs.add_parser("build").add_argument(
        "--tier", type=int, choices=TIERS, required=True
    )
    catalogs.add_parser("verify").add_argument("--tier", type=int, choices=TIERS)
    actions.add_parser("replay").add_argument("identifier")
    repro = actions.add_parser("reproduce")
    repro.add_argument("case", type=Path)
    repro.add_argument("--output", type=Path, default=Path("reports/latest"))
    repro.add_argument("--exhaustive", action="store_true")
    actions.add_parser("disclose").add_argument("directory", type=Path)
    bench = actions.add_parser(
        "bench", help="Development runs and read-only pilot status"
    ).add_subparsers(dest="command", required=True)
    bench.add_parser("report")
    evaluation = bench.add_parser("run")
    evaluation.add_argument("--split", choices=("dev", "heldout"), required=True)
    evaluation.add_argument("--unseal", action="store_true")
    return root


def dispatch(args: argparse.Namespace) -> None:
    if args.action == "bench":
        mode = "report" if args.command == "report" else args.split
        if mode == "heldout":
            if not args.unseal:
                raise Rejected(Failure.CONFIG)
            raise Rejected(Failure.SEALED)
        if mode == "dev" and args.unseal:
            raise Rejected(Failure.CONFIG)
        process = subprocess.run(
            [*SANDBOX, sys.executable, "-I", str(ROOT / "bench/command.py"), mode],
            capture_output=True,
            check=True,
        )
        sys.stdout.buffer.write(process.stdout)
    elif args.action == "reproduce":
        print(
            canonical(
                asdict(reproduce(args.case, args.output, adaptive=not args.exhaustive))
            ).decode()
        )
    elif args.action == "disclose":
        print(
            canonical(
                {
                    "serialized_bytes": sizes(args.directory),
                    "joint_leakage": "unmeasured",
                }
            ).decode()
        )
    elif args.action == "replay":
        print(canonical(asdict(replay(args.identifier))).decode())
    elif args.action == "catalog":
        for tier in (args.tier,) if args.tier else TIERS:
            print(catalog(tier, build=args.command == "build").id)
    elif args.action == "legacy":
        if args.command == "demo":
            print(legacy.demo())
        elif args.command == "replay":
            print(legacy.replay(args.hex_id))
        else:
            print(legacy.sample(local_file(args.file, 400).decode()))
    elif args.action == "env":
        for name, spec in SPECS.items():
            if args.command == "sync":
                sync(name)
            descriptor = profile(name)
            for engine in READERS[spec["library"]]:
                if (
                    run(name, engine, {}, [b"a,b\n1,2\n"], smoke=True)
                    .observations[0]
                    .outcome
                    != Symbol.OK
                ):
                    raise Rejected(Failure.ENV)
            print(descriptor.id, descriptor.descriptor.decode())


def main(argv: Sequence[str] | None = None) -> int:
    try:
        dispatch(parser().parse_args(argv))
    except Rejected as error:
        print(error.reason.value, file=sys.stderr)
        return 2
    except (OSError, subprocess.SubprocessError, ValueError):
        print(Failure.WORKER.value, file=sys.stderr)
        return 2
    return 0
