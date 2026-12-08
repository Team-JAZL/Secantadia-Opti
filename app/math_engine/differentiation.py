# Derivative preparation protocol; derivative.py supplies its implementation.
from typing import Protocol

from .expressions import CompiledExpression, RealFunction


class Differentiator(Protocol):
    # Prepare once, raising structured expression errors on unsupported input.
    def differentiate(self, expression: CompiledExpression, /) -> RealFunction:
        ...
