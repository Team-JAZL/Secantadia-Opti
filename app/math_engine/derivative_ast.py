# Small bounded AST constructors used only by the symbolic compiler.
from .expression_ast import Binary, Call, Node, Number, Unary, validate_ast


ZERO = Number(0.0)
ONE = Number(1.0)


# Recognize an AST numeric literal with the requested value.
def is_number(node: Node, value: float) -> bool:
    return isinstance(node, Number) and node.value == value


# Validate each constructed derivative subtree before further growth.
def bounded(node: Node) -> Node:
    validate_ast(node)
    return node


# Build a bounded negation while reducing literal and double negatives.
def negate(node: Node) -> Node:
    if isinstance(node, Number):
        return Number(-node.value)
    if isinstance(node, Unary) and node.operator == "-":
        return node.operand
    return bounded(Unary("-", node))


# Build a bounded sum and remove neutral zero operands.
def add(left: Node, right: Node) -> Node:
    if is_number(left, 0):
        return right
    if is_number(right, 0):
        return left
    return bounded(Binary("+", left, right))


# Build a bounded difference and remove a neutral zero operand.
def subtract(left: Node, right: Node) -> Node:
    if is_number(right, 0):
        return left
    if is_number(left, 0):
        return negate(right)
    return bounded(Binary("-", left, right))


# Build a bounded product with controlled neutral-factor reductions.
def multiply(left: Node, right: Node) -> Node:
    if is_number(left, 0) or is_number(right, 0):
        return ZERO
    if is_number(left, 1):
        return right
    if is_number(right, 1):
        return left
    return bounded(Binary("*", left, right))


# Build a bounded quotient with controlled literal reductions.
def divide(left: Node, right: Node) -> Node:
    if is_number(left, 0):
        return ZERO
    if is_number(right, 1):
        return left
    return bounded(Binary("/", left, right))


# Build a bounded power with the supported exponent reductions.
def power(base: Node, exponent: Node) -> Node:
    if is_number(exponent, 0):
        return ONE
    if is_number(exponent, 1):
        return base
    return bounded(Binary("^", base, exponent))


# Build a bounded call to an allowlisted mathematical function.
def call(name: str, argument: Node) -> Node:
    return bounded(Call(name, argument))
