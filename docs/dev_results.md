# Development observations

## Small catalog feasibility

Use the [grouping endpoint test](../bench/defects/grouping.toml) on the
[designated machine](pilot.md). Run C versus Python on pandas 3.0.2
with semicolon delimiter and comma grouping. The first 32 generated
files of grammar 1 form nine comparable discovery classes.
The public reproduction and an unrelated numeric-prefix NUL control
both yield mask 20 (dtype plus value). Forcing strings, removing the
header and switching grouping to U+202F separate the two. The exact
search finds indices 3 and 6. Fresh CLI processes replayed both with
mask 20. See [the integration test](../tests/test_observe.py).
This is a discovery check only. Index retrieval does not establish
a correct reproduction, and the original reproduction stays out of the
index. The [eligibility harness](../bench/verification.json) independently
confirms the public transition.
