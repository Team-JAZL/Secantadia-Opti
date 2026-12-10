# Define independent mathematical cases shared by final validation and its report.
from dataclasses import dataclass
import math
from typing import Callable


@dataclass(frozen=True)
class ValidationCase:
    source: str
    function: Callable[[float], float]
    derivative: Callable[[float], float]
    x0: float
    x1: float
    root: float
    tolerance: float = 1e-6


CASES = (
    # Supply an independent numerical callable for this case.
    ValidationCase("x^2-2", lambda x: x**2-2, lambda x: 2*x, 1, 2, math.sqrt(2)),
    # Supply an independent numerical callable for this case.
    ValidationCase("x^3-2*x-5", lambda x: x**3-2*x-5, lambda x: 3*x**2-2, 2, 3, 2.0945514815423265),
    # Supply an independent numerical callable for this case.
    ValidationCase("cos(x)-x", lambda x: math.cos(x)-x, lambda x: -math.sin(x)-1, 0, 1, .7390851332151607),
    # Supply an independent numerical callable for this case.
    ValidationCase("x^3-x-2", lambda x: x**3-x-2, lambda x: 3*x**2-1, 1, 2, 1.5213797068045676),
    # Supply an independent numerical callable for this case.
    ValidationCase("3*x-6", lambda x: 3*x-6, lambda x: 3, 0, 3, 2),
    # Supply an independent numerical callable for this case.
    ValidationCase("(x-1)^2", lambda x: (x-1)**2, lambda x: 2*(x-1), 2, 3, 1),
    # Supply an independent numerical callable for this case.
    ValidationCase("1e-20*(x^2-2)", lambda x: 1e-20*(x**2-2), lambda x: 1e-20*2*x, 1, 2, math.sqrt(2)),
    # Supply an independent numerical callable for this case.
    ValidationCase("-1e20*(x^2-2)", lambda x: -1e20*(x**2-2), lambda x: -1e20*2*x, 1, 2, math.sqrt(2)),
    # Supply an independent numerical callable for this case.
    ValidationCase("abs(x)-1", lambda x: abs(x)-1, lambda x: -1 if x < 0 else 1, -2, -.5, -1),
    # Supply an independent numerical callable for this case.
    ValidationCase("ln(x)+sin(x)", lambda x: math.log(x)+math.sin(x), lambda x: 1/x+math.cos(x), .3, .7, .578713643519724),
    # Supply an independent numerical callable for this case.
    ValidationCase("exp(x)-3", lambda x: math.exp(x)-3, math.exp, .5, 1.5, math.log(3)),
    # Supply an independent numerical callable for this case.
    ValidationCase("sqrt(x)-cos(x)", lambda x: math.sqrt(x)-math.cos(x), lambda x: 1/(2*math.sqrt(x))+math.sin(x), .2, 1, .6417143708728826),
    # Supply an independent numerical callable for this case.
    ValidationCase("log(x)-1", lambda x: math.log10(x)-1, lambda x: 1/(x*math.log(10)), 5, 15, 10),
    # Supply an independent numerical callable for this case.
    ValidationCase("tan(x)-x-1", lambda x: math.tan(x)-x-1, lambda x: 1/math.cos(x)**2-1, 1, 1.2, 1.132267725272885),
    # Supply an independent numerical callable for this case.
    ValidationCase("sin(x)^2+cos(x)^2-x", lambda x: math.sin(x)**2+math.cos(x)**2-x,
                   # Supply an independent numerical callable for this case.
                   lambda x: 2*math.sin(x)*math.cos(x)-2*math.cos(x)*math.sin(x)-1, 0, 2, 1),
)


# Build a public request containing only the selected method's supported inputs.
def case_payload(case, method):
    parameters = {"x0": case.x0, "tolerance": case.tolerance}
    if method == "secant":
        parameters["x1"] = case.x1
    return {"expression": case.source, "method": method, "parameters": parameters}


# Derive an update count with the literal recurrence and independent callables.
def oracle_updates(case, method):
    previous, current = float(case.x0), float(case.x0 if method == "newton" else case.x1)
    if case.function(previous) == 0 or case.function(current) == 0:
        return 0
    for count in range(1, 1001):
        value = case.function(current)
        if method == "newton":
            candidate = current-value/case.derivative(current)
        else:
            previous_value = case.function(previous)
            candidate = current-value*(current-previous)/(value-previous_value)
        if case.function(candidate) == 0 or abs(candidate-current) <= case.tolerance:
            return count
        previous, current = current, candidate
    raise AssertionError("The independent recurrence did not finish within its test budget.")
