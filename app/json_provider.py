"""Use standard, finite JSON at the HTTP boundary in both directions."""
from flask.json.provider import DefaultJSONProvider


def _reject_constant(value):
    raise ValueError(f"{value} is not a JSON number.")


class FiniteJSONProvider(DefaultJSONProvider):
    def dumps(self, obj, **kwargs):
        kwargs["allow_nan"] = False
        return super().dumps(obj, **kwargs)

    def loads(self, value, **kwargs):
        kwargs["parse_constant"] = _reject_constant
        return super().loads(value, **kwargs)
