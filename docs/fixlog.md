# Development findings

## 2026-12-16, initial worker checks

On macOS arm64 the CPython 3.12.13 call to set an 8 GiB RLIMIT_AS
raised ValueError before any parser ran. Use the resident size in
PROC_PIDTASKINFO to enforce a sampled limit and wait4 to collect the peak.
The worker smoke tests exercise launch and the resource watchdog.

DuckDB 1.2.2 rejected BytesIO without fsspec. A direct two-column smoke
test also raised BinderException for auto_detect=False without a schema.
Use a fixed scratch filename and set header, quote, escape and delimiter
explicitly in the explicit dialect, retaining type inference. The two
DuckDB smoke tests exercise these reads. Both issues were reproduced
in isolated interpreters before integration. No frozen artifacts exist.

## 2026-12-16, large integer conversion

Public tier 8 preparation stopped at a wide row on pandas 3.0.2.
An isolated one-column file with 309 repeated nonzero digits, semicolon
delimiter and comma grouping reproduced OverflowError in both engines.
The worker treated conversion overflow as an infrastructure error.
Classify target overflow explicitly. A reference overflow leaves the
comparison unavailable. The following batch member must still run.
The regression test test_conversion_overflow_preserves_batch failed
with infrastructure_failure before the change. No freeze was affected.

## 2026-12-17, evidence summary validation

A constructed summary could contain an arbitrary identifier because the
dataclass annotations alone did not validate values. The new regression
test test_summary_rejects_unapproved_fields failed before validation.
Check decision, tier 8 ID, index, level and distinct probe coordinates
at construction. Refusals cannot contain IDs. No frozen artifact changed.

## 2026-12-17, disposable ledger integrity

A synthetic interruption test showed that a changed case count could
extend a resumed run. The original completion marker also failed to
bind the recorded submission and verdict. Bind the count on first use
and verify content digests before crediting completed records.
test_changed_submission_or_case_count_blocks_resume failed before the
change and passes after it. No real ledger or frozen artifact exists.

## 2026-12-17, numeric locale presets

The first development disclosure attempt stopped at case validation.
The diagnostic requested period grouping alone. That would leave a
period decimal marker too, and the case vocabulary lacked a paired
locale preset. test_both_numeric_locales failed on the paired cases.
Use two explicit reciprocal decimal and grouping pairs with semicolon
delimiting. The worker already accepts those options. The regression
passes with both pairs. The population, thresholds and grammar are
unchanged. Existing full IDs require their original source revision
because case code is part of the profile hash. No freeze exists.

## 2026-12-17, parser exceptions and large DuckDB inputs

Polars ComputeError and DuckDB InvalidInputException escaped the worker
and discarded subsequent batch observations. The prior adapter normalized
only a subset of the libraries' exceptions. DuckDB also copied its staged
input to a second file subject to the output limit. It failed on a valid
CSV just over 1 MiB. Parser cases reaching report generation had no
standalone implementation.

Classify known reader exceptions at the parse call, keep configuration
errors separate and let DuckDB read its existing handle. Share the adapter
with standalone scripts. Require the same full evidence as for differential
cases. The six batch and standalone checks and the larger DuckDB input
in [worker tests](../tests/test_workers.py) failed before this change and
passed afterward. [CLI tests](../tests/test_pipeline.py) cover Polars
eager and lazy replay after source removal. Worker and operation hashes
changed. Earlier IDs require the recorded revisions. No frozen artifacts
were affected.

## 2026-12-17, unverified score arrays

A file containing 30 favorable rows could produce PASS without a
method lock, a cohort or a run. The report trusted a per-row flag and
read a loose array. The regression test_unbound_rows_cannot_certify_a_pilot
failed before the correction and passed after it.

Require the public method inventory, both freeze commitments, a matching
run claim and checked submission and verdict digests. Exercise a complete
synthetic run, interrupted scoring and modified files in
[scoring tests](../tests/test_scoring.py). The real pilot has no freeze,
no measured cases and no affected artifacts.
