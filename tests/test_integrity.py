import pytest

from bench.integrity import claim, commitment, evaluate
from doppelbug.export import Rejected


def test_commitment_includes_paths_and_rejects_links(tmp_path):
    with pytest.raises(Rejected):
        commitment(tmp_path)
    item = tmp_path / "one"
    item.write_bytes(b"synthetic")
    original = commitment(tmp_path)
    item.write_bytes(b"changed")
    assert commitment(tmp_path) != original
    item.write_bytes(b"synthetic")
    second = tmp_path / "two"
    second.write_bytes(b"other")
    assert commitment(tmp_path) != original
    second.unlink()
    assert commitment(tmp_path) == original
    item.rename(second)
    assert commitment(tmp_path) != original
    item.symlink_to(second)
    with pytest.raises(Rejected):
        commitment(tmp_path)


def test_irreversible_claim_and_recovery(tmp_path):
    ledger = tmp_path / "runs"
    ledger.mkdir(mode=0o700)
    key = ("1" * 64, "2" * 64)
    attempts = []

    def submit(index):
        attempts.append(index)
        return bytes([index])

    def judge(index, submission):
        if index == 1:
            raise InterruptedError
        return b"correct" if submission == bytes([index]) else b"wrong"

    with claim(ledger, *key) as run:
        with pytest.raises(BlockingIOError), claim(ledger, *key, resume=True):
            pytest.fail("concurrent claim")
        with pytest.raises(InterruptedError):
            evaluate(run, 3, submit, judge)
    assert attempts == [0, 1]
    with pytest.raises(FileExistsError), claim(ledger, *key):
        pytest.fail("duplicate claim")
    with claim(ledger, *key, resume=True) as run:
        assert evaluate(run, 3, submit, judge) == (2, 1)
        assert (run / "1" / "scoring").is_file()
        assert not (run / "1" / "complete").exists()
        assert (run / "2" / "verdict").read_bytes() == b"correct"
    assert attempts == [0, 1, 2]


def test_changed_submission_or_case_count_blocks_resume(tmp_path):
    key = ("3" * 64, "4" * 64)
    tmp_path.chmod(0o700)
    with claim(tmp_path, *key) as run:

        def judge(index, submission):
            return b"correct"

        assert evaluate(run, 1, bytes, judge) == (1, 0)
        with pytest.raises(Rejected):
            evaluate(run, 2, bytes, judge)
        (run / "0" / "submission").write_bytes(b"changed")
        with pytest.raises(Rejected):
            evaluate(run, 1, bytes, judge)
