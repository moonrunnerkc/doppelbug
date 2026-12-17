# CSV pilot protocol

Can independent synthetic files reproduce parsing defects, and which probes
separate unrelated failures with the same symptom? Compare exact exhaustive
and adaptive decisions, observation counts, elapsed time and refusals on
development inputs. Among pairs sharing a symptom, count disagreements
and unavailable comparisons separately for each observed coordinate.
Record both family splits and merges.

## Enrollment

Use days 1 to 3 for a development search of at most 40 candidate reports,
160 API requests and 12 compute hours, including feasibility checks.
Search closed CSV reports and merged fixes in pandas, Polars, DuckDB and
Arrow. Prefer small transferable reproductions with available release pairs.
Every viewed family belongs to development, including Unicode separator
low-byte behavior, signed exponent separators and embedded NUL.
No pre-existing sealed set was present at initial setup.

Group duplicate reports, shared engine defects including pandas on Arrow,
linked fixes and variants by root cause before enrollment. Use the earliest
eligible primary report per cluster. Flag common dependencies and release
collisions. Require a public example, linked fix, locked released builds,
an independent relational predicate, a passing control and a distinct
unrelated failure. Reject missing wheels, setup failures, unsupported
options, timeouts and unverified or unembeddable transitions. Include
only CSV and delimited reads. Classify inference, separators, quoting,
encoding, nulls, numeric formats, datetime, chunk boundaries, headers
and other parsing defects. Exclude SQL, JSON, Excel and Parquet.

Target 8 to 12 verified development clusters. After locking the method,
an independent local collector may examine up to 240 new candidate
reports, 1200 API calls and 36 compute hours, ordered by repository
name in round-robin order and ascending issue number within repository.
Expose only aggregate availability. Skip seen clusters. Require 30 unseen
clusters, at least three libraries and at most 18 from one. Verify each
source and embedding before freezing, without running the matcher.
An insufficient cohort stays sealed. Never replace a case after matching.

Use seed 40191 for properties, 40192 for stand-ins, 40193 for both masks
and 40194 for disclosure. Embed the trigger in 200,000 business rows at
a seeded uniform position, keeping its dialect and header requirements.
Try original relative position only if necessary and record constraints.
Add canaries in headers and independent fields when compatible. Preserve
narrow schemas where extra fields affect parsing. Verify the same release
transition and controls. Schedule the first verified case per library for
a separate ten-million-row stress run.

## Measurement

Use the Apple M5 Max, 64 GiB, macOS 27.2.1 arm64 and CPython 3.12.13.
Use only the declared target and public engine choices with installed
dependencies in search. Keep scoring releases out of candidate selection.
Spend days 4 to 6 on generation, comparison and feasibility, days 7 to 9
on decisions, validation and locking. Use nested tiers 8, 12 and 16.
Target at least 8, 16 and 32 distinct discovery vectors respectively
per profile and report the number added at each doubling. Count classes
and entries separately. Evaluate at tier 8, even if diversity is low.
Allow 64 localization trials, 256 candidate checks, 32 minimization trials,
512 MiB per input batch and a sampled 4 GiB per worker. Watchdogs may
only abort. Report incomplete tiers as incomplete.

Use exact discovery, informative matching perturbations and at least five
disjoint validation probes for L2. Compare against seeded type masking,
layout-preserving alphanumeric substitution and the lowest index with the
same initial symptom. Masked files stay local. Seal decisions and exact
submissions before applying any oracle. Require the same independently
verified affected-to-fixed transition on submitted bytes and source for
all methods, plus L2 for Doppelbug. Test competing same-release predicates.
Report unresolved collisions separately. A wrong acceptance remains wrong.
Two release endpoints do not establish a first fixed release.

For disclosure use independent synthetic source families for train and
test, assigned by even and odd family index. Vary locales, ranges, shapes
and dimensions. Estimate corrected mutual information per attribute with
Miller-Madow entropy estimates for each marginal and joint distribution,
plus held-out frequency-classifier accuracy against the training majority.
Report sample size, family bootstrap intervals, sparsity and joint output
separately. Do not sum marginal information.

## One run and continuation

Days 10 to 12 are reserved for one offline run with a clean method lock,
verified private inventory and persistent atomic claim. Begin with empty
public cache and time public preparation separately. Warm timing begins
before reading the source and ends after report writing, including search,
reduction, validation and replay. Keep peaks and elapsed time out of reports.
Resume only unstarted work. Count interrupted work as unscorable and
never replay a measured case. Days 13 and 14 cover analysis and delivery.

Keep all 30 cases in the denominator, including refusals, timeouts and
infrastructure failures. Count confirmed correct, wrong and unresolved
acceptances separately. PASS requires a valid complete study, at least
15 confirmed correct, zero wrong, no unresolved acceptances, more correct
than each comparator and fewer wrong than symptom retrieval, demonstrated
offline operation throughout, zero escaped canaries and every warm attempt
within 120 seconds on the designated Mac. Ties fail strict comparisons.
Use FAIL for a measured miss, INCONCLUSIVE for missing evidence and INVALID
for compromised integrity. Report all criteria and uncertainty even for zero
observed errors.

## Exploratory disclosure sample

Before measuring disclosure use 8 source families with 2 generated
members apiece. This is a separate, small diagnostic experiment.
Use seed 40194 and one fixed pandas 3.0.2 C versus Python comparison.
Pair families by coarse shape (decimal, grouping, NUL or slash) and
use even family indices for training, odd for testing. Members vary in
length, width, numeric range and comma versus period marker. These
families can share trigger mechanisms. Generalization to unrelated
mechanisms cannot be inferred.

For each attribute compare the complete ID or absence, the original
file's complete discovery vector, the refusal or acceptance reason and
the whole report treated as one categorical outcome. The source fingerprint
is a hypothetical disclosure channel. Group identical reports by their
content digest locally. Use corrected entropy H = empirical entropy +
(k - 1) / (2 n ln 2), where k is occupied categories. Compute mutual
information as H(X) + H(Y) - H(X,Y). Do not clip finite-sample estimates.
Fit a separate majority label within each output category, breaking ties
by lower label. For unseen outputs predict the overall training majority.
Resample families within train and test separately for 500 bootstrap
replicates, reporting empirical 2.5 and 97.5 percentiles. These intervals
are descriptive given four families per split.
