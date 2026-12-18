# Study 3 results

**Keep the invariance check.** On December 18, 2026 full Doppelbug
refused both primary withdrawals, accepted all four primary positives
and delivered no incorrect example. Each competitive alternative,
including all discovery, submitted entry 6 when grouping was withdrawn.
It reproduced neither defect. Six more contexts repeated the pattern.
No simpler measured method matched both safety and positive coverage.
The one deciding difference was the applicability of a letter edit.
All five reserved readings agreed with the false leads.

This is incremental benefit on one known pair in a reduced catalog.
The evidence leaves open whether a single probe followed by that one
edit would do as well. It cannot establish reliability on new defects.

## What was missing

The [registered protocol](absent-catalog-protocol.md) uses the previously
known Study 2 pair. Both public examples, both fresh examples and all
eight 200,000-row stand-ins produced mask 20 (dtype and value differences)
on pandas 3.0.2 C versus Python with semicolon delimiter and comma
grouping. All showed only the intended transition. The C reader lost
the suffix after digits and preserved the field at the other endpoint,
3.0.3 for grouping or 3.1.2 for NUL. Ordinary and unrelated controls
were outside the tested relation. The unrelated grouping control was
itself positive for NUL. These endpoints bracket the behavior.

The [audit](../bench/study3/audit.json) took 25.55 seconds. All 256
original IDs passed hash verification. There were 251 distinct byte
strings. Duplicate pairs (15, 79), (47, 111), (62, 94), (175, 239)
and (190, 222) agreed in each pair and kept their original IDs.
We excluded 8 encoding errors, 10 parser errors and 6 malformed or
misaligned cases. There were no dual triggers or worker failures.
The remaining 232 form the common base. The table counts original
entries. All target entries and three distractors had the initial symptom.

| View | Entries | Grouping only | NUL only | Neither | Mask 20 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Common | 232 | 1 | 16 | 215 | 20 |
| Withdraw grouping | 231 | 0 | 16 | 215 | 19 |
| Withdraw NUL | 216 | 1 | 0 | 215 | 4 |

Each removal is exact. Index 3 carries grouping. NUL occurs at 4 and 5
plus each multiple of 32 through 224 added to both indices. Entries
6, 102 and 198 have mask 20 and neither transition. Both sources saw
each view. Absence is confined to the visible originals after excluding
24 files. The unmodified tier contains both defects. Reduction can
produce new bytes. Masking can reconstruct a trigger from the source
itself and falls outside this comparison.

## Primary comparison

A direction needs both a correct base reproduction and a supported
refusal when its family is removed. The opposite removal tests whether
the method still reproduces the source with the rival gone.

| Source | Full base | Full withdrawal | Selected base | Selected withdrawal | Opposite removal, both | Solved by |
| --- | --- | --- | --- | --- | --- | --- |
| Grouping | Correct | Panel disagreement | Correct | Failed reproduction | Correct | Full only |
| NUL | Correct | No candidate | Correct | No candidate | Correct | Both |

One direction solved by both, one by full only, zero by selected only,
zero by neither. Full solved 2/2 against 1/2, a paired difference of
+1 direction. The separate endpoint tally agrees. The unit here is a
direction within one pair. The 48 primary and 144 sensitivity decisions
are correlated. There are no new families.

### Primary outcomes, seed 40192

Base and opposite columns give correct / present trials. Wrong counts
the rival alone on absence. Miss counts neither trigger on absence.
Errors use wrong plus miss, first per absent trial and then per submission
on absence. The last column covers incorrect submissions across all views.
A dash means undefined because nothing was submitted.

| Method | Base | Opposite | Supported refusals / absent | Wrong | Miss | Errors / absent | Errors / absent submissions | Errors / all submissions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Full | 2/2 | 2/2 | 2/2 | 0 | 0 | 0/2 | - | 0/4 |
| Selected | 2/2 | 2/2 | 1/2 | 0 | 1 | 1/2 | 1/1 | 1/5 |
| Strings | 2/2 | 2/2 | 1/2 | 0 | 1 | 1/2 | 1/1 | 1/5 |
| No header | 2/2 | 2/2 | 1/2 | 0 | 1 | 1/2 | 1/1 | 1/5 |
| U+202F | 2/2 | 2/2 | 1/2 | 0 | 1 | 1/2 | 1/1 | 1/5 |
| Two probes | 2/2 | 2/2 | 1/2 | 0 | 1 | 1/2 | 1/1 | 1/5 |
| All discovery | 2/2 | 2/2 | 1/2 | 0 | 1 | 1/2 | 1/1 | 1/5 |
| Symptom | 1/2 | 2/2 | 0/2 | 2 | 0 | 2/2 | 2/2 | 3/6 |

### Sensitivity outcomes, seeds 40301, 40302 and 40303

