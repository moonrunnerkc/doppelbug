# Doppelbug

Masking a confidential CSV can remove the parsing failure you need to report.
This repository starts with a synthetic pandas experiment. It compares two CSV
readers under five settings and looks up the observed pattern in a public
catalog. The general matcher and held-out study are planned.

From the repository root on macOS arm64 with uv and Python 3.12, prepare the
[locked reader environments](docs/design.md) online. The legacy profile uses pandas 2.2.3 and NumPy 2.3.5.

```sh
uv sync --locked
uv run doppelbug env sync
```

Run the examples offline. Use `make check` for the local verification task.

```sh
uv run --offline --no-sync doppelbug env list
.doppelbug/envs/legacy/bin/python -I legacy/doppelbug.py
.doppelbug/envs/legacy/bin/python -I legacy/doppelbug.py --replay 62
```

Compare the [demo](legacy/expected_demo_output.txt) and
[replay](legacy/expected_replay_62.txt) with the reference outputs.
The slash example selects `0x10`. The embedded NUL produces `NO MATCH`
with all settings. Use invented inputs only. A shared pattern cannot establish
a common cause. The legacy demo assigns no modern evidence level and provides
no differential privacy guarantee.
