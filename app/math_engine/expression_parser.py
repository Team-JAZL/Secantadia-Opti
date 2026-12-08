"""Bounded recursive-descent parser for the single-variable mathematical grammar."""
from .errors import ExpressionResourceError, ExpressionSyntaxError
from .expression_ast import Binary, Call, Name, Node, Number, Unary
from .expression_evaluation import CompiledFunction
from .expression_normalization import normalize_source
from .expression_tokens import Token, tokenize
from .numerical_guards import EXPRESSION_DEPTH_CEILING


class _Parser:
    def __init__(self, tokens: tuple[Token, ...]):
        self.tokens = tokens
        self.index = 0
        self.has_underflowed_literal = False

    @property
    def current(self) -> Token:
        return self.tokens[self.index]

    def take(self) -> Token:
        token = self.current
        self.index += 1
        return token

    def expect_close(self) -> None:
        if self.current.kind != ")":
            raise ExpressionSyntaxError("Expected ')' to close the expression or single-argument function.", position=self.current.position)
        self.take()

    def parse(self) -> Node:
        root = self.sum(0)
        if self.current.kind != "end":
            raise ExpressionSyntaxError("Unexpected trailing token; check operators and parentheses.", position=self.current.position)
        return root

    def sum(self, depth: int) -> Node:
        node = self.product(depth)
        while self.current.kind in {"+", "-"}:
            operator = self.take().kind
            node = Binary(operator, node, self.product(depth))
        return node

    def product(self, depth: int) -> Node:
        node = self.unary(depth)
        while self.current.kind in {"*", "/"}:
            operator = self.take().kind
            node = Binary(operator, node, self.unary(depth))
        return node

    def unary(self, depth: int) -> Node:
        if depth >= EXPRESSION_DEPTH_CEILING:
            raise ExpressionResourceError(f"Reduce nesting, signs or powers to fewer than {EXPRESSION_DEPTH_CEILING} levels.")
        if self.current.kind in {"+", "-"}:
            return Unary(self.take().kind, self.unary(depth + 1))
        return self.power(depth)

    def power(self, depth: int) -> Node:
        node = self.primary(depth)
        if self.current.kind == "^":
            self.take()
            # Unary on the right permits signed exponents; recursive powers
            # associate to the right, and bind tighter than unary on the left.
            node = Binary("^", node, self.unary(depth + 1))
        return node

    def primary(self, depth: int) -> Node:
        token = self.current
        if token.kind == "number":
            self.take()
            value = float(token.text)
            significand = token.text.lower().split("e", 1)[0]
            if value == 0 and any(char in "123456789" for char in significand):
                self.has_underflowed_literal = True
            return Number(value)
        if token.kind == "name":
            self.take()
            return Name(token.text)
        if token.kind == "function":
            self.take()
            if self.current.kind != "(":
                raise ExpressionSyntaxError(f"Use parentheses and one argument: {token.text}(x).", position=token.position)
            self.take()
            argument = self.sum(depth + 1)
            self.expect_close()
            return Call(token.text, argument)
        if token.kind == "(":
            self.take()
            node = self.sum(depth + 1)
            self.expect_close()
            return node
        raise ExpressionSyntaxError("Expected a number, x, constant, function or parenthesized expression.", position=token.position)


class RestrictedExpressionParser:
    """Stateless implementation of expressions.ExpressionParser; reusable safely."""

    def parse(self, source: str, /) -> CompiledFunction:
        tokens = tokenize(normalize_source(source))
        parser = _Parser(tokens)
        ast = parser.parse()
        return CompiledFunction(source, ast, has_underflowed_literal=parser.has_underflowed_literal)
