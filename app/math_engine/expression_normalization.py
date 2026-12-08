"""Small, explicit notation conversions with positions in the original input."""
from dataclasses import dataclass
import re

from .errors import ExpressionResourceError, ExpressionSyntaxError
from .numerical_guards import EXPRESSION_LENGTH_CEILING


_PREFIX = re.compile(r"(?:f\s*\(\s*x\s*\)|y)\s*=")
_OPERATORS = {"−": "-", "×": "*", "·": "*", "÷": "/"}
_SUPER_DIGITS = dict(zip("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789"))
_SUPER_SIGNS = {"⁺": "+", "⁻": "-"}


@dataclass(frozen=True, slots=True)
class NormalizedSource:
    text: str
    positions: tuple[int, ...]
    end_position: int


def normalize_source(source: str) -> NormalizedSource:
    """Normalize supported characters only; never fold case or join whitespace.

    A contiguous superscript run is one integer exponent, with an optional
    leading sign. Generated characters retain their original source offset.
    """
    if not isinstance(source, str):
        raise ExpressionSyntaxError("Enter the function as text.")
    if len(source) > EXPRESSION_LENGTH_CEILING:
        raise ExpressionResourceError(
            f"Use at most {EXPRESSION_LENGTH_CEILING} characters in the function."
        )
    start = len(source) - len(source.lstrip())
    end = len(source.rstrip())
    prefix = _PREFIX.match(source, start)
    if prefix:
        start = prefix.end()
    text: list[str] = []
    positions: list[int] = []
    index = start
    while index < end:
        char = source[index]
        if char in _SUPER_DIGITS or char in _SUPER_SIGNS:
            run_start = index
            exponent = ""
            if char in _SUPER_SIGNS:
                exponent = _SUPER_SIGNS[char]
                index += 1
            digit_start = index
            while index < end and source[index] in _SUPER_DIGITS:
                exponent += _SUPER_DIGITS[source[index]]
                index += 1
            if index == digit_start or (index < end and source[index] in _SUPER_SIGNS):
                raise ExpressionSyntaxError(
                    "Use superscript digits with at most one leading sign.", position=run_start
                )
            replacement = f"^({exponent})"
            text.extend(replacement)
            positions.extend([run_start] * len(replacement))
            continue
        text.append(_OPERATORS.get(char, char))
        positions.append(index)
        index += 1
    if not "".join(text).strip():
        raise ExpressionSyntaxError("Enter a function of x.", position=start)
    return NormalizedSource("".join(text), tuple(positions), end)
