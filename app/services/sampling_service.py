# Bounded viewport sampling of the shared compiler's genuine function values.
from dataclasses import dataclass
from math import isfinite

from app.math_engine.errors import ExpressionDomainError
from app.math_engine.numerical_guards import SAMPLING_POINT_CEILING, finite_real_input
from app.services.expression_service import evaluate_expression, prepare_expression


BASE_INTERVALS = 400
MAX_REFINEMENT_DEPTH = 4
VIEWPORT_FIELDS = ("xMin", "xMax", "yMin", "yMax")


class SamplingRequestError(ValueError):
    code = "invalid_sampling_request"

    # Initialize the instance and its validated dependencies.
    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True)
class SampleRequest:
    expression: str
    x_min: float
    x_max: float
    y_min: float
    y_max: float


# Validate expression text and ordered finite viewport bounds.
def parse_sample_request(payload: object) -> SampleRequest:
    if not isinstance(payload, dict) or payload.keys() - {"expression", "viewport"}:
        raise SamplingRequestError("Supply only expression and viewport in a JSON object.")
    source = payload.get("expression")
    if not isinstance(source, str) or not source.strip():
        raise SamplingRequestError("Enter a function to plot.")
    viewport = payload.get("viewport")
    if not isinstance(viewport, dict) or set(viewport) != set(VIEWPORT_FIELDS):
        raise SamplingRequestError("Supply xMin, xMax, yMin and yMax viewport bounds.")
    bounds = []
    for key in VIEWPORT_FIELDS:
        raw = viewport[key]
        try:
            value = finite_real_input(raw, label="Viewport bounds")
        except ExpressionDomainError as error:
            raise SamplingRequestError(error.reason) from error
        bounds.append(value)
    for lower, upper in (bounds[:2], bounds[2:]):
        if upper <= lower or not isfinite(upper - lower):
            raise SamplingRequestError("Viewport bounds must be ordered with finite positive spans.")
    return SampleRequest(source, *bounds)


# Sample a bounded viewport with refinement and explicit domain gaps.
def sample_viewport(request: SampleRequest) -> dict:
    expression = prepare_expression(request.expression)
    values: dict[float, dict | None] = {}

    # Evaluate this value through the checked finite real path.
    def evaluate(x):
        if x not in values:
            if len(values) >= SAMPLING_POINT_CEILING:
                return None
            try:
                values[x] = {"x": x, "y": evaluate_expression(expression, x)}
            except ExpressionDomainError:
                values[x] = None
        return values[x]

    # Check the interval midpoint within the remaining sampling budget.
    def midpoint(a, b):
        return a + (b - a) / 2

    xs = {request.x_min, request.x_max}
    xs.update(request.x_min + (request.x_max - request.x_min) * (i / BASE_INTERVALS)
              for i in range(1, BASE_INTERVALS))
    if request.x_min < 0 < request.x_max:
        xs.add(0.0)
    xs = sorted(xs)
    for x in xs:
        evaluate(x)
    for a, b in zip(xs, xs[1:]):
        evaluate(midpoint(a, b))

    # Refine a sample interval or break the curve at suspected discontinuities.
    def segment(a, b, depth=0):
        left, right = evaluate(a), evaluate(b)
        m = midpoint(a, b)
        middle = evaluate(m)
        if left is None or middle is None or right is None:
            return [left, middle, right]
        if m == a or m == b:
            return [left, right]
        ya, ym, yb = left["y"], middle["y"], right["y"]
        scale = max(abs(ya), abs(ym), abs(yb), 1e-300)
        curvature = abs(ym / scale - (ya / scale + yb / scale) / 2)
        turns_away = ym < min(ya, yb) or ym > max(ya, yb)
        outside_view = min(ya, ym, yb) > request.y_max or max(ya, ym, yb) < request.y_min
        suspected_pole = curvature > 0.1 and (turns_away or outside_view)
        screen_curvature = curvature * (scale / (request.y_max - request.y_min))
        refine = suspected_pole or curvature > 0.1 or screen_curvature > 1 / 250
        if refine and depth < MAX_REFINEMENT_DEPTH and len(values) + 2 <= SAMPLING_POINT_CEILING:
            return segment(a, m, depth + 1)[:-1] + segment(m, b, depth + 1)
        if suspected_pole:
            return [left, None, right]
        return [left, middle, right]

    points = []
    for a, b in zip(xs, xs[1:]):
        for point in segment(a, b):
            if not points or point != points[-1]:
                points.append(point)
    return {"series": [{"points": points}]}
