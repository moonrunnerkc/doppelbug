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

## Study 2 development comparison

Read the [protocol](../docs/same-symptom-protocol.md),
[exclusion register](study2/collection.md), [eligibility evidence](study2/qualification.json)
and [results](../docs/same-symptom-results.md). This run uses the prior
pandas pair only. It does not consume a pilot slot.

From the repository root after `uv sync --locked`, rebuild the tables
from the [manifest](study2/manifest.json) and [saved observations](study2/evidence.json).
No worker environments, source files from users or local run directory
are needed. The command checks the canonical evidence digest, manifest
binding, member assignments and ordered method counts. It prints JSON
and never invokes a parser.

```sh
uv run --offline --no-sync python -m bench.study2.report
shasum -a 256 bench/study2/{manifest,evidence}.json
```

For a new independent local replication use a fresh checkout at the
[development lock](https://github.com/moonrunnerkc/doppelbug/commit/a35352b9dd957f94350702b2bc1a89b5d5bcc422).
Use the same Apple Silicon system, Python build and dependency locks
listed in the manifest. Set up online from the root.

```sh
uv sync --locked
uv run doppelbug env sync
```

Then run offline. The first two commands verify the catalog and source
eligibility. Compare the second output to qualification.json. The last
command executes the locked comparison once. The runner also places its
child process tree in the macOS network sandbox.

```sh
sandbox-exec -p '(version 1)(allow default)(deny network*)' uv run --offline --no-sync doppelbug catalog build --tier 8
sandbox-exec -p '(version 1)(allow default)(deny network*)' uv run --offline --no-sync python -m bench.study2.qualify
sandbox-exec -p '(version 1)(allow default)(deny network*)' uv run --offline --no-sync python -m bench.study2.run
```

The runner accepts no case, path or split. Its fixed ignored directory
is separate from pilot storage. An exclusive start prevents duplicate
runs. Before scoring begins, `--resume` checks the existing plan, keeps
finished decisions, marks started but unfinished attempts interrupted
and runs only unstarted methods. A broken preparation or interrupted
scoring requires investigation. Do not remove the claim to start over.
Masked files are removed after successful scoring. Secure the local
directory if interrupted. Never publish the directory.

To analyze your replication locally after completion, use the same
reader with its local evidence argument in Python.

```sh
uv run --offline --no-sync python - <<'PY'
import json
from bench.study2.records import LOCK, RUN, read_checked
from bench.study2.report import tables
print(json.dumps(tables(json.loads(LOCK.read_bytes()), read_checked(RUN / "evidence")), indent=2))
PY
```

The [lock builder](study2/lock.py) bound the tested parent revision
before the manifest commit. Do not regenerate the lock for replication.
The [runner](study2/run.py) measures each source separately. Production
uses the CLI, including final script generation. The [baseline process](study2/retrieve.py)
gets only the current case, method and public probe choice. It never
imports the scoring predicates. The [scorer](study2/score.py) first
checks the closed cohort and exact payload digests, then calls the
existing endpoint worker on each submission and both predicates.
Original product IDs get a separate check. All submitted payloads
remain fixed throughout scoring. The development harness assumes a
trusted local evaluator. File checksums detect accidental changes.

## Study 3 catalog withdrawals

Read the [protocol](../docs/absent-catalog-protocol.md) and
[results](../docs/absent-catalog-results.md). To check the public record,
use the checkout root with the core environment from `uv sync --locked`.
These commands need no reader environments or local run state.

```sh
uv run --offline --no-sync python -m bench.study3.report
uv run --offline --no-sync python -m bench.study3.tally
shasum -a 256 bench/study3/{audit,manifest,evidence}.json
```

The [audit](study3/audit.json) records field verdicts in affected, corrected
order for each relation. The [plan checker](study3/plan.py) regenerates
all original bytes, verifies the partition, hashes and witnesses and
reconstructs the exact [schedule](study3/manifest.json). The
[reader](study3/report.py) checks the closure, public gains, candidate
sets, submitted digests and outcomes in [evidence](study3/evidence.json).
Gates report counts of all surviving entries and confirmed rivals, in that
order. The reserved field counts matches on the entire validation panel.
A null count means no observed comparison. The
[second tally](study3/tally.py) works from endpoint arrays and recorded
disagreements. Paired rows follow grouping then NUL, columns full then
selected. SHA-256 checks assume a trusted local evaluator.

For an independent replication only, use a fresh clone at the
[lock revision](https://github.com/moonrunnerkc/doppelbug/commit/b4c7ea3144556de8b2aead29869aac8e3179f07f)
on the same Mac profile. From the root prepare the core and worker
environments online as in [setup](../README.md#try-it-on-apple-silicon).
Then run offline.

```sh
sandbox-exec -p '(version 1)(allow default)(deny network*)' uv run --offline --no-sync doppelbug catalog build --tier 8
sandbox-exec -p '(version 1)(allow default)(deny network*)' uv run --offline --no-sync python -m bench.study3.lock
sandbox-exec -p '(version 1)(allow default)(deny network*)' uv run --offline --no-sync python -m bench.study3.run
uv run --offline --no-sync python -m bench.study3.report --local
```

The lock check is read-only. The run accepts no source, split or view.
Its private directory is `.doppelbug/study3/`. Keep the whole directory
local. Use `--resume` only before scoring and with an intact preparation.
It preserves finished decisions, counts uncertain starts as interrupted
and launches only unstarted rows. A damaged preparation or interrupted
scoring needs investigation. Never delete a claim to retry a result.

The [matcher process](study3/matcher.py) installs an active index and
original ID mapping for a single call to production reproduction.
Only public vectors for the current view are staged. The evaluator retains
the source assignments. The [scorer](study3/score.py) first verifies
closure and every submission. It batches both endpoint checks on each
delivered example and each original product entry. The [endpoint worker](study3/endpoint.py)
uses the existing field predicate with separate outcomes for mixed and
unreadable records. The [qualification command](study3/audit.py) and
lock creation are for the original registration only. Neither is
required to read or replicate the locked experiment.
