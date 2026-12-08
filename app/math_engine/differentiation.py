"""Derivative preparation belongs here; Newton owns its numerical recurrence."""
from typing import Protocol

from .expressions import CompiledExpression, RealFunction


class Differentiator(Protocol):
    def differentiate(self, expression: CompiledExpression, /) -> RealFunction:
        """Prepare once, raising structured expression errors on unsupported input.

        The returned derivative follows the same finite-real/domain contract as
        the original expression and must respect the shared workload policy.
        """
        ...
