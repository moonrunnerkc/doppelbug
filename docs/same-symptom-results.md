# Study 2 results

**Inconclusive, 2026-12-17.** The full procedure earned no additional
correct reproductions on the only eligible pair. A single experiment
selected by the public catalog solved both members, as did layout masking.
The full procedure also validated, reduced and replayed its examples.
We cannot estimate the value of those checks on new families.

## What qualified

The [prospective protocol](same-symptom-protocol.md) targeted 8 to 12
families and 4 to 6 disjoint pairs. After the earlier 40 reports,
[120 additional views](../bench/study2/collection.md) exhausted the cap.
These were 66 issue hits and 54 linked PR views, including repeats.
There were 33 collection requests. Host elapsed time through qualification
was at most 5,553 seconds including idle time, below 12 hours.

Two prior pandas families qualified, with no verified singletons, new
families or eligible families from Polars, DuckDB or Arrow. The graph
had one edge. The selected pair is prior, with zero mixed or entirely
new pairs. The [previous runs](results.md) add no families. Eligibility
depends on a supported symptom, a linked released correction and a
specific testable relation that survives embedding. For example, Arrow
49003 describes a silent type change outside the available Arrow symptom
vocabulary. DuckDB 18527 depends on an external attachment and Polars
25908 on a one-byte input. These exclusions limit the comparison.

[Qualification](../bench/study2/qualification.json) used the same pandas
3.0.2 C reader versus Python, semicolon delimiter, comma grouping and
otherwise default options on both 200,000-row stand-ins. Each contained
one fresh trigger with the same surrounding layout and seeded position.
Both whole files produced 20 (4 dtype plus 16 value) before localization.

- For [grouping](../bench/defects/grouping.toml), the C reader dropped a
  space and trailing grouping mark after digits. The field survived on 3.0.3.
- For [NUL](../bench/defects/nul.toml), the C reader retained only the
  numeric prefix before an embedded zero byte. The field survived on 3.1.2.

The public, fresh and embedded inputs each made the expected transition.
Ordinary and unrelated controls were outside the respective predicates.
Each embedded source excluded its rival at both endpoints. The two
upstream fixes are distinct, but both behaviors involve prefix loss in
the same engine. The endpoints bracket changes without dating the first
corrected release.

## Paired comparison

| Enrolled | Fully scored | Incomplete | Both solved | Adaptive only | Selected probe only | Neither | Advantage |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 1 | 0 | 1 | 0 | 0 | 0 | 0/1 |

The complete-case and all-enrolled counts coincide. No unresolved
outcome can change the observed tie. Removing the one pair leaves zero
pairs and an undefined advantage. There is no empirical between-pair
variation to estimate. A resampled interval on one selected pair would
be misleading. The study misses both the four-pair minimum and the
two-new-pair minimum. The original [30-case pilot](results.md) remains
inconclusive and untouched.

## Method outcomes and cost

The [evidence](../bench/study2/evidence.json) has one row per method and
source, grouping first and NUL second. Every method submitted two examples.
The two wrong columns use all inputs and submissions respectively.
Each row has zero unresolved, refused, unsupported, timed out, interrupted,
infrastructure and submitted-but-unscored cases. Worst-case wrong counts
therefore equal observed counts. All rows have two complete cases.
Warm times are milliseconds per source. Peak is the larger reported
wait4 value in bytes across the two attempts.

