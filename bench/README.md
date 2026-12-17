# Development benchmark

Follow the [setup instructions](../README.md). From the checkout root
on macOS run the independent eligibility harness offline.

```sh
sandbox-exec -p '(version 1)(allow default)(deny network*)' uv run --offline --no-sync python -m bench.verify
```

Compare stdout with [verification.json](verification.json). The harness
uses the supervisor and adapters without importing the matcher. Each
[reviewed predicate](predicates/check.py) compares a field with the
corresponding parsed value. For prefix truncation it checks whether the
suffix disappears on the affected release and the field is preserved
on the fixed release. Ordinary and unrelated control files must fall
outside the trigger class. Each eligible defect also needs a transition
on a fresh trigger and a seeded [embedding](privateworld/__init__.py).

To score another method locally, call `bench.verify.record(name)` for
a reviewed development name. After fixing the submission, pass the
returned specification and a list of candidate byte strings to
`bench.verify.score`. Count only `TRANSITION` pairs for verified cases.
An unavailable reader or unresolved result cannot count as success.
Keep the oracle separate from generation and selection.

See [collection](COLLECTION.md) and [enrollment rules](../docs/pilot.md).
There is no frozen cohort or permission to substitute the development
denominator for the required unseen cohort.

[Comparators](baselines/__init__.py) replace values by broad type, replace
ASCII letters and digits while retaining byte layout, or choose the first
matching symptom. The two masking functions are local transformations of
a synthetic stand-in and their return values must stay private.

## Running the development comparison

After building tier 8 use the following commands from the checkout root.

```sh
uv run --offline --no-sync doppelbug bench run --split dev
uv run --offline --no-sync doppelbug bench report
```

The first command runs only records marked verified in the development
evidence. It prepares the public index, runs adaptive reproduction twice
and exhaustive reproduction once, then scores the exact submissions on
both releases. The masks and the first-symptom example use the same
predicate. The masks are destroyed with the scratch directory. Report
equality covers the hashes of every file, including the script.
Elapsed milliseconds include process startup. Peak bytes come from Darwin wait4 on the
individual core process and may include parser descendants.

For the [recorded worker revision](../docs/results.md#replay-after-the-reader-changes),
the grouping and NUL entries in [reader-dev.json](reader-dev.json)
each include a full adaptive replay ID. After setup and tier 8 generation
run these commands from the checkout root to check the original catalog
bytes. Both should return `ok` with difference mask 20.

```sh
for family in grouping nul
do
    REPLAY_ID=$(uv run --offline --no-sync python -c '
import json, sys
print(json.load(sys.stdin)[sys.argv[1]]["adaptive"]["id"])
' "$family" < bench/reader-dev.json)
    uv run --offline --no-sync doppelbug replay "$REPLAY_ID"
done
```

The `bench report` command reads saved evidence only. A missing cohort gives
INCONCLUSIVE with the planned denominator of 30. The current checkout
rejects held-out execution. There is no verified inventory, freeze tag
or runnable sealed evaluator. No development case may fill a missing
held-out slot.

For additional public diagnostics run these offline after building all
three manifests. The first command launches eight batches at a time and
can take several minutes. It counts only complete applicable invariance
vectors. The second uses only known synthetic samples.

```sh
sandbox-exec -p '(version 1)(allow default)(deny network*)' uv run --offline --no-sync python -m bench.diversity
sandbox-exec -p '(version 1)(allow default)(deny network*)' uv run --offline --no-sync python -m bench.legacy_modern
```

## Isolation and disclosure diagnostics

The [inventory and run claim](integrity.py) are exercised only by
[disposable tests](../tests/test_integrity.py). The tests cover changed
files, duplicate and simultaneous claims, changed submission bytes and
interruption during scoring. They do not qualify a real cohort or
constitute an end-to-end sealed evaluator.

The [disclosure diagnostic](disclosure.py) follows the
[separate sample design](../docs/pilot.md#exploratory-disclosure-sample).
It aggregates synthetic source attributes locally and never needs
held-out files.

```sh
sandbox-exec -p '(version 1)(allow default)(deny network*)' uv run --offline --no-sync python -m bench.disclosure
```

## Reading saved decisions

The [read-only report](report.py) rejects loose result arrays. It checks
the public method inventory against the checkout and the recorded method
digest. The inventory covers the parser and matcher, benchmark code,
protocol, tests, dependency locks and three generated catalog manifests.
It excludes the inventory itself, the freeze record and private files.

The two freeze fields `method_sha256` and `inventory_sha256` select
one local run. The reader verifies its claim, case count and completed
submission and verdict digests. It counts interrupted cases separately
and never starts or resumes work. A partial run retains the full frozen
denominator. Only timings marked as collected on the designated Mac can
support the performance criterion.

[Disposable scoring tests](../tests/test_scoring.py) exercise this format.
The reader trusts the local evaluator to qualify cases and attest the
host and independent verdicts. Digests detect changed files under that
assumption. They cannot authenticate a fabricated study. No real method
lock or cohort exists in this checkout.
