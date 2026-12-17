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
