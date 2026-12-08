# Compiled derivative values with original-domain and local rule checks.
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

    # Validate immutable result invariants after construction.
    def __post_init__(self) -> None:
        if type(self.kind) is not str or self.kind not in {"abs_nonzero", "sqrt_positive", "power_positive"}:
            raise UnsupportedDerivativeError("Unknown symbolic derivative restriction.")
        validate_ast(self.argument)

    # Enforce this symbolic rule restriction at the current input.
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


# Count expression nodes when enforcing the combined derivative budget.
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
    original: CompiledFunction
    formula: CompiledFunction
    restrictions: tuple[DerivativeRestriction, ...] = ()

    # Validate immutable result invariants after construction.
    def __post_init__(self) -> None:
        if type(self.original) is not CompiledFunction or type(self.formula) is not CompiledFunction:
            raise ExpressionSyntaxError("Derivatives require validated compiled function trees.")
        if type(self.restrictions) is not tuple:
            raise ExpressionSyntaxError("Derivative restrictions must be immutable.")
        validate_ast(self.original.ast)
        validate_ast(self.formula.ast)
        workload = _node_count(self.formula.ast)
        for restriction in self.restrictions:
            if type(restriction) is not DerivativeRestriction:
                raise ExpressionSyntaxError("Unsupported derivative restriction.")
            validate_ast(restriction.argument)
            workload += 1 + _node_count(restriction.argument)
            if workload > EXPRESSION_NODE_CEILING:
                raise ExpressionResourceError("The derivative formula and domain checks exceed the expression node policy.")

    # Return the unchanged source expression text.
    @property
    def source(self) -> str:
        return self.original.source

    # Return the canonical mathematical representation.
    @property
    def canonical(self) -> str:
        return self.formula.canonical

    # Expose the validated immutable expression tree.
    @property
    def ast(self) -> Node:
        return self.formula.ast

    # Evaluate the derivative with its original-domain and rule restrictions.
    def __call__(self, x: float, /) -> float:
        return self._evaluate_at(x, reject_underflow=False)

    # Distinguish an underflowed derivative from a genuine zero slope.
    def evaluate_for_solver(self, x: float, /) -> float:
        return self._evaluate_at(x, reject_underflow=True)

    # Evaluate the derivative while preserving original-domain and branch checks.
    def _evaluate_at(self, x: float, *, reject_underflow: bool) -> float:
        value = finite_real_input(x)
        original = self.original.evaluate_for_solver if reject_underflow else self.original
        formula = self.formula.evaluate_for_solver if reject_underflow else self.formula
        original(value)
        try:
            for restriction in self.restrictions:
                restriction.check(value, reject_underflow=reject_underflow)
            return formula(value)
        except ExpressionDomainError as error:
            raise DerivativeDomainError(f"The symbolic derivative is outside its finite real domain: {error.reason}") from error
