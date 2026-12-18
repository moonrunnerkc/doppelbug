# Same symptoms, different CSV defects

Prospective development protocol, 2026-12-17 Mountain time. This is Study 2.
The [pilot](pilot.md), its unseen population, locks and budgets stay separate.
The [two earlier runs](results.md) cover the same two pandas families.
Both matched layout masking and first-symptom lookup under different settings.
A small 3.0.2 control with semicolons and comma grouping gave mask 20 for
both. Strings, header removal and U+202F grouping separated those examples.
This knowledge predates selection. No methods have been measured here yet.

Can full Doppelbug solve more matched pairs than a catalog-selected extra
experiment without more confirmed wrong submissions? A unit is a disjoint
pair of independent public defect families. Target 8 to 12 verified families
and 4 to 6 pairs. These are resource choices without a power calculation.

## Collection and exposure

On December 17 start with [prior screening](../bench/COLLECTION.md),
including exclusions. Retain unresolved labels and exclusions absent new
qualifying evidence. Then use GitHub search/issues, repositories in order
pandas-dev/pandas, pola-rs/polars, duckdb/duckdb, apache/arrow. Use

```
repo:OWNER/REPO is:issue is:closed linked:pr csv in:title created:2024-01-01..2026-05-01 -security -CVE
```

Use created descending, 15 per page, one page per repository each round,
then next pages in that order. Use returned order within timestamp ties
and record IDs. Include read, parse, inference, quote, escape, encoding,
header, null and numeric reports regardless of API spelling. Take the
first closing PR by number from GitHub closing references where available,
otherwise the first explicitly linked merged fix by number from the timeline.
Check linked fixes after each page round, in source order. Count every
returned search hit including duplicates and each additional inspected
report or PR against 120. Metadata lookups on the same hit are requests,
not more reports. Shorten final pages by taking only remaining slots
(use single hits if necessary). Do not open more links once full.
Record duplicates by repository and number, then cluster across repositories
by shared fixes, engines and variants. Exclude all exposures and their
families permanently from independent collection. Never consult an inventory.

Stop screening at six disjoint pairs or the first of 120 additional reports,
600 collection requests and 12 active hours including offline qualification.
Count unsuccessful requests. Use elapsed time as a conservative upper
bound. Reserve six separate offline hours for measurement and scoring.
No security investigations, issue code execution, target source, patches,
traces, external inference or model labels. Only reproducible predicates
and released binaries establish labels.

## Eligibility before retrieval

Require a public self-contained case, a linked merged fix, locked released
affected and corrected wheels and a specific field or structural relation
with an unambiguous expected result. Exclude documentation, writers,
performance, unsupported operations, settings outside the existing case
vocabulary, external dependencies on files or services, ambiguous semantics,
missing release evidence and unsafe or unembeddable cases. Require the
declared observable (supported difference or parser symptom). A generic
exception or disagreement cannot certify a defect. Retain all dispositions
including verified singletons. No exclusion based on catalog coverage.

Require the original and fresh trigger and a seeded embedding to fail
and then pass the relation. Require an ordinary and unrelated control
outside it. Use the existing business generator, 200,000 rows, seed 40192,
same width, header, trigger span and position within each pair. Normalize
to a single fresh trigger row where possible. Use UTF-8 bytes, LF, default
CSV quoting. Preserve public fixtures separately. Recheck grouping and
numeric NUL prefix loss under pandas302 C against Python, read_csv, sep
semicolon and thousands comma, all other options default. Use the
[reviewed predicates](../bench/predicates/check.py), corrected pandas303
and pandas312 respectively. Keep mixed or indeterminate results unresolved.
If ineligible or unselected, retain the earlier discovery control separately.

Require identical installed affected profile, dependencies, operation,
engine, reference, effective settings, representation and full-source
symbol before localization. Each source must transition under its own
predicate and exclude the rival on both endpoints. Reject shared fixes
or uncertain independence. Construct edges before matching. Sort by
public family keys then profile, keep the lexicographically first maximum
disjoint edge set capped at six, using bounded enumeration. No replacements.
Report prior, mixed and entirely new pairs, and shared libraries and engines.

