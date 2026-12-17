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

## Stress and disclosure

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

## Recommendation

Revise the study before seeking a confirmatory result. A new preregistered
collection round needs more independent defects across libraries,
including failures where format-preserving masking loses the trigger.
Do not select held-out cases on observed method performance.