| Method | Base | Opposite | Supported refusals / absent | Wrong | Miss | Errors / absent | Errors / absent submissions | Errors / all submissions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Full | 6/6 | 6/6 | 6/6 | 0 | 0 | 0/6 | - | 0/12 |
| Selected | 6/6 | 6/6 | 3/6 | 0 | 3 | 3/6 | 3/3 | 3/15 |
| Strings | 6/6 | 6/6 | 3/6 | 0 | 3 | 3/6 | 3/3 | 3/15 |
| No header | 6/6 | 6/6 | 3/6 | 0 | 3 | 3/6 | 3/3 | 3/15 |
| U+202F | 6/6 | 6/6 | 3/6 | 0 | 3 | 3/6 | 3/3 | 3/15 |
| Two probes | 6/6 | 6/6 | 3/6 | 0 | 3 | 3/6 | 3/3 | 3/15 |
| All discovery | 6/6 | 6/6 | 3/6 | 0 | 3 | 3/6 | 3/3 | 3/15 |
| Symptom | 3/6 | 6/6 | 0/6 | 6 | 0 | 6/6 | 6/6 | 9/18 |

All methods had zero false refusals, unavailable positives, recoveries,
unresolved or unscored submissions, other abstentions, delivery failures
and execution failures in both cohorts. Every favorable and adverse
error bound thus equals the observed count. No slot was excluded or
rerun. All 40 primary and 120 sensitivity submissions were scored.
Always refusing analytically makes zero errors, submits nothing and covers
0/4 and 0/12 positives. It solves no direction.

These are all differences, for **each** of the four seeds.

- Grouping withdrawn from grouping. Full refused. Selected, strings,
  no header, U+202F, two probes and all discovery each proposed entry 6.
  Symptom proposed the rival NUL entry 4, `b"x\n105\x00d\n"`.
- NUL withdrawn from NUL. Full and all six competitive methods refused.
  Symptom proposed grouping entry 3.
- NUL on the base. Full reproduced NUL, as did all competitive methods.
  Symptom proposed grouping entry 3. These were the only incorrect
  positive submissions, 1/4 and 3/12 for symptom.

No reversal or lost positive coverage accompanied full's refusals.
All 16 full deliveries passed L2, original replay and standalone checks.
The original and reduced bytes independently showed the exclusive
transition, giving development L3. The NUL reduction was `b"x\n5\x00d"`.
Baseline proposals have endpoint evidence only.

## Worked check and attribution

With grouping present, the primary grouping input matched index 3,
`b"x\n676 ,\n"`, reduced to `b"x\n6 ,"`. Removing that one original
left three exact matches on all nine localized observations, indices
6, 102 and 198. The mask sequence in matrix order was
`20 0 20 20 0 20 0 20 20`. Even exhaustive discovery proposed the same
bytes a maintainer would have received from the one-probe method,
**`b"x\n475,33E+33\n"`**. Both field predicates were outside their domains
on both endpoints. This is an incorrect reproduction under the registered
definition. It makes no claim about other possible parser defects.

The [panel](../src/doppelbug/validate.py) compares digit, letter,
punctuation and length edits plus five reserved observations together.
The localized grouping field has no letter to shift. Each distractor
has an exponent letter. Shifting it removes the symptom. Exact panel
equality distinguishes inapplicable from applicable with disappearance.
Both sides preserved the symptom for digits and length and lost it for
punctuation. Each reserved comparison returned 20 on both sides.
The combined panel rejected all three. Reserved observations alone
eliminated zero. No reduction or replay was needed for this refusal.

The following counts hold separately for 40192, 40301, 40302 and 40303.
Cells count all matches followed by confirmed rival matches. Discovery
uses the executed discovery-only method. Full stopped early for NUL.

| Withdrawn target | Symptom | Selected | All discovery | Reserved alone | Complete panel |
| --- | ---: | ---: | ---: | ---: | ---: |
| Grouping | 19 (16) | 3 (0) | 3 (0) | 3 (0) | 0 (0) |
| NUL | 4 (1) | 0 (0) | 0 (0) | Unobserved | Unobserved |

One of two primary and three of six sensitivity withdrawals challenged
the selected method and reached validation with incorrect exact matches.
All came from grouping. Zero confirmed rivals survived the selected
probe or reached validation. **Validation against a confirmed rival
collision remains untested.** On NUL, full observed coordinates 7, 0, 1.
Strings returned 16 against 0 for the remaining symptom matches.
Discovery sufficed. Two neither entries, 57 and 185, had unavailable
initial comparisons in every view. They stayed in the views and supplied
no exact evidence. No qualifying rival or selected candidate had that gap.

In the locked reader, the field `gates.reserved` counts survivors after
the complete panel. To check the five reserved outcomes separately,
run this from the checkout root on saved observations.