## Locked execution

Commit a manifest binding the clean source, protocol, scorer, locks,
profiles, catalog, probes, thresholds, cases and analysis before measuring.
Order pairs as above and shuffle members with Python Random(40201).
Use 40191 for properties, 40193 for masks and reserve 40194 for disclosure.
Reserve 40202 for paired resampling only. No resampling is planned.
Use a Mac network sandbox on the whole process tree. Keep each matcher
blind to labels, other inputs, corrected builds and scores. Run one
synthetic source at a time. No sharing of private observations.

Use grammar 1 tier 8 (256), 64 localization trials, at most 10 discovery
settings, 256 candidates, 32 reductions, 512 MiB batches, sampled 4 GiB
per worker, 60 s per worker read and 300 s per method. Time fresh public
preparation separately. Record warm elapsed milliseconds including source
read and report where applicable, Darwin wait4 peak bytes per method
(possibly including descendants), discovery coordinates and failures.
Keep elapsed time out of selection. Use the following order.

1. Production adaptive with all [existing gates](design.md), reduction,
   standalone check and replay.
2. Primary comparator. Before any extra source readings, save for each
   extra matrix coordinate the count of unordered pairs of distinct tier
   entries with the initial symptom and different comparable observations
   there. Choose the maximum, earliest matrix index on ties.
3. Each fixed extra coordinate in matrix order, including the selected one.
4. Lowest public index for initial symptom alone.
5. Existing type then layout mask. Neither is exportable.
6. Production exhaustive with the same gates.
7. All discovery coordinates without panel filtering or minimization.

For 2, 3 and 7 use production localization, recheck the initial symbol,
require exact equality on all requested coordinates, then shortest bytes
and lowest index. Submit unchanged. Unknown, crash and timeout give no
separation. Missing required evidence or no match prevents submission.
No baseline is a product acceptance. Compare 7 with 2 to isolate additional
information. A fixed winner selected in hindsight is exploratory.

## Scoring and decision

Write each decision once, including reason, level, replay status, costs
and local digest of exact final bytes. Close the entire cohort before
a separate scorer reads submissions. Verify digests again. Retain evidence
of interruptions and resume only unstarted work. No reruns for better
scores. Never publish masks or private hashes. Check original ID replay
separately from final payload scoring.

Use both predicates on their affected and respective corrected builds.
Only intended failure to correct with rival absent is correct. Rival alone
is wrong. Both absent is a miss. Both triggers, conflicts and indeterminate
relations are unresolved. Require L2 for production and credit L3 only
with the correct transition. Count refusals, unsupported settings,
timeouts, interruptions and infrastructure failures separately. Count
each input once. Unavailable scores are unknown. Audit examples and
independently reconstruct totals. Invalidate compromised comparisons.

A solved pair needs two confirmed correct submissions. Show both, only
adaptive, only primary comparator and neither, and (adaptive only minus
comparator only) / P over all enrolled pairs. Show complete cases,
leave-one-pair-out sensitivity and possible reversals under missing evidence.
For each method show wrong / 2P and wrong / submitted, including worst
case for unresolved or unscored submissions. Empty denominators are
undefined. Report collisions, separations and unavailable probes on
localized sources, losses by stage where known, and adaptive versus
exhaustive agreement. No population inference from selected clusters.

After validity checks, fewer than four pairs, fewer than two entirely new
pairs or decision-changing incompleteness means inconclusive. Otherwise
advance to independent replication design only for strictly more solved
pairs, no additional aggregate wrong submissions and an exclusive win
on an entirely new pair. Else simplify or revise. Report contrary
comparators. Date and explain deviations in the results.

## Query correction before screening, 2026-12-17

All four initial searches returned zero. Four pandas count-only checks
with both filters, only linked:pr, only the two negative terms and neither
gave 0, 45, 0 and 92. Remove the final two negative terms and exclude
security topics locally before review. Keep the rest of the query,
order and limits unchanged. No new hit was viewed before this amendment.
Count the eight REST queries and two prior issue page checks in usage.
