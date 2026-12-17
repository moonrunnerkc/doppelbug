# Related work

Sources checked on 2026-12-17. These comparisons concern the problem
and method. They do not imply comparable measurements or priority.

[Castro, Costa and Martin, ASPLOS 2008](https://www.microsoft.com/en-us/research/publication/better-bug-reporting-with-better-privacy/)
construct alternative input values constrained to follow the failing
execution path. They also estimate information revealed by a report.
Doppelbug compares observable reader behavior over a finite public catalog.
It does not trace paths, and an L2 report cannot certify path equivalence.

[DBReduce](https://pypi.org/project/dbreduce/) reduces PostgreSQL data under
a user-supplied failure test while respecting relationships between tables.
Doppelbug also tests a proposed reduction before keeping it. Its local
CSV slice stays private. Only a separately generated entry can supply
bytes for a report.

[Damian Mateusz Hrabaszcz, Aalborg University, 2026](https://projekter.aau.dk/applying-differential-privacy-to-dbms-bug-reporting-a-reproducibility-retention-study-with-synthetic-7556dec1.html)
studied whether differentially private relational synthesis preserves
two MySQL optimizer defects. The university catalog abstract describes
schema-constrained adaptation and privacy budget comparisons. Doppelbug
searches a fixed input space without learning the source distribution.
Selection can still reveal source attributes. No differential privacy
budget applies.

[Zhang and colleagues, ReProAgent](https://arxiv.org/abs/2607.09123)
describe an agent pipeline for turning issue reports into executable
tests. Doppelbug starts from an executable CSV operation. The grammar,
selector and decision rules are deterministic. The independent endpoint
test supplies the development verdict.
