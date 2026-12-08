# Immutable mathematical nodes, recursive validation and canonical rendering.
from dataclasses import dataclass
from math import isfinite
from typing import Union

from .errors import ExpressionResourceError, ExpressionSyntaxError
from .expression_symbols import CONSTANT_NAMES, FUNCTION_NAMES
from .numerical_guards import EXPRESSION_DEPTH_CEILING, EXPRESSION_NODE_CEILING


@dataclass(frozen=True, slots=True)
class Number:
    value: float


@dataclass(frozen=True, slots=True)
class Name:
    name: str


@dataclass(frozen=True, slots=True)
class Unary:
    operator: str
    operand: "Node"


@dataclass(frozen=True, slots=True)
class Binary:
    operator: str
    left: "Node"
    right: "Node"


@dataclass(frozen=True, slots=True)
class Call:
    name: str
    argument: "Node"


Node = Union[Number, Name, Unary, Binary, Call]


# Check every node before evaluation; no simplification removes domain holes.
def validate_ast(root: Node) -> None:
    count = 0

    # Validate this node and recursively enforce the AST workload policy.
    def visit(node: Node, depth: int) -> None:
        nonlocal count
        count += 1
        if count > EXPRESSION_NODE_CEILING:
            raise ExpressionResourceError(f"Use at most {EXPRESSION_NODE_CEILING} expression nodes.")
        if depth > EXPRESSION_DEPTH_CEILING:
            raise ExpressionResourceError(f"Reduce the expression depth to at most {EXPRESSION_DEPTH_CEILING}.")
        kind = type(node)
        if kind is Number:
            if type(node.value) is not float or not isfinite(node.value):
                raise ExpressionSyntaxError("Number nodes must contain finite real literals.")
        elif kind is Name and type(node.name) is str and node.name in CONSTANT_NAMES | {"x"}:
            pass
        elif kind is Unary and type(node.operator) is str and node.operator in {"+", "-"}:
            visit(node.operand, depth + 1)
        elif kind is Binary and type(node.operator) is str and node.operator in {"+", "-", "*", "/", "^"}:
            visit(node.left, depth + 1)
            visit(node.right, depth + 1)
        elif kind is Call and type(node.name) is str and node.name in FUNCTION_NAMES:
            visit(node.argument, depth + 1)
        else:
            raise ExpressionSyntaxError("Unsupported expression node, name or operator.")

    visit(root, 1)


# Render a validated tree with explicit products and unambiguous grouping.
def render_canonical(node: Node) -> str:
    if isinstance(node, Number):
        text = repr(node.value).removesuffix(".0")
        return f"({text})" if text.startswith("-") else text
    if isinstance(node, Name):
        return node.name
    if isinstance(node, Unary):
        return f"({node.operator}{render_canonical(node.operand)})"
    if isinstance(node, Binary):
        return f"({render_canonical(node.left)}{node.operator}{render_canonical(node.right)})"
    if isinstance(node, Call):
        return f"{node.name}({render_canonical(node.argument)})"
    raise ExpressionSyntaxError("Cannot render an unsupported expression node.")
