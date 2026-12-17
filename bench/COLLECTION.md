# Development collection

On 2026-12-16 Mountain time, use GitHub REST search/issues with
`repo:OWNER/REPO is:issue is:closed read_csv in:title created:2024-01-01..2026-05-01`.
Repeat with `is:pr is:merged` in place of `is:issue is:closed`.
Use sort=created, order=desc, per_page=5. Fetch page 1 for each,
then pages 2 and 3 of issues for pandas and Polars. Search counts are
metadata only. They cannot establish feasibility of a sealed cohort.

| Repository | Issues returned by search | PRs | Issue pages inspected |
| --- | ---: | ---: | --- |
| pandas-dev/pandas | 51 | 44 | 1 to 3 |
| pola-rs/polars | 56 | 19 | 1 to 3 |
| duckdb/duckdb | 59 | 7 | 1 |
| apache/arrow | 1 | 0 | 1 |

For pandas also query `repo:pandas-dev/pandas is:pr is:merged NUL CSV in:title`
with the same pagination on page 1. Inspect the supplied legacy leads,
issue timelines, linked PR metadata and PyPI JSON. All viewed families
are development knowledge. The 36 search hits plus the three known
issue leads and Polars duplicate parent 22943 exhaust the 40 candidate
limit. No held-out search took place.

## Screening

- pandas 64655 and 66524 passed the endpoint tests. Follow
  [grouping](defects/grouping.toml) and [NUL](defects/nul.toml) for
  primary sources. [Backport 65397](https://github.com/pandas-dev/pandas/pull/65397)
  links the grouping fix to the 3.0 series. The NUL example belongs to
  the known control family. Both cases use NumPy 2.3.5 and PyArrow 19.0.1.
  The fixed endpoint for grouping is the affected endpoint for NUL.
- [Overflow](defects/overflow.toml) combines zero and preserved text on
  the affected release. The oracle reports mixed evidence as unresolved.
  Keep the public example intact. Issues 63167 and 63089 involve crashes
  and have no qualified independent transition in this collection.
- [71158](https://github.com/pandas-dev/pandas/issues/71158) has a
  [merged change](https://github.com/pandas-dev/pandas/pull/71179)
  with milestone 3.2. [72900](https://github.com/pandas-dev/pandas/issues/72900)
  was open. Neither transition was observed through 3.1.2.
- pandas 64426, 64395, 63599, 63373, 61978, 61838, 61825, 61813 and
  61783 concern documentation, performance or API changes. 62635
  requires a single-line embedding, and 61837 a warning callback.
- Polars 26024 duplicates open 22943. 25852 has an unmerged proposed fix.
  24419, 22816 and 22395 lack a qualified malformed quoting oracle.
  27389, 25666, 24414, 23157, 22531 and 22334 require additional reader
  options, schemas or remote files outside the current adapter contract.
  24400, 23626, 23380 and 22326 concern documentation or API semantics.
- DuckDB 21551 concerns stdin. 21000 has an unmerged proposal.
  19788 and 19267 require unsupported comments or encoding options.
  19106 lacks a verified linked release pair. Arrow 46853 led to a
  documentation change about inference.

The [verification file](verification.json) records all attempted endpoint
tests. This is a shortfall, with two verified pandas families and zero
verified for each other library. The protocol requires at least eight.
