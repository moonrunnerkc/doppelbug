# CSV experiments, version 1

Use the [locked profiles](../envs/profiles.toml). The search operation
is the user-specified installed profile. No scoring boundary selects a
probe. The development matcher supports exact named pandas C versus
Python differences on the same release and target parser exceptions.
Exception searches run on all four libraries with the same invariance
and validation requirements. A matched exception can be expected behavior.
Polars compute and shape failures, DuckDB invalid input and conversion
failures, Arrow invalid input and pandas parser exceptions share the
parser symbol. Empty input and decoding exceptions have separate symbols
when distinguished by the library.
A reference reader can be wrong.

The [ordered matrix](../src/doppelbug/fingerprint.py) starts with the
requested settings. Each subsequent probe changes one option relative
to that call. Remove duplicate configurations in first-seen order.
Compare shape, column labels, dtypes, null positions and values using
bits 1, 2, 4, 8 and 16. Compare overlapping cells by position without
building a hash grid. NFC folds canonically equivalent strings. This
can hide normalization defects. Keep decimal scale, UTC versus naive
timestamps, signed float zero and binary64 hex values. In pandas comparisons
NaN is missing. Equal numeric int and float values can differ in dtype only.

- [pandas 2.2.3](https://pandas.pydata.org/pandas-docs/version/2.2.3/reference/api/pandas.read_csv.html)
  and [3.0](https://pandas.pydata.org/pandas-docs/version/3.0/reference/api/pandas.read_csv.html)
  support string conversion, disabled default NA detection, disabled quoting,
  no header, decimal comma, comma grouping, U+202F grouping and U+066B
  decimal. C additionally disables low memory. Python omits this option.
  The pandas PyArrow engine shares Arrow and uses delimiter probes only.
- [Polars](https://docs.pola.rs/api/python/stable/reference/api/polars.read_csv.html)
  eager and collected lazy reads vary inference length across 0, 1, 10,
  full file and header absence. Check installed 1.27.1 before expanding.
- [DuckDB](https://duckdb.org/docs/stable/data/csv/overview) uses automatic
  or explicit dialects with full versus 2048-row sampling and all-varchar.
- [Arrow 19](https://arrow.apache.org/docs/19.0/python/csv.html) reads
  single-threaded and varies comma, semicolon, pipe and tab delimiters.

Documentation consulted 2026-12-16. The Polars and DuckDB links track
current documentation. Installed worker tests determine compatibility.
Discovery is separate from digit, letter, punctuation and length changes.
Reserve BOM, line-ending change, final newline toggle, quoting change and
row duplication exclusively for validation. Require five comparable
validation results. A missing observation never supports acceptance.

For the separate disclosure comparison, use semicolon delimiting and
explicit (thousands, decimal) pairs (comma, period) and (period, comma).
The attribute named comma indicates comma grouping. A single preset
cannot otherwise distinguish that locale from a default decimal marker
equal to the requested grouping marker.
