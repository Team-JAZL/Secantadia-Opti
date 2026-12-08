"""Compile d/dx from the existing restricted AST, without a second parser.

All approved functions have exact rules. General/fractional powers use their
positive-base real branch. abs at zero is conservative, except for arguments
proven nonnegative by the small structural proof below. No limit calculation,
cancellation, or finite-difference approximation is attempted.
"""
from .derivative_ast import (
    ONE, ZERO, add, call, divide, multiply, negate, power, subtract,
)
from .derivative_evaluation import CompiledDerivative, DerivativeRestriction, RestrictionKind
from .errors import ExpressionDomainError, UnsupportedDerivativeError
from .expression_ast import Binary, Call, Name, Node, Number, Unary
from .expression_evaluation import CompiledFunction, _evaluate
from .expressions import CompiledExpression


def _constant(node: Node) -> bool:
    if isinstance(node, Number):
        return True
    if isinstance(node, Name):
        return node.name != "x"
    if isinstance(node, Unary):
        return _constant(node.operand)
    if isinstance(node, Binary):
        return _constant(node.left) and _constant(node.right)
    return _constant(node.argument)


def _constant_value(node: Node) -> float | None:
    if _constant(node):
        try:
            return _evaluate(node, 0.0)
        except ExpressionDomainError:
            # Keep invalid constants as per-point errors from the original
            # expression; compilation itself does not decide its domain.
            pass
    return None


def _nonnegative(node: Node) -> bool:
    constant = _constant_value(node)
    if constant is not None:
        return constant >= 0
    if isinstance(node, Call):
        return node.name in {"abs", "sqrt", "exp"}
    if isinstance(node, Unary) and node.operator == "+":
        return _nonnegative(node.operand)
    if isinstance(node, Binary):
        if node.operator == "^":
            exponent = _constant_value(node.right)
            return exponent is not None and exponent >= 0 and exponent % 2 == 0
        if node.operator == "+":
            return _nonnegative(node.left) and _nonnegative(node.right)
        if node.operator == "*":
            return node.left == node.right or (_nonnegative(node.left) and _nonnegative(node.right))
    return False


class _Compiler:
    def __init__(self) -> None:
        self.restrictions: list[DerivativeRestriction] = []

    def require(self, kind: RestrictionKind, argument: Node) -> None:
        restriction = DerivativeRestriction(kind, argument)
        if restriction not in self.restrictions:
            self.restrictions.append(restriction)

    def check_power_domains(self, node: Node) -> None:
        """Preserve branch restrictions even inside discarded zero factors.

        For example, 0*((-2)^x) is only evaluable at isolated integer x;
        reducing its derivative to zero cannot establish a real derivative.
        """
        if isinstance(node, Binary):
            if node.operator == "^" and not _constant(node):
                exponent = _constant_value(node.right)
                base = _constant_value(node.left)
                if (exponent is None and base not in (0, 1)) or (exponent is not None and not exponent.is_integer()):
                    self.require("power_positive", node.left)
            self.check_power_domains(node.left)
            self.check_power_domains(node.right)
        elif isinstance(node, Unary):
            self.check_power_domains(node.operand)
        elif isinstance(node, Call):
            self.check_power_domains(node.argument)

    def differentiate(self, node: Node) -> Node:
        if _constant(node):
            return ZERO
        if isinstance(node, Name):
            return ONE
        if isinstance(node, Unary):
            derivative = self.differentiate(node.operand)
            return negate(derivative) if node.operator == "-" else derivative
        if isinstance(node, Binary):
            u, v = node.left, node.right
            if node.operator == "^":
                return self.power_rule(u, v)
            du, dv = self.differentiate(u), self.differentiate(v)
            if node.operator == "+":
                return add(du, dv)
            if node.operator == "-":
                return subtract(du, dv)
            if node.operator == "*":
                return add(multiply(du, v), multiply(u, dv))
            if node.operator == "/":
                return divide(subtract(multiply(du, v), multiply(u, dv)), power(v, Number(2.0)))
        if isinstance(node, Call):
            return self.chain_rule(node)
        raise UnsupportedDerivativeError("No symbolic derivative rule exists for this expression node.")

    def power_rule(self, u: Node, v: Node) -> Node:
        exponent = _constant_value(v)
        if exponent is not None:
            if exponent == 0:
                return ZERO
            if exponent == 1:
                return self.differentiate(u)
            if not exponent.is_integer():
                self.require("power_positive", u)
            return multiply(multiply(Number(exponent), power(u, Number(exponent - 1))), self.differentiate(u))
        base = _constant_value(u)
        # 0^v is locally constant wherever the original expression is valid;
        # 1^v is constant even if v itself has a nondifferentiable point.
        if base in (0, 1):
            return ZERO
        self.require("power_positive", u)
        dv = self.differentiate(v)
        if base is not None:
            return multiply(multiply(power(u, v), call("ln", u)), dv)
        du = self.differentiate(u)
        return multiply(power(u, v), add(multiply(dv, call("ln", u)), divide(multiply(v, du), u)))

    def chain_rule(self, node: Call) -> Node:
        u = node.argument
        du = self.differentiate(u)
        if node.name == "sin":
            return multiply(call("cos", u), du)
        if node.name == "cos":
            return multiply(negate(call("sin", u)), du)
        if node.name == "tan":
            return divide(du, power(call("cos", u), Number(2.0)))
        if node.name == "exp":
            return multiply(call("exp", u), du)
        if node.name == "ln":
            return divide(du, u)
        if node.name == "log":
            return divide(du, multiply(u, call("ln", Number(10.0))))
        if node.name == "sqrt":
            self.require("sqrt_positive", u)
            return divide(du, multiply(Number(2.0), call("sqrt", u)))
        if node.name == "abs":
            if _nonnegative(u):
                return du
            self.require("abs_nonzero", u)
            return multiply(divide(u, call("abs", u)), du)
        raise UnsupportedDerivativeError(f"No symbolic derivative rule exists for {node.name}.")


def compile_derivative(expression: CompiledExpression) -> CompiledDerivative:
    """Validate and snapshot the supplied AST, then build one reusable formula."""
    original = CompiledFunction(expression.source, expression.ast)
    compiler = _Compiler()
    compiler.check_power_domains(original.ast)
    ast = compiler.differentiate(original.ast)
    formula = CompiledFunction(expression.source, ast)
    return CompiledDerivative(original, formula, tuple(compiler.restrictions))


class SymbolicDifferentiator:
    """Implementation of the foundation's Differentiator protocol."""
    def differentiate(self, expression: CompiledExpression, /) -> CompiledDerivative:
        return compile_derivative(expression)
