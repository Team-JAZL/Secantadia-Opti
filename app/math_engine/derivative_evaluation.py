"""Compiled derivative values with original-domain and local rule checks."""
from dataclasses import dataclass
from typing import Literal

from .errors import (
    DerivativeDomainError, ExpressionDomainError, ExpressionResourceError, ExpressionSyntaxError,
    NondifferentiableError, UnsupportedDerivativeError,
)
from .expression_ast import Binary, Call, Node, Unary, validate_ast
from .expression_evaluation import CompiledFunction, _evaluate
from .numerical_guards import EXPRESSION_NODE_CEILING, finite_real_input


RestrictionKind = Literal["abs_nonzero", "sqrt_positive", "power_positive"]


@dataclass(frozen=True, slots=True)
class DerivativeRestriction:
    kind: RestrictionKind
    argument: Node

    def __post_init__(self) -> None:
        if type(self.kind) is not str or self.kind not in {"abs_nonzero", "sqrt_positive", "power_positive"}:
            raise UnsupportedDerivativeError("Unknown symbolic derivative restriction.")
        validate_ast(self.argument)

    def check(self, x: float, *, reject_underflow: bool = False) -> None:
        value = _evaluate(self.argument, x, reject_underflow=reject_underflow)
        if self.kind == "abs_nonzero" and value == 0:
            raise NondifferentiableError(
                "abs has a zero argument; differentiability is not established by the supported symbolic proofs."
            )
        if self.kind == "sqrt_positive" and value <= 0:
            raise NondifferentiableError("sqrt has a zero argument; a finite two-sided derivative is not established.")
        if self.kind == "power_positive" and value <= 0:
            raise UnsupportedDerivativeError(
                "This power's symbolic derivative requires a positive base; the other real branch is unsupported."
            )


def _node_count(node: Node) -> int:
    if isinstance(node, Binary):
        return 1 + _node_count(node.left) + _node_count(node.right)
    if isinstance(node, Unary):
        return 1 + _node_count(node.operand)
    if isinstance(node, Call):
        return 1 + _node_count(node.argument)
    return 1


@dataclass(frozen=True, slots=True)
class CompiledDerivative:
    """Canonical formula is readable; evaluate this wrapper to retain its domain.

    Each evaluation checks the original expression, then rule restrictions,
    then the validated derivative AST. There is no numerical fallback.
    """
    original: CompiledFunction
    formula: CompiledFunction
    restrictions: tuple[DerivativeRestriction, ...] = ()

    def __post_init__(self) -> None:
        if type(self.original) is not CompiledFunction or type(self.formula) is not CompiledFunction:
            raise ExpressionSyntaxError("Derivatives require validated compiled function trees.")
        if type(self.restrictions) is not tuple:
            raise ExpressionSyntaxError("Derivative restrictions must be immutable.")
        validate_ast(self.original.ast)
        validate_ast(self.formula.ast)
        workload = _node_count(self.formula.ast)
        for restriction in self.restrictions:
            # Include repeated subtrees: each is actually evaluated separately.
            if type(restriction) is not DerivativeRestriction:
                raise ExpressionSyntaxError("Unsupported derivative restriction.")
            validate_ast(restriction.argument)
            workload += 1 + _node_count(restriction.argument)
            if workload > EXPRESSION_NODE_CEILING:
                raise ExpressionResourceError("The derivative formula and domain checks exceed the expression node policy.")

    @property
    def source(self) -> str:
        return self.original.source

    @property
    def canonical(self) -> str:
        return self.formula.canonical

    @property
    def ast(self) -> Node:
        return self.formula.ast

    def __call__(self, x: float, /) -> float:
        return self._evaluate_at(x, reject_underflow=False)

    def evaluate_for_solver(self, x: float, /) -> float:
        """Distinguish an underflowed derivative from a genuine zero slope."""
        return self._evaluate_at(x, reject_underflow=True)

    def _evaluate_at(self, x: float, *, reject_underflow: bool) -> float:
        value = finite_real_input(x)
        # Deliberately outside the derivative exception translation: an invalid
        # original function remains an expression-domain error, even if f'=0.
        original = self.original.evaluate_for_solver if reject_underflow else self.original
        formula = self.formula.evaluate_for_solver if reject_underflow else self.formula
        original(value)
        try:
            for restriction in self.restrictions:
                restriction.check(value, reject_underflow=reject_underflow)
            return formula(value)
        except ExpressionDomainError as error:
            raise DerivativeDomainError(f"The symbolic derivative is outside its finite real domain: {error.reason}") from error