| Method | Correct | Miss | Wrong / inputs | Wrong / submissions | Probes each | Grouping ms | NUL ms | Peak bytes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Adaptive | 2 | 0 | 0/2 | 0/2 | 9 | 18436 | 23311 | 210173952 |
| Selected string | 2 | 0 | 0/2 | 0/2 | 2 | 7570 | 7741 | 209960960 |
| Fixed 1 string | 2 | 0 | 0/2 | 0/2 | 2 | 7590 | 7737 | 209928192 |
| Fixed 2 keep_default_na false | 1 | 0 | 1/2 | 1/2 | 2 | 7663 | 7734 | 211533824 |
| Fixed 3 no quoting | 1 | 0 | 1/2 | 1/2 | 2 | 7655 | 7736 | 210010112 |
| Fixed 4 no header | 2 | 0 | 0/2 | 0/2 | 2 | 7744 | 7726 | 213254144 |
| Fixed 5 decimal comma | 1 | 0 | 1/2 | 1/2 | 2 | 7649 | 7760 | 210190336 |
| Fixed 6 U+202F grouping | 2 | 0 | 0/2 | 0/2 | 2 | 7644 | 7750 | 209846272 |
| Fixed 7 U+066B decimal | 1 | 0 | 1/2 | 1/2 | 2 | 7659 | 7793 | 210190336 |
| Fixed 8 low_memory false | 1 | 0 | 1/2 | 1/2 | 2 | 7650 | 7675 | 209944576 |
| Symptom | 1 | 0 | 1/2 | 1/2 | 0 | 965 | 981 | 209960960 |
| Type mask | 0 | 2 | 0/2 | 0/2 | 0 | 282 | 298 | 53362688 |
| Layout mask | 2 | 0 | 0/2 | 0/2 | 0 | 680 | 668 | 327712768 |
| Exhaustive | 2 | 0 | 0/2 | 0/2 | 9 | 18687 | 23655 | 210059264 |
| Discovery only | 2 | 0 | 0/2 | 0/2 | 9 | 9259 | 9340 | 210173952 |

Probes count localized discovery coordinates including the localized
initial setting. They exclude original symptom confirmation, localization
trials, panel checks, reduction and replay. Symptom lookup used the original
read alone. Masks required no parser at submission. Core warm timing covers
process startup and source read through submission or product report.
The product includes validation, minimization, replay and standalone
execution. Neither baseline retrieval nor masking includes those gates.
Darwin wait4 can include descendant peaks. It does not sum the process tree.

Fresh tier 8 generation, discovery and choice took 3,035 ms, excluding
the subsequent warm index cross-check. Warm attempts totaled 245,038 ms.
Separate scoring took 43,003 ms. The local record spans 291.4 seconds,
within six hours. No watchdog fired. The Mac had an Apple M5 Max, 64 GiB,
macOS 27.2.1 arm64, CPython 3.12.13 and uv 0.11.13. See the
[manifest](../bench/study2/manifest.json) for package versions including
NumPy 2.3.5 and PyArrow 19.0.1, lock digests, 4 GiB sampled worker
limit, C locale, UTC and native thread settings. No host substitution.

## Which experiments mattered

Twenty of the 256 catalog entries matched the initial symptom. Before
source discovery the runner counted differing comparable unordered
entry pairs for each extra coordinate. Three settings tied at 64 each.
Matrix order selected strings. The table gives localized mask values.
Zero means agreement. A difference separates the observations but says
nothing by itself about correctness.

| Coordinate | Catalog splits | Grouping | NUL | Separated | Same | Unavailable |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 String | 64 | 0 | 16 | 1 | 0 | 0 |
| 2 Keep default NA off | 0 | 20 | 20 | 0 | 1 | 0 |
| 3 No quoting | 0 | 20 | 20 | 0 | 1 | 0 |
| 4 No header | 64 | 0 | 16 | 1 | 0 | 0 |
| 5 Decimal comma | 0 | 20 | 20 | 0 | 1 | 0 |
| 6 U+202F grouping | 64 | 0 | 20 | 1 | 0 | 0 |
| 7 U+066B decimal | 0 | 20 | 20 | 0 | 1 | 0 |
| 8 Low memory off | 0 | 20 | 20 | 0 | 1 | 0 |

Full discovery produced zero pair collisions. Each fixed reading agreed
with its discovery-only coordinate. The five nonseparating settings and
symptom lookup all returned index 3 for both members. They reproduced
the rival defect on NUL. Both triggers disappeared under type masking.
Layout masking was the fastest successful method but keeps input-derived
structure and stays local. Neither mask is shareable.

