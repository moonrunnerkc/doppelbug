# Pilot status

**INCONCLUSIVE.** The [protocol](pilot.md) calls for 8 to 12 verified
development clusters and 30 independent held-out clusters. Only two
development clusters qualified. No held-out cases were enrolled, no
inventory was frozen and no held-out measurement took place.
The 30-case denominator remains unchanged. There is no estimate of
held-out coverage, accuracy, uncertainty or comparative performance.

## Development evidence

The [CLI measurements](../bench/final-dev.json) used revision
`fccb3a3` on the designated Apple M5 Max with macOS 27.2.1 arm64 and
CPython 3.12.13. Run the [development benchmark](../bench/README.md)
after [setup](../README.md). The full IDs require this exact profile.
The public index was prepared before warm timing. Each timing starts
before CLI startup and ends after the report is written. Scoring is separate.
The field core_peak_bytes records Darwin wait4 on the CLI process.
It can include descendant peaks. Do not interpret it as exclusive
memory or the concurrent sum across a process tree.

| Development input | Adaptive ms | Exhaustive ms | Discovery probes each | Supported index | Independent score |
| --- | ---: | ---: | ---: | ---: | --- |
| Grouping | 18695 | 18921 | 9 | 3 | L3 |
| Embedded NUL | 25257 | 25380 | 10 | 4 | L3 |

Both repeated adaptive reports matched byte for byte. The first and
repeat report hashes cover the complete file set. The two accepted
submissions matched the independently verified transition on the same
release pair as the source. Both indices fit in one byte after agreement
on catalog, tier, operation, environment and experiment definitions.
The complete ID, trace and report exceed that size.

| Method | Confirmed out of two | Submitted examples that missed the trigger |
| --- | ---: | ---: |
| Adaptive | 2 | 0 |
| Exhaustive | 2 | 0 |
| Type masking | 0 | 2 |
| Layout masking | 2 | 0 |
| Single symptom | 2 | 0 |

The matcher tied two comparators and saved no discovery probes.
The [same-symptom control](dev_results.md) separated on three probes.
This control is distinct from the two scored release pairs. No frozen
pairwise split, merge or collision statistics exist. The zero observed
errors on two known families give little information about error rates.

### Replay after the reader changes

The [reader regression run](../bench/reader-dev.json) at revision
`c803a5f` used the same Mac, warm timing boundaries, 200,000-row
stand-ins and endpoint checks. Use this file for IDs after the
[parser adapter change](fixlog.md#2026-12-17-parser-exceptions-and-large-duckdb-inputs).
The earlier IDs stay bound to their original worker code.

| Input | Adaptive ms | Repeat ms | Exhaustive ms | Probes per run | Independent score |
| --- | ---: | ---: | ---: | ---: | --- |
| Grouping | 18379 | 18629 | 18682 | 9 | L3 |
| Embedded NUL | 25071 | 25110 | 25366 | 10 | L3 |

Both IDs replayed with difference mask 20. For each case the adaptive
and repeated report digests were identical. Decisions, endpoint pairs,
scores and probe counts matched the earlier measurements for every
method. These are repeated observations of the same two cases.

## Catalog saturation

The [full public sweep](../bench/diversity.json) at revision `950faaf`
ran the same discovery profiles on nested prefixes of grammar 1.
The table separates unavailable comparisons from distinct classes.
An invariance vector here is complete only if all four edits apply
and return comparable observations. This is a stricter counting rule
than the acceptance minimum. It excludes most small inputs.

| Profile | Tier | Comparable discovery vectors | Distinct | Target | Complete invariance vectors | Distinct |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Grouping | 8 | 254 | 12 | 8 | 46 | 3 |
| Grouping | 12 | 4084 | 14 | 16 | 750 | 3 |
| Grouping | 16 | 65308 | 14 | 32 | 12003 | 3 |
| NUL | 8 | 256 | 10 | 8 | 38 | 2 |
| NUL | 12 | 4096 | 11 | 16 | 622 | 2 |
| NUL | 16 | 65536 | 11 | 32 | 9955 | 2 |

From 256 to 512 entries, grouping added two discovery classes and NUL
added one. Every subsequent doubling added zero. Both profiles missed
the larger diversity targets. The recorded always_agree_features arrays
use the zero-based [grammar alternatives](../src/doppelbug/generator/__init__.py).
For example, ordinary integers and signed leading zeros never produced
a difference on either profile. This only covers these matrix settings.

## Stress test

The [stress run](../bench/stress.json) used the grouping stand-in at
10,000,000 rows (167,659,355 bytes). On the same Mac, wait4 reported
4,305,649,664 peak bytes and the reproduction ended after 6,634 ms
with an infrastructure failure at the sampled 4 GiB memory bound.
No replay was possible at that size. No other library had an eligible
development defect for a stress run. Run the synthetic stress command
from the checkout root after online setup and tier 8 generation.

```sh
sandbox-exec -p '(version 1)(allow default)(deny network*)' uv run --offline --no-sync python -m examples.demo.stress
```

The reviewed development reports, output and catalog caches passed the
tested canary checks. The index has 256 choices at tier 8. This is an
eight-bit worst-case capacity conditional on the agreed descriptors,
not measured joint information. No held-out privacy or performance
criterion can be certified. See [limits](limitations.md) and
[related work](related_work.md).

## Exploratory disclosure

The [synthetic sample](pilot.md#exploratory-disclosure-sample) used
revision `36e7687` on the same Mac. This revision changed the locale
presets and replay profile hash. Use the earlier recorded revision for
the development IDs above. The [diagnostic](../bench/README.md#isolation-and-disclosure-diagnostics)
trained on eight files from four families and tested on eight files
from four other families. Each split included all four coarse shapes.
No held-out defects were used.

The table gives test accuracy as correct predictions out of eight.
The ID includes absence. The reason includes acceptance. The complete
report is a single categorical observation. The original discovery
vector is a hypothetical channel that the report does not publish.

| Source attribute | Training majority | ID | Reason | Whole report | Original vector |
| --- | ---: | ---: | ---: | ---: | ---: |
| Value shape | 2 | 2 | 4 | 2 | 8 |
| Four columns | 6 | 6 | 6 | 6 | 5 |
| Ten rows | 4 | 6 | 6 | 6 | 6 |
| Higher numeric range | 3 | 3 | 3 | 3 | 4 |
| Comma grouping | 3 | 3 | 3 | 3 | 6 |

The [aggregate estimates](../bench/disclosure.json) give the point
estimate followed by the 2.5 and 97.5 percentiles of 500 family
bootstrap replicates. For the ten-row indicator, the whole report
yielded 0.339 estimated bits (0.092 to 0.652) and accuracy of 0.75
(0.25 to 0.875). Majority accuracy was 0.50 (0.125 to 0.875).
The experiment is too small to establish a reliable advantage.

Miller-Madow estimates use all 16 files. Sparse categories can produce
negative estimates or estimates above the theoretical maximum, as
with 2.135 bits for four shapes under the original vector. These are
estimation errors. Identical prediction scores across channels cannot
establish that they disclose the same information.

## Recommendation

Revise the study before seeking a confirmatory result. A new preregistered
collection round needs more independent defects across libraries,
including failures where format-preserving masking loses the trigger.
Do not select held-out cases on observed method performance.
