# Synthetic demonstrations

Run the [root example](../../README.md) first. It demonstrates one
successful report, replay of standalone bytes and one refusal. For
a full comparison on 200,000 synthetic rows per input, run the
[benchmark](../../bench/README.md). Its case files are created in
temporary directories. It never requires a private CSV.

The optional [large example](stress.py) generates ten million rows from
the verified grouping case, runs reproduction, scans emitted files and
removes the source before any separate replay. It replays only a returned
ID. The [recorded attempt](../../docs/results.md) hit the configured
memory limit. The smaller success does not establish large-file support.

## A misleading pattern

The [near miss](near.csv) also contains whitespace immediately before a
comma. A following digit changes the behavior. Both readers preserve text,
so the declared type and value difference is absent. Try this in a fresh
output directory after setup.

```sh
uv run --offline --no-sync doppelbug reproduce examples/demo/near.toml --output reports/near
```

Expect `no_failure_observed` with no script. An ID alone cannot explain
the mechanism. An agreed tier 8 catalog and operation profile make its
index one byte. The complete report and replay ID require more information.

## Reproducing a parser exception

After setup and tier 8 generation, run this synthetic example from the
checkout root with a new output directory.

```sh
uv run --offline --no-sync doppelbug reproduce examples/demo/integers.toml --output reports/integers
.doppelbug/envs/polars/bin/python -I reports/integers/repro.py
```

The [integer input](integers.csv) falls outside the signed 64-bit range.
The [case](integers.toml) declares a parser exception without a second
reader. The L2 script prints `parser`. This demonstrates an observable
exception. It does not establish incorrect behavior or a release
transition. The example is ineligible for the defect count.