The one-probe and all-discovery retrieval rules picked the same entries.
Additional discovery gave no gain. Adaptive and exhaustive agreed on both
acceptances, supported counts (1 and 8), IDs and final bytes. Adaptive
saved zero discovery probes. Both methods passed L2, replayed the
originals and reached development L3 on the delivered bytes. No trigger
was lost in minimization. Baseline successes carry independent transition
evidence only. No L4 measurement was attempted.

## Worked check from saved observations

Run from the root after core setup. This checks the exact public examples
and reads endpoint evidence without rerunning a method. The byte strings
show the full product submissions after minimization. The chosen single
probe used the longer original entries unchanged.

```sh
uv run --offline --no-sync python - <<'PY'
import json
from bench.study2.records import BASE, LOCK, read_checked
from bench.study2.report import tables
from doppelbug.export import digest
from doppelbug.generator import entry

plan = json.loads(LOCK.read_bytes())
saved = read_checked(BASE / "evidence.json")
labels = tables(plan, saved)["outcomes"]
for slot, final in enumerate((b"x\n6 ,", b"x\n5\x00d")):
    rows = {r["method"]: r for r in saved["rows"] if r["slot"] == slot}
    assert digest(final) == rows["adaptive"]["sha256"]
    vector = rows["discovery"]["observations"]
    print(plan["order"][slot], [vector[str(i)]["differences"] for i in (0, 1, 4, 6)])
    for method in ("adaptive", "selected", "symptom"):
        row = rows[method]
        example = final if method == "adaptive" else entry(row["index"])
        assert digest(example) == row["sha256"]
        print(method, repr(example), labels[method][slot], row["endpoints"])
PY
```

For grouping, entry 3 is `b"x\n676 ,\n"`. For NUL, entry 4 is
`b"x\n105\x00d\n"`. The independent endpoint worker found only
grouping loss on the first and only NUL loss on the second. The NUL
symptom-only submission had exactly the grouping digest, a grouping
transition and an absent NUL predicate on both releases. No refusal or
ambiguous submission occurred to audit. A second tally counted transitions
and exclusions directly from all 30 endpoint records and agreed with
the classifier. Original and final digests were checked separately.

## Provenance and interpretation

Follow the [replication commands](../bench/README.md#study-2-development-comparison).
The protocol was committed at `dd1dc95`. On December 17 the original
query yielded zero hits. The [query correction](same-symptom-protocol.md#query-correction-before-screening-2026-12-17)
at `621f292` preceded viewing new hits. The [tested code](https://github.com/moonrunnerkc/doppelbug/commit/aedd311a8aed3b5d8e672ff51728146b943dba41)
was bound by [the lock](https://github.com/moonrunnerkc/doppelbug/commit/a35352b9dd957f94350702b2bc1a89b5d5bcc422)
before the [single run](https://github.com/moonrunnerkc/doppelbug/commit/0b256e62a74d19ae2bcaf10dd0b6bb0bf70da82f).
No family, probe or threshold changed after locking.

File SHA-256 values include whitespace. The internal checksums use canonical JSON.

```text
e3c62d0ebd7e415e70107934197d51827e683104e45f91cbfaff7c027555e42a  bench/study2/manifest.json
0c2ba67757aa03ee6897bb6eba36e31687a85fed0e287060b8f3972af04c31ae  bench/study2/evidence.json
```

Network denial covered the whole evaluation tree. The public record
omits mask bytes and their hashes. All decisions preceded scoring.
Canary checks found no escape in tested exports. This establishes
neither a privacy guarantee nor common implementation causes.

Keep the catalog-selected probe as the baseline for any future
development work. Prioritize independent qualifying pairs before adding
search complexity. These results do not justify removing production
validation or advancing to independent replication.
