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

## Catalog format

Grammar 1 uses the first eight bytes of SHA-256 as an unsigned big-endian
word. The input concatenates version, index and independent stream number
as unsigned big-endian integers of four, eight and four bytes.
[Tests](../tests/test_catalog.py) pin stream vectors. The low five index
bits select a feature. Higher bits vary context and parameters. Tiers
are nested prefixes. No legacy entries or defect records are imported.

Build the public manifests offline from the repository root.

```sh
uv run --offline --no-sync doppelbug catalog build --tier 8
uv run --offline --no-sync doppelbug catalog build --tier 12
uv run --offline --no-sync doppelbug catalog build --tier 16
uv run --offline --no-sync doppelbug catalog verify
```

The manifest array position is the zero-based index. Its digest binds
the grammar source, tier and every entry digest. Verification regenerates
the entire array. These files describe bytes only. They contain no parser
measurements. Modern text IDs encode the binary index as lowercase hex.
Tier 8 requires one byte. Tiers 12 and 16 require two bytes, big-endian.
A binary index alone requires prior agreement on catalog and operation
profile and cannot convey a complete report.

## Localization

After symptom confirmation, bisect complete logical CSV records, preserve
the header and probe each proposed reduction. Latin-1 is used only to map
bytes to stream positions while locating record boundaries. Check the
reduced trigger with neutral padding at its original row before projecting
columns. If the padding changes the symptom, retain the full source.
Invalid or ragged records have no comparable structured validation panel.
The embedding may lose context even if a symptom survives. Use the separate
scoring predicate to check the submitted example.

## Selection and reporting

[Thresholds](../src/doppelbug/thresholds.toml) bound each phase. Rank
unobserved discovery probes by entropy of their predicted outcomes under
equal weight per distinct surviving class divided by fixed cost.
Use natural logarithms, Decimal precision 28 and lower probe index on ties.
The shared cost comes from [development medians](dev_results.md).
A new observation outside the predicted set ends adaptive search.
One remaining class still requires every coordinate. Use
`--exhaustive` for fixed ordering. No learned component is used.

A case selects an installed profile, engine, operation, failure and local
input relative to the case file. Use the [grouping specification](../examples/demo/grouping.toml)
for a C versus Python difference. See [the allowlist](../src/doppelbug/case.py)
for exact presets. For a parser exception, omit the reference and set
`failure = "parser"`. The target outcome alone supplies each coordinate.
The [adapter](../src/doppelbug/targets/parser.py) classifies exceptions
only from approved reads. DuckDB opens the validated numeric scratch
handle directly. The standalone script embeds the same adapter and
uses a fresh scratch directory. Unsupported settings fail before the
input is opened.

Compare the four invariance probes and five reserved observations only
after exact retrieval. Require at least three applicable invariance
checks, both persistence and disappearance, and all five reserved probes.
An unavailable required comparison prevents support. Prefer shorter
equivalent public examples, then the lower index. Minimize only that
example. Recheck the discovery vector and full panel, replay the original
ID and run the standalone script in a clean directory before publishing.

Report directories must be new. Each contains REPORT.md and evidence.json.
Accepted reports include repro.py. Measurements and case details stay
outside these files. Replay binds the local environment and source revision.
A changed implementation can invalidate an ID. Cache checksums detect
accidental corruption. They do not authenticate a malicious local writer.