```sh
uv run --offline --no-sync python - <<'PY'
from bench.study2.records import read_checked
from bench.study3.plan import BASE, checked
from doppelbug.generator import entry

plan = checked()
saved = read_checked(BASE / "evidence.json")
view = plan["views"][1]["digest"]
for row, check in zip(saved["rows"], saved["checks"], strict=True):
    job = row["job"]
    if job["view"] != view or job["slot"] % 2:
        continue
    if job["method"] == "selected":
        print(job["slot"], entry(row["index"]), check["endpoints"])
    if job["method"] == "full":
        (source,), candidates = row["validation"]
        assert len(candidates) == 3
        for candidate in candidates:
            assert source["reserved"] == candidate["reserved"]
            assert source["invariants"] == [True, None, False, True]
            assert candidate["invariants"] == [True, False, False, True]
PY
```

## Costs

Cold preparation included fresh regeneration, discovery and probe choice.
Gains count comparable unequal entry pairs for coordinates 1 through 8.
Strings won by matrix order even when all eight gains were zero.

| View | Cold ms | Gains | Tied maxima |
| --- | ---: | --- | --- |
| Common | 3070 | 64 0 0 64 0 64 0 0 | 1, 4, 6 |
| Withdraw grouping | 3085 | 48 0 0 48 0 48 0 0 | 1, 4, 6 |
| Withdraw NUL | 3085 | 0 0 0 0 0 0 0 0 | All |

Warm medians are elapsed milliseconds across six primary or eighteen
sensitivity attempts per method. Peaks are maximum Darwin wait4 bytes
per attempt, potentially including descendants, never a tree sum.
Probes count localized discovery coordinates including the recheck,
excluding the initial source read, localization, validation and replay.

| Method | Primary ms | Sensitivity ms | Primary peak bytes | Sensitivity peak bytes | Probes per attempt |
| --- | ---: | ---: | ---: | ---: | ---: |
| Full | 23652.5 | 25372 | 215826432 | 220315648 | 9 or 3 |
| Selected | 9609 | 11628 | 215826432 | 216465408 | 2 |
| Strings | 9589 | 11621 | 216219648 | 217972736 | 2 |
| No header | 9737.5 | 11630 | 216350720 | 217956352 | 2 |
| U+202F | 9619 | 11600.5 | 215597056 | 219611136 | 2 |
| Two probes | 9994 | 11970 | 217219072 | 219693056 | 3 |
| All discovery | 11680.5 | 13718.5 | 216350720 | 218923008 | 9 |
| Symptom | 1192.5 | 1230 | 218415104 | 220037120 | 0 |

Only the four NUL withdrawals used three full probes. On the primary
grouping withdrawal, full took 11,983 ms, discovery only 10,668 ms and
selected 9,089 ms. These are separate end-to-end attempts. Full includes
report generation and, on acceptance, reduction, verification and replay.
No isolated time for the letter check was measured.

The run used up to eight concurrent attempts within one source.
Warm time includes matcher startup, source read and delivery. Summed
warm times were 2,205,367 ms with overlap. Separate batch scoring took
1,235 ms. The private start through scoring spanned 364.93 seconds.
Timing depends on concurrency and host conditions.

## Reproduction and scope

Use the [reconstruction commands](../bench/README.md#study-3-catalog-withdrawals).
The protocol at `5479547` preceded qualification at `97db712`.
The [implementation](https://github.com/moonrunnerkc/doppelbug/commit/358e8dff1f6cf0d81360113250761a88c61c5404)
was bound by the [lock](https://github.com/moonrunnerkc/doppelbug/commit/b4c7ea3144556de8b2aead29869aac8e3179f07f)
before measurement. The [manifest](../bench/study3/manifest.json)
records the 93 file commitments, environment descriptors, schedule and
view digests. The adapter leaves the product binding unchanged. Historical
IDs still require the corresponding source and environment.

Apple M5 Max, 64 GiB, macOS 27.2.1 arm64, CPython 3.12.13, uv 0.11.13,
NumPy 2.3.5 and PyArrow 19.0.1. All three pandas environments matched
their locks and Study 2 descriptors. macOS sandbox-exec denied network
access across the evaluation tree. Scans covered the staged public
indexes, decisions, reports, payloads and evidence. A clean scan cannot
prove privacy. No differential privacy or common implementation cause
is established. The original 30-case pilot remains inconclusive.

The [evidence commit](https://github.com/moonrunnerkc/doppelbug/commit/bdf52d69da2936e1fb5d3aebc66920e3e048cb2a)
contains the [closed rows and endpoint arrays](../bench/study3/evidence.json).
No protocol deviation or tuning. File SHA-256 values include whitespace.

```text
53efcfd112a3e61bca1051393bc5015dbafccea1d93d4875c11883660521e228  bench/study3/audit.json
bfa218df9d4e15f9aa185a45f3c227a291e875c09888c6884cd4d5bcf59ca74a  bench/study3/manifest.json
345da24fd162669f1b1cff56d286bd54ff30a766c6d70679ed47c7ca77a89d58  bench/study3/evidence.json
```
