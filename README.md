# Doppelbug

Can a synthetic CSV trigger the same bug as a confidential file?
Doppelbug compares local readers, searches independently generated files
and checks a candidate with reserved experiments. Try the synthetic
pandas example below. A supported match produces a standalone Python
script. A refusal produces an explanation without a payload.

## Try it on Apple Silicon

From the repository root with uv and CPython 3.12, set up online.

```sh
uv sync --locked
uv run doppelbug env sync
```

Run offline. Choose fresh output directories on subsequent runs.

```sh
uv run --offline --no-sync doppelbug catalog build --tier 8
uv run --offline --no-sync doppelbug reproduce examples/demo/grouping.toml --output reports/grouping
.doppelbug/envs/pandas302/bin/python -I reports/grouping/repro.py
uv run --offline --no-sync doppelbug disclose reports/grouping
uv run --offline --no-sync doppelbug reproduce examples/demo/ordinary.toml --output reports/ordinary
```

The [grouping example](examples/demo/grouping.toml) compares pandas 3.0.2
C and Python readers under a semicolon dialect. The accepted L2 example
prints `20`, a dtype and value difference. The [ordinary input](examples/demo/ordinary.csv)
returns `no_failure_observed` and no script. Use the full ID from
`evidence.json` with `doppelbug replay` to run the original catalog entry.
The standalone script runs the final synthetic bytes, which may be shorter.

## Scope and evidence

Use synthetic files only. The development build supports selected pandas
C and Python comparisons and parser exception searches across pandas,
Polars, DuckDB and PyArrow. Try the [Polars example](examples/demo/README.md#reproducing-a-parser-exception).
[Locked profiles](envs/profiles.toml) and [worker isolation](docs/design.md)
were tested on macOS 27.2.1 arm64 and CPython 3.12.13. Use `make check`
after setup and catalog generation.

L0 matches a symptom. L1 adds a complete fingerprint. L2 adds perturbation
and reserved probe agreement. L3 requires independent release transitions.
L4 also checks execution at a mapped Python fix. A match cannot establish
a common cause. IDs and reports can reveal information about the source.
File sizes do not measure that leakage. No differential privacy guarantee.

See the [experiment design](docs/experiment_space.md), [development results](docs/dev_results.md),
[benchmark](bench/README.md) and [pilot protocol](docs/pilot.md).
See the [measured results](docs/results.md) for the development shortfall and stress failure.

In [Study 2](docs/same-symptom-results.md), one catalog-selected probe
and the full method both solved the only eligible pair. Both families
were already known. [Rebuild the tables](bench/README.md#study-2-development-comparison)
without running readers.

In [Study 3](docs/absent-catalog-results.md), full Doppelbug refused both
withdrawals from a reduced catalog. A letter edit distinguished three
false leads that matched every discovery probe. The same two known
families supplied all cases. [Rebuild the comparison](bench/README.md#study-3-catalog-withdrawals).

## Original experiment

```sh
uv run --offline --no-sync doppelbug legacy demo
uv run --offline --no-sync doppelbug legacy replay 62
```

The [legacy experiment](docs/legacy.md) uses pandas 2.2.3 and NumPy 2.3.5.
Its printable catalog and two-digit IDs are separate from modern replay.
