"""Finite vocabulary for results crossing the worker boundary."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from enum import Enum


class Symbol(str, Enum):
    OK = "ok"
    PARSE = "parser"
    EMPTY = "empty"
    ENCODING = "encoding"
    VALUE = "value_error"
    OVERFLOW = "overflow"
    UNKNOWN = "unknown"
    TIMEOUT = "timeout"
    CRASH = "crash"


class Failure(str, Enum):
    CONFIG = "invalid_configuration"
    ENV = "environment_unavailable"
    WORKER = "infrastructure_failure"
    EXPORT = "export_rejected"
    REPLAY = "replay_mismatch"


class Rejected(Exception):
    def __init__(self, reason: Failure):
        self.reason = reason
        super().__init__(reason.value)


def canonical(value: object) -> bytes:
    return json.dumps(
        value, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode()


def digest(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


@dataclass(frozen=True)
class Profile:
    name: str
    descriptor: bytes

    @property
    def id(self) -> str:
        return digest(self.descriptor)


@dataclass(frozen=True)
class Observation:
    outcome: Symbol
    differences: int = 0
    signal: int = 0

    @classmethod
    def decode(cls, record: object) -> Observation:
        if isinstance(record, list) and len(record) == 2 and type(record[1]) is int:
            for outcome in Symbol:
                if outcome in (Symbol.CRASH, Symbol.TIMEOUT):
                    continue
                if record[0] == outcome.value and 0 <= record[1] < (
                    32 if outcome == Symbol.OK else 1
                ):
                    return cls(outcome, record[1])
        raise Rejected(Failure.WORKER)


class Verdict(str, Enum):
    FAIL = "failure"
    PASS = "correct"
    ABSENT = "not_applicable"
    OTHER = "unresolved"


@dataclass(frozen=True)
class Operation:
    profile: str
    engine: str
    reference: str
    settings: tuple[tuple[str, str], ...]
    symptom: Observation


class Reason(str, Enum):
    ACCEPT = "accepted"
    NO_FAILURE = "no_failure_observed"
    MISS = "no_candidate"
    AMBIGUOUS = "ambiguous"
    VALIDATION = "validation_disagreed"
    INSUFFICIENT = "insufficient_evidence"
    BUDGET = "budget_exhausted"
    REPLAY = "replay_mismatch"


@dataclass(frozen=True)
class Decision:
    reason: Reason
    level: int | None
    count: int = 0
    index: int | None = None
