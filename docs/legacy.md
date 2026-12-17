# Legacy experiment

The three files in [legacy](../legacy/doppelbug.py) are immutable.
The supplied Linux x86_64 reference used CPython 3.12.16. On an Apple M5
Max running macOS 27.2.1 arm64 and CPython 3.12.13, the demo and replay
match both golden files byte for byte with pandas 2.2.3 and NumPy 2.3.5.
See [the regression tests](../tests/test_legacy.py).

The script writes a single semicolon-delimited column with CRLF and
compares column zero from the C and Python readers. Its signature contains
both dtypes and Series.equals in each of five settings, in order.
These are defaults, thousands U+202F, decimal U+066B, decimal comma and
thousands comma. Hex IDs enumerate printable ASCII non-digits between
2 and 7, with suffixes empty, e+1, e-1 in that outer order.

| Synthetic source | Thousands U+202F | All settings |
| --- | --- | --- |
| Slash | 0x10 | 0x10 |
| Embedded NUL | 0x10 | NO MATCH |
| Signed exponent | NO DISAGREEMENT | 0x62 |
| Letter k | NO DISAGREEMENT | AMBIGUOUS (3 candidates) |
| Ordinary number | NO DISAGREEMENT | NO DISAGREEMENT |

The [demo output](../legacy/expected_demo_output.txt) shows how the
single setting merges slash and NUL. The second input has no literal
representation in the printable catalog. Letter k has three equivalent
entries. Neither multiplicity nor a unique ID identifies the cause.

| Hex members | Signature summary |
| --- | --- |
| Other 241 | object agreement throughout |
| 0D | Both float for decimal comma and int for thousands comma |
| 0F 64 B9 | C object against Python float at both decimals, float agreement elsewhere |
| 10 | C int against Python object at thousands U+202F |
| 1C 3C | float agreement throughout |
| 42 97 EC | C float against Python object at decimal U+066B |
| 62 | C float against Python object at both comma settings |
| 65 BA | C float against Python object at thousands U+202F |
| B7 | float agreement at both comma settings |

Unspecified settings have object agreement. The shorthand int and float
denotes int64 and float64. Five classes include a disagreement.
The slash and letter-k symptoms may reflect a single Unicode separator
defect. The experiment used prior issue knowledge. Exclude the catalog,
these families, the signed exponent and NUL control from held-out work.

The script can abort on exceptions. It conflates types and values,
compares different file sizes, and binds neither version nor configuration
in its index. The experiment supplies regression evidence only.

## Apple Silicon controls

All 255 signatures were unchanged after inserting each public cell into
the 10,000-row context. The C reader on 2.2.3 treated slash as a grouping
marker for U+202F and U+012F. With a real U+202F character it preserved
text while Python returned the grouped integer. For 2,7 with semicolon
delimiter and U+062C, the C reader returned 27 as thousands and 2.7 as
decimal. Letter k with decimal U+066B also produced 2.7 from 2k7.
Both readers rejected decimal="::" and accepted equal comma markers.
The legacy NUL prefix truncation disappears by 3.1.2.
See [development collection](../bench/COLLECTION.md) for release checks.
