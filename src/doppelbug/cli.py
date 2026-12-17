import argparse
import subprocess
import sys
from collections.abc import Sequence
from typing import Never

from doppelbug.envs import SPECS, profile, sync
from doppelbug.export import Failure, Rejected, Symbol
from doppelbug.worker import run
from doppelbug.worker.protocol import READERS


class Parser(argparse.ArgumentParser):
    def error(self, message: str) -> Never:
        raise Rejected(Failure.CONFIG)


def parser() -> Parser:
    root = Parser(prog="doppelbug", allow_abbrev=False)
    actions = root.add_subparsers(dest="action", required=True)
    env = actions.add_parser("env", help="Provision or inspect isolated readers")
    env.add_argument("command", choices=("sync", "list"))
    return root


def dispatch(args: argparse.Namespace) -> None:
    if args.action == "env":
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
