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
