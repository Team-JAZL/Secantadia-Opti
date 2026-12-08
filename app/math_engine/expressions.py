"""Interfaces only: compile once and reuse the callable for solves and samples.

Implementations must use a restricted mathematical grammar, enforce the policy
in numerical_guards, and raise ExpressionError rather than expose parser errors.
Evaluation accepts finite real x and returns a finite signed real value or raises
ExpressionDomainError. No Python eval or expression computation lives in the UI.
"""
from typing import Protocol


class RealFunction(Protocol):
    def __call__(self, x: float, /) -> float: ...


class CompiledExpression(RealFunction, Protocol):
    @property
    def source(self) -> str: ...


class ExpressionParser(Protocol):
    def parse(self, source: str, /) -> CompiledExpression: ...
