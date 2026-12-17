# Doppelbug

Masking a confidential CSV can remove the parsing failure you need to report.
This repository starts with a synthetic pandas experiment. It compares two CSV
readers under five settings and looks up the observed pattern in a public
catalog. The general matcher and held-out study are planned.

From the repository root on macOS arm64 with uv and Python 3.12, prepare the
legacy environment online.

```sh
uv venv --python 3.12 .doppelbug/envs/legacy
uv pip install --python .doppelbug/envs/legacy/bin/python --only-binary :all: pandas==2.2.3 numpy==2.3.5
```

Run the examples offline.

```sh
.doppelbug/envs/legacy/bin/python -I legacy/doppelbug.py
.doppelbug/envs/legacy/bin/python -I legacy/doppelbug.py --replay 62
```

Compare the [demo](legacy/expected_demo_output.txt) and
[replay](legacy/expected_replay_62.txt) with the reference outputs.
The slash example selects `0x10`. The embedded NUL produces `NO MATCH`
with all settings. Use invented inputs only. A shared pattern cannot establish
a common cause. The legacy demo assigns no modern evidence level and provides
no differential privacy guarantee.
