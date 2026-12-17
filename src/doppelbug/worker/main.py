from __future__ import annotations

import json
import locale
import os
import resource
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from doppelbug.targets.readers import observe
from doppelbug.worker.protocol import MAX_BATCH, MODES, VERSION, read_handle, validate


def serve() -> None:
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_FSIZE, (1048576, 1048576))
    locale.setlocale(locale.LC_ALL, "C")
    time.tzset()
    os.umask(0o077)
    if time.timezone or os.stat(".").st_mode & 0o077 or not sys.flags.isolated:
        raise RuntimeError
    line = sys.stdin.buffer.readline(16385)
    if len(line) > 16384 or not line.endswith(b"\n") or sys.stdin.buffer.read(1):
        raise ValueError
    version, mode, library, engine, options, handles = json.loads(line)
    if (
        type(version) is not int
        or version != VERSION
        or mode not in MODES
        or not isinstance(handles, list)
        or not 1 <= len(handles) <= MAX_BATCH
        or not isinstance(options, dict)
    ):
        raise ValueError
    validate(library, engine, options)
    if library == "pyarrow" or engine == "pyarrow":
        import pyarrow as pa

        pa.set_cpu_count(1)
        pa.set_io_thread_count(1)
        if (pa.cpu_count(), pa.io_thread_count()) != (1, 1):
            raise RuntimeError
    for handle in handles:
        observation = observe(
            library, engine, options, read_handle(handle), mode == "smoke"
        )
        print(json.dumps([VERSION, observation]))


if __name__ == "__main__":
    serve()
