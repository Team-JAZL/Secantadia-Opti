"""Small bounded AST constructors used only by the symbolic compiler.

Neutral/zero factors are reduced for readable output and polynomial values at
zero. The derivative evaluator retains the original domain and rule guards,
so these reductions cannot make a forbidden input valid.
"""
from .expression_ast import Binary, Call, Node, Number, Unary, validate_ast


ZERO = Number(0.0)
ONE = Number(1.0)


def is_number(node: Node, value: float) -> bool:
    return isinstance(node, Number) and node.value == value


def bounded(node: Node) -> Node:
    # Check intermediate trees as well as the final output to prevent growth
    # before validation, even when later simplification would discard a term.
    validate_ast(node)
    return node


def negate(node: Node) -> Node:
    if isinstance(node, Number):
        return Number(-node.value)
    if isinstance(node, Unary) and node.operator == "-":
        return node.operand
    return bounded(Unary("-", node))


def add(left: Node, right: Node) -> Node:
    if is_number(left, 0):
        return right
    if is_number(right, 0):
        return left
    return bounded(Binary("+", left, right))


def subtract(left: Node, right: Node) -> Node:
    if is_number(right, 0):
        return left
    if is_number(left, 0):
        return negate(right)
    return bounded(Binary("-", left, right))


def multiply(left: Node, right: Node) -> Node:
    if is_number(left, 0) or is_number(right, 0):
        return ZERO
    if is_number(left, 1):
        return right
    if is_number(right, 1):
        return left
    return bounded(Binary("*", left, right))


def divide(left: Node, right: Node) -> Node:
    if is_number(left, 0):
        return ZERO
    if is_number(right, 1):
        return left
    return bounded(Binary("/", left, right))


def power(base: Node, exponent: Node) -> Node:
    if is_number(exponent, 0):
        return ONE
    if is_number(exponent, 1):
        return base
    return bounded(Binary("^", base, exponent))


def call(name: str, argument: Node) -> Node:
    return bounded(Call(name, argument))
