# Shared expression API: compile once, then reuse for solves and point samples.
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from .expression_ast import Node


class RealFunction(Protocol):
    # Evaluate a prepared function at a finite real input.
    def __call__(self, x: float, /) -> float: ...


class CompiledExpression(RealFunction, Protocol):

    # Return the unchanged source expression text.
    @property
    def source(self) -> str: ...

    # Return the canonical mathematical representation.
    @property
    def canonical(self) -> str: ...

    # Expose the validated immutable expression tree.
    @property
    def ast(self) -> "Node": ...


class ExpressionParser(Protocol):
    # Parse one complete expression using the restricted mathematical grammar.
    def parse(self, source: str, /) -> CompiledExpression: ...


# Compile source text through the shared restricted parser entry point.
def compile_expression(source: str) -> CompiledExpression:
    from .expression_parser import RestrictedExpressionParser

    return RestrictedExpressionParser().parse(source)
