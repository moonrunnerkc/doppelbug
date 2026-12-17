from bench.disclosure import entropy, estimates, intervals, population


def test_disclosure_estimates():
    pairs = [(0, "x"), (1, "y")] * 8
    bits, accuracy, baseline = estimates(pairs, pairs)
    assert 1 < bits < 1.1 and accuracy == 1 and baseline == 0.5
    assert entropy([1] * 4) == 0
    plain = [(0, 1), (1, 1)] * 4
    assert estimates(plain, plain) == (0, 0.5, 0.5)
    independent = intervals([plain] * 8, 100)
    assert independent["bits"] == [0, 0, 0]


def test_population():
    samples = [population(i, j) for i in range(8) for j in range(2)]
    assert len({registry for _, registry, _ in samples}) == 16
    for source, tokens, _ in samples:
        assert all(t in source for t in tokens)
    assert all(
        len({attrs[name] for _, _, attrs in samples}) > 1 for name in samples[0][2]
    )


def test_both_numeric_locales(tmp_path):
    from bench.development import write_case
    from doppelbug.case import load

    for thousands, decimal in ((",", "."), (".", ",")):
        directory = tmp_path / ("comma" if thousands == "," else "period")
        directory.mkdir()
        settings = {"sep": ";", "thousands": thousands, "decimal": decimal}
        op, _ = load(
            write_case(
                directory,
                {"affected": "pandas302", "kwargs": settings},
                population(0, 0)[0],
            )
        )
        assert dict(op.settings) == settings
