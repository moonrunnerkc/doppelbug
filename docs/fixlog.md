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
