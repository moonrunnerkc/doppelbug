# Limits of the current evidence

## Eligibility and scope

The [bounded search](../bench/COLLECTION.md) delivered two verified
pandas cases and an unresolved overflow example. Both verified cases
involve numeric prefix handling. Shared dependencies and identical broad
symptoms make them weak evidence for generalization. The NUL family was
known before development. No unseen cases have been inspected or scored.

Synthetic business rows preserve selected triggers but cannot represent
the range of confidential datasets. A different dialect, encoding,
size, order or combination of columns may erase a failure. CSV is the
only scope. SQL, Parquet, JSON and Excel are excluded.

## Comparisons and coverage

The end-to-end acceptance path currently compares pandas C and Python
readers on one installed release. The other isolated readers have smoke
coverage. PyArrow and the pandas PyArrow engine share implementation.
Cross-environment comparison of arbitrary cells is unavailable.
Only supported presets enter reports. Parser-only cases lack a standalone
validation path. Malformed files can yield insufficient evidence.
Localization preserves a declared symptom, which may lose the cause.
The two release endpoints establish a bracket. No Python fix-line
coverage has been measured.

The public byte manifests cover all three tiers. Larger tiers have no
complete parser or perturbation measurements. Accepted cases must execute
the full discovery matrix. An absent trigger, a collision, or a budget
limit can all prevent useful retrieval.

## Privacy and resources

Only synthetic fixtures have been tested. A clean scan does not prove
absence of disclosure. The selected ID, environment, refusal, trace and
minimized file can all convey information. No differential privacy claim
is supported. A trusted local checkout and installed libraries are
assumptions. The macOS network sandbox and worker controls do not form
a general containment boundary for malicious native code. Worker memory
enforcement is sampled. Abrupt supervisor termination can leave scratch
files behind. Other platforms have no verified isolation or timing.

No complete method lock, independently qualified sealed inventory,
one-run claim or frozen score exists. Development measurements must stay
separate from any later confirmatory evaluation.
