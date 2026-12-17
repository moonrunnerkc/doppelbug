# Reader isolation

From a source checkout use `uv sync --locked` and `uv run doppelbug env sync`
during online setup. [Profiles](../envs/profiles.toml) name exact releases.
[The wheel audit](../scripts/wheel_matrix.py) checked PyPI release JSON on
2026-12-16 for the active interpreter, ABI and platform, including transitive
dependencies. Run `uv run python scripts/wheel_matrix.py` to repeat online.
Use its `--compile` option only when deliberately regenerating locks.
An absent wheel or failed smoke read blocks that profile.

The offline supervisor uses the absolute worker script with the locked
interpreter and -I. Only the trusted source directory is added to its
module search path. No user code or import paths come from a case.
Isolated Python ignores PYTHONHASHSEED. Workers use ordered handles,
C locale, UTC and one thread for configured native pools. The environment
listing checks installed distributions and reads a two-column fixture
through every engine. Profile hashes bind the Python build, platform,
settings, lock and worker source.

Protocol 1 accepts one JSON line of at most 16384 bytes, an array of version,
mode, library, engine, options and integer handles. At most 256 staged files
share a 512 MiB input limit. Each reply pairs the version with an outcome
and a difference mask. Only recognized replies cross into core.
The supervisor discards native stderr and bounds stdout. Signals and
timeouts are unavailable evidence. The watchdog samples Darwin resident
bytes every 10 ms with a 4 GiB limit. Brief spikes can escape sampling.
Reported peaks use the individual child's wait4 ru_maxrss in bytes.

macOS sandbox-exec denies network operations throughout the worker tree.
The test task applies the same sandbox to pytest and uses pytest-socket.
[Integration checks](../tests/test_workers.py) verify denied connections
in both generations. This is a platform-specific control. The sandbox
does not prevent arbitrary local reads by malicious native libraries.
Only use synthetic fixtures during development. Mode 0700 scratch and
0600 inputs are removed on normal return, exceptions and watchdog abort.
A hard supervisor kill can leave files behind. Never reuse a stale directory.
