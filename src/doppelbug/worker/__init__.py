"""macOS supervisor. No target modules are imported in this process."""

from __future__ import annotations

import ctypes
import json
import os
import signal
import subprocess
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

from doppelbug.envs import SETTINGS, SPECS, interpreter
from doppelbug.export import Failure, Observation, Rejected, Symbol, canonical
from doppelbug.worker.protocol import MAX_BATCH, MAX_INPUT, VERSION, validate

SANDBOX = ["/usr/bin/sandbox-exec", "-p", "(version 1)(allow default)(deny network*)"]
SCRIPT = Path(__file__).with_name("main.py")
RSS_LIMIT = 4 << 30


@dataclass(frozen=True)
class Run:
    observations: tuple[Observation, ...]
    peak_bytes: int


def supervise(
    command: list[str],
    directory: Path,
    request: bytes,
    timeout: float,
    memory: int = RSS_LIMIT,
) -> tuple[int, int, bytes]:
    deadline = time.monotonic() + timeout
    task_info = ctypes.CDLL("/usr/lib/libproc.dylib").proc_pidinfo
    buffer = (ctypes.c_uint64 * 128)()
    with (
        tempfile.TemporaryFile(dir=directory) as output,
        tempfile.TemporaryFile(dir=directory) as source,
    ):
        source.write(request)
        source.seek(0)
        child = subprocess.Popen(
            [*SANDBOX, *command],
            cwd=directory,
            env={**SETTINGS, "TMPDIR": str(directory), "HOME": str(directory)},
            stdin=source,
            stdout=output,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        try:
            while True:
                pid, status, usage = os.wait4(child.pid, os.WNOHANG)
                if pid:
                    child.returncode = os.waitstatus_to_exitcode(status)
                    output.seek(0)
                    return child.returncode, usage.ru_maxrss, output.read(65537)
                # Darwin PROC_PIDTASKINFO starts with virtual and resident bytes.
                size = task_info(child.pid, 4, 0, buffer, ctypes.sizeof(buffer))
                if size >= 16 and buffer[1] > memory:
                    raise Rejected(Failure.WORKER)
                if time.monotonic() >= deadline:
                    raise TimeoutError
                time.sleep(0.01)
        finally:
            if child.returncode is None:
                try:
                    os.killpg(child.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                child.wait()


def run(
    name: str,
    engine: str,
    options: dict[str, object],
    inputs: list[bytes],
    *,
    smoke: bool = False,
    compare: bool = False,
    timeout: float = 60,
) -> Run:
    python = interpreter(name)
    if not python.is_file():
        raise Rejected(Failure.ENV)
    library = SPECS[name]["library"]
    try:
        validate(library, engine, options)
    except (ValueError, TypeError):
        raise Rejected(Failure.CONFIG) from None
    if not 1 <= len(inputs) <= MAX_BATCH or sum(map(len, inputs)) > MAX_INPUT:
        raise Rejected(Failure.CONFIG)
    request = (
        canonical(
            [
                VERSION,
                "smoke" if smoke else "compare" if compare else "read",
                library,
                engine,
                options,
                list(range(len(inputs))),
            ]
        )
        + b"\n"
    )
    with tempfile.TemporaryDirectory(prefix="doppelbug-") as scratch:
        directory = Path(scratch)
        for index, content in enumerate(inputs):
            with os.fdopen(
                os.open(
                    directory / str(index), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600
                ),
                "wb",
            ) as stream:
                stream.write(content)
        try:
            status, peak, lines = supervise(
                [str(python), "-I", str(SCRIPT)], directory, request, timeout
            )
        except TimeoutError:
            return Run((Observation(Symbol.TIMEOUT),) * len(inputs), 0)
    if status < 0 and len(inputs) == 1:
        return Run((Observation(Symbol.CRASH, signal=-status),), peak)
    if status or len(lines) > 65536 or len(lines.splitlines()) != len(inputs):
        raise Rejected(Failure.WORKER)
    try:
        observations = []
        for line in lines.splitlines():
            response = json.loads(line)
            if (
                not isinstance(response, list)
                or len(response) != 2
                or type(response[0]) is not int
                or response[0] != VERSION
            ):
                raise ValueError
            observations.append(Observation.decode(response[1]))
        return Run(tuple(observations), peak)
    except (ValueError, RecursionError):
        raise Rejected(Failure.WORKER) from None
