# Use standard, finite JSON at the HTTP boundary in both directions.
from flask.json.provider import DefaultJSONProvider


# Reject nonstandard NaN and Infinity constants while decoding JSON.
def _reject_constant(value):
    raise ValueError(f"{value} is not a JSON number.")


class FiniteJSONProvider(DefaultJSONProvider):
    # Serialize JSON only when all numeric values are finite.
    def dumps(self, obj, **kwargs):
        kwargs["allow_nan"] = False
        return super().dumps(obj, **kwargs)

    # Decode JSON while rejecting nonstandard numeric constants.
    def loads(self, value, **kwargs):
        kwargs["parse_constant"] = _reject_constant
        return super().loads(value, **kwargs)
