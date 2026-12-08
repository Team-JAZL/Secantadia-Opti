# Full-coverage lexer and token-aware implicit multiplication.
from dataclasses import dataclass
import math
import re

from .errors import ExpressionResourceError, ExpressionSyntaxError
from .expression_normalization import NormalizedSource
from .expression_symbols import CONSTANT_NAMES, FUNCTION_NAMES
from .numerical_guards import EXPRESSION_TOKEN_CEILING


_NUMBER = re.compile(r"(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:[eE][+-]?[0-9]+)?")
_IDENTIFIER = re.compile(r"[A-Za-z_π][A-Za-z_0-9π]*")


@dataclass(frozen=True, slots=True)
class Token:
    kind: str
    text: str
    position: int


# Tokenize every input character and insert supported implicit products.
def tokenize(source: NormalizedSource) -> tuple[Token, ...]:
    tokens: list[Token] = []
    index = 0

    # Append a token while charging the fixed token budget.
    def append(token: Token) -> None:
        tokens.append(token)
        if len(tokens) > EXPRESSION_TOKEN_CEILING:
            raise ExpressionResourceError(
                f"Use at most {EXPRESSION_TOKEN_CEILING} tokens, including implicit multiplication."
            )

    while index < len(source.text):
        char = source.text[index]
        if char.isspace():
            index += 1
            continue
        position = source.positions[index]
        number = _NUMBER.match(source.text, index)
        identifier = _IDENTIFIER.match(source.text, index) if number is None else None
        if number:
            end = number.end()
            suffix = _IDENTIFIER.match(source.text, end)
            if end < len(source.text) and (source.text[end] == "." or (
                source.text[end] in "eE" and (suffix is None or suffix.group() != "exp")
            )):
                raise ExpressionSyntaxError("Enter a complete decimal or scientific number.", position=position)
            if not math.isfinite(float(number.group())):
                raise ExpressionSyntaxError("Number literals must be finite.", position=position)
            token = Token("number", number.group(), position)
            index = end
        elif identifier:
            name = identifier.group()
            if name not in FUNCTION_NAMES | CONSTANT_NAMES | {"x", "π"}:
                raise ExpressionSyntaxError(
                    f"Unsupported name '{name}'; use x, pi, e or a supported function.", position=position
                )
            token = Token("function" if name in FUNCTION_NAMES else "name", "pi" if name == "π" else name, position)
            index = identifier.end()
        elif char in "+-*/^()":
            token = Token(char, char, position)
            index += 1
        else:
            message = "Only a single leading f(x)= or y= label is supported." if char == "=" else f"Unexpected character '{char}'."
            raise ExpressionSyntaxError(message, position=position)

        if tokens:
            previous = tokens[-1]
            if previous.kind == "number" and token.kind == "number":
                raise ExpressionSyntaxError("Separate numbers with an operator; '2 3' is not multiplication.", position=position)
            if previous.kind in {"number", "name", ")"} and token.kind in {"number", "name", "function", "("}:
                append(Token("*", "*", position))
        append(token)
    tokens.append(Token("end", "", source.end_position))
    return tuple(tokens)
