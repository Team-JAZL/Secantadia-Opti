"""Shared expression API: compile once, then reuse for solves and point samples.

The compiler uses a restricted grammar and structured expression errors. Its
callable accepts finite real x and returns a finite signed real value or raises
ExpressionDomainError. Importing solver protocols does not initialize a parser.
"""
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from .expression_ast import Node


class RealFunction(Protocol):
    def __call__(self, x: float, /) -> float: ...


class CompiledExpression(RealFunction, Protocol):
    """Raw source, canonical notation and validated immutable tree stay separate."""

    @property
    def source(self) -> str: ...

    @property
    def canonical(self) -> str: ...

    @property
    def ast(self) -> "Node": ...


class ExpressionParser(Protocol):
    def parse(self, source: str, /) -> CompiledExpression: ...


def compile_expression(source: str) -> CompiledExpression:
    # Keep the foundation contracts independent of compiler initialization:
    # numerical_guards also uses solver contracts that refer to RealFunction.
    from .expression_parser import RestrictedExpressionParser

    return RestrictedExpressionParser().parse(source)
