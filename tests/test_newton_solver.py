# Independent Newton recurrence oracles and finite completed-update contracts.
from dataclasses import asdict
import json
import math
import unittest
from unittest.mock import Mock, patch

from app.math_engine.contracts import StopCode
from app.math_engine.errors import ExpressionDomainError, ExpressionResourceError
from app.math_engine.numerical_guards import SolveGuard
from methods.newton_raphson import solve_newton as newton_recurrence
from test_newton import solve
from test_table_schemas import EXPECTED_COLUMNS


class NewtonRecurrenceTests(unittest.TestCase):
    # Verify square root reference steps and final row.
    def test_square_root_reference_steps_and_final_row(self):
        result = solve("x^2-2", 1, 1e-6)
        first, second = result.trace[:2]
        self.assertEqual((first.xi, first.fxi, first.dfxi, first.xi1, first.error), (1, -1, 2, 1.5, 0.5))
        self.assertEqual(second.xi1, 1.4166666666666667)
        self.assertAlmostEqual(second.error, 0.0833333333333333)
        self.assertTrue(result.converged)
        self.assertAlmostEqual(result.approximation, math.sqrt(2), places=14)
        self.assertEqual(result.updates, len(result.trace))
        self.assertEqual(result.approximation, result.trace[-1].xi1)
        self.assertEqual(result.terminal_step, result.trace[-1].error)
        self.assertTrue(result.trace[-1].withinTolerance)

    # Verify cubic every row against independent recurrence.
    def test_cubic_every_row_against_independent_recurrence(self):
        # symbolic differentiator or production stopping checks.
        polynomial = lambda x: x**3 - 2*x - 5
        # Supply an independent numerical callable for this case.
        derivative = lambda x: 3*x*x - 2
        result = solve("x^3-2*x-5", 2, 1e-6)
        self.assertEqual(result.updates, 4)
        x = 2.0
        for index, row in enumerate(result.trace):
            value, slope = polynomial(x), derivative(x)
            candidate = x - value/slope
            self.assertEqual(list(asdict(row)), [key for key, _ in EXPECTED_COLUMNS["newton"]])
            self.assertEqual(row.iteration, index)
            for actual, expected in zip(
                (row.xi, row.fxi, row.dfxi, row.xi1, row.error),
                (x, value, slope, candidate, abs(candidate-x)),
            ):
                self.assertAlmostEqual(actual, expected, places=13)
            self.assertEqual(row.withinTolerance, row.error <= 1e-6)
            x = candidate
        self.assertTrue(result.converged)
        self.assertAlmostEqual(result.approximation, 2.0945514815423265, places=14)
        self.assertEqual(result.function_value, polynomial(result.approximation))
        self.assertEqual(result.residual_quality.absolute_residual, abs(result.function_value))
        self.assertLess(abs(result.function_value), 1e-12)
        self.assertFalse(any(row.withinTolerance for row in result.trace[:-1]))

    # Verify function values are cached and derivatives use current estimate.
    def test_function_values_are_cached_and_derivatives_use_current_estimate(self):
        evaluations = []

        # Function.
        def function(x):
            evaluations.append(("function", x))
            return x*x-2

        # Derivative.
        def derivative(x):
            evaluations.append(("derivative", x))
            return 2*x

        result = newton_recurrence(function, derivative, x0=1, tolerance=1e-6)
        expected = [("function", 1)]
        for row in result.trace:
            expected.extend((("derivative", row.xi), ("function", row.xi1)))
        self.assertEqual(evaluations, expected)
        self.assertEqual(len(evaluations), 1 + 2*result.updates)
        for previous, following in zip(result.trace, result.trace[1:]):
            self.assertEqual(following.xi, previous.xi1)
            self.assertEqual(following.fxi, previous.xi1**2-2)

    # Verify scaled functions and small nonzero slopes are accepted.
    def test_scaled_functions_and_small_nonzero_slopes_are_accepted(self):
        reference = solve("x^2-2", 1, 1e-6)
        for scale in ("1e-200", "1e-20", "1e200", "-1e-20"):
            with self.subTest(scale=scale):
                result = solve(f"{scale}*(x^2-2)", 1, 1e-6)
                self.assertTrue(result.converged)
                self.assertEqual(result.updates, reference.updates)
                for actual, expected in zip(result.trace, reference.trace):
                    self.assertAlmostEqual(actual.xi1, expected.xi1, places=14)
                self.assertEqual(result.function_value, float(scale)*(result.approximation**2-2))
        linear = solve("1e-15*x+1", 0)
        self.assertEqual(linear.stop_code, StopCode.EXACT_ZERO)
        self.assertEqual(linear.updates, 1)
        self.assertEqual(linear.trace[0].dfxi, 1e-15)

    # Verify multiple root takes exactly sixty seven binary halvings.
    def test_multiple_root_takes_exactly_sixty_seven_binary_halvings(self):
        result = solve("x^2", 1, 1e-20)
        self.assertEqual(result.stop_code, StopCode.TOLERANCE)
        self.assertTrue(result.converged)
        self.assertEqual(result.updates, 67)
        for index, row in enumerate(result.trace):
            previous = math.ldexp(1.0, -index)
            candidate = math.ldexp(1.0, -index-1)
            self.assertEqual((row.xi, row.fxi, row.dfxi), (previous, previous*previous, 2*previous))
            self.assertEqual((row.xi1, row.error), (candidate, candidate))
            self.assertEqual(row.withinTolerance, index == 66)
        self.assertEqual(result.approximation, 2**-67)
        self.assertEqual(result.terminal_step, 2**-67)
        self.assertEqual(result.function_value, 2**-134)
        self.assertLess(result.trace[49].fxi, 1e-20)


class NewtonStoppingTests(unittest.TestCase):
    # Verify invalid inputs are rejected before evaluation or differentiation.
    def test_invalid_inputs_are_rejected_before_evaluation_or_differentiation(self):
        function, derivative = Mock(), Mock()
        for field in ("x0", "tolerance"):
            values = [None, True, "2", [], {}, 1j, math.nan, math.inf, -math.inf, 10**1000]
            if field == "tolerance":
                values += [0, -1]
            for value in values:
                with self.subTest(field=field, value_type=type(value).__name__):
                    parameters = dict(x0=1, tolerance=1e-6)
                    parameters[field] = value
                    result = newton_recurrence(function, derivative, **parameters)
                    self.assertEqual(result.stop_code, StopCode.INVALID_INPUT)
                    self.assertFalse(result.converged)
                    self.assertIsNone(result.approximation)
                    self.assertIsNone(result.function_value)
                    self.assertEqual(result.trace, ())
        function.assert_not_called()
        derivative.assert_not_called()

    # Verify exact root does not override the step tolerance boolean.
    def test_exact_root_does_not_override_step_tolerance_boolean(self):
        result = solve("x-1", 0, 0.5)
        self.assertEqual(result.stop_code, StopCode.EXACT_ZERO)
        self.assertTrue(result.converged)
        self.assertEqual(result.updates, 1)
        self.assertEqual(result.trace[0].error, 1)
        self.assertFalse(result.trace[0].withinTolerance)

    # Verify equality and adjacent float use unrounded absolute step.
    def test_equality_and_adjacent_float_use_unrounded_absolute_step(self):
        boundary = solve("x^2-2", 1, 0.5)
        self.assertTrue(boundary.trace[0].withinTolerance)
        self.assertEqual(boundary.updates, 1)
        self.assertEqual(boundary.stop_code, StopCode.TOLERANCE)
        above = solve("x^2-2", 1, math.nextafter(0.5, 0))
        self.assertFalse(above.trace[0].withinTolerance)
        self.assertGreater(above.updates, 1)
        below = solve("x^2-2", 1, math.nextafter(0.5, math.inf))
        self.assertEqual(below.stop_code, StopCode.TOLERANCE)
        self.assertEqual(below.updates, 1)
        self.assertTrue(below.trace[0].withinTolerance)

    # Verify large tolerance keeps signed residual and quality separate.
    def test_large_tolerance_keeps_signed_residual_and_quality_separate(self):
        result = solve("-(x^2-2)", 0.01, 100)
        self.assertEqual(result.stop_code, StopCode.TOLERANCE)
        self.assertTrue(result.converged)
        self.assertEqual(result.updates, 1)
        self.assertLess(result.function_value, -100)
        self.assertEqual(result.residual_quality.absolute_residual, abs(result.function_value))
        self.assertFalse(result.residual_quality.below_tolerance)
        self.assertIn("residual", result.reason)

    # Verify stagnation precedes tolerance and retains residual.
    def test_stagnation_precedes_tolerance_and_retains_residual(self):
        # Supply an independent numerical callable for this case.
        result = newton_recurrence(lambda x: -1, lambda x: 1, x0=1e20, tolerance=1e-6)
        self.assertEqual(result.stop_code, StopCode.STAGNATION)
        self.assertFalse(result.converged)
        self.assertEqual(result.updates, 1)
        self.assertEqual(result.terminal_step, 0)
        self.assertTrue(result.trace[0].withinTolerance)
        self.assertEqual(result.function_value, -1)
        self.assertEqual(result.residual_quality.absolute_residual, 1)
        self.assertFalse(result.residual_quality.below_tolerance)

    # Verify internal safety abort keeps only completed work.
    def test_internal_safety_abort_keeps_only_completed_work(self):
        guard = SolveGuard(_test_update_ceiling=1)
        with patch("methods.newton_raphson.SolveGuard", return_value=guard):
            result = solve("x^2-2", 1, 1e-6)
        self.assertEqual(result.stop_code, StopCode.SAFETY_LIMIT)
        self.assertFalse(result.converged)
        self.assertEqual(result.updates, 1)
        self.assertEqual(guard.evaluations, 3)
        self.assertEqual(result.approximation, result.trace[-1].xi1)
        self.assertEqual(result.function_value, 0.25)
        self.assertEqual(result.terminal_step, 0.5)
        with patch("app.math_engine.numerical_guards.FUNCTION_EVALUATION_CEILING", 2):
            result = solve("x^2-2", 1)
        self.assertEqual(result.stop_code, StopCode.SAFETY_LIMIT)
        self.assertEqual(result.updates, 0)
        self.assertEqual(result.approximation, 1)
        self.assertEqual(result.function_value, -1)


class NewtonFailureTests(unittest.TestCase):
    # Verify failed candidate retains partial trace and last valid residual.
    def test_failed_candidate_retains_partial_trace_and_last_valid_residual(self):
        for exception, code in (
            (ExpressionDomainError("candidate left domain"), StopCode.DOMAIN_ERROR),
            (ExpressionResourceError("evaluator budget exhausted"), StopCode.SAFETY_LIMIT),
        ):
            evaluations = []

            # Function.
            def function(x):
                evaluations.append(x)
                if x not in {0, 1}:
                    raise exception
                return {0: -1, 1: -2}[x]

            # Supply an independent numerical callable for this case.
            result = newton_recurrence(function, lambda x: 1, x0=0, tolerance=1e-6)
            self.assertEqual(evaluations, [0, 1, 3])
            self.assertEqual(result.stop_code, code)
            self.assertFalse(result.converged)
            self.assertEqual(result.updates, 1)
            self.assertEqual(result.approximation, 1)
            self.assertEqual(result.function_value, -2)
            self.assertEqual(result.terminal_step, 1)

    # Verify invalid function and derivative values have distinct stops.
    def test_invalid_function_and_derivative_values_have_distinct_stops(self):
        for bad in (math.inf, -math.inf, math.nan, 1j, True, "0", 10**1000):
            for failing in ("function", "derivative"):
                with self.subTest(value_type=type(bad).__name__, failing=failing):
                    # Supply an independent numerical callable for this case.
                    function = (lambda x: 1 if x == 0 else bad) if failing == "function" else (lambda x: 1)
                    # Supply an independent numerical callable for this case.
                    derivative = (lambda x: bad) if failing == "derivative" else (lambda x: 1)
                    result = newton_recurrence(function, derivative, x0=0, tolerance=1e-6)
                    expected = StopCode.DOMAIN_ERROR if failing == "function" else StopCode.DERIVATIVE_DOMAIN_ERROR
                    self.assertEqual(result.stop_code, expected)
                    self.assertFalse(result.converged)
                    self.assertEqual(result.updates, 0)
                    self.assertEqual(result.approximation, 0)
                    self.assertEqual(result.function_value, 1)
                    json.dumps(asdict(result), allow_nan=False)

    # Verify arithmetic exceptions return structured failures.
    def test_arithmetic_exceptions_return_structured_failures(self):
        for exception in (OverflowError, ZeroDivisionError):
            for failing in ("function", "derivative"):
                function = Mock(side_effect=[1, exception()]) if failing == "function" else Mock(return_value=1)
                derivative = Mock(side_effect=exception()) if failing == "derivative" else Mock(return_value=1)
                result = newton_recurrence(function, derivative, x0=0, tolerance=1e-6)
                expected = StopCode.INVALID_UPDATE if failing == "function" else StopCode.DERIVATIVE_DOMAIN_ERROR
                self.assertEqual(result.stop_code, expected)
                self.assertFalse(result.converged)
                self.assertEqual(result.updates, 0)
                self.assertEqual(result.approximation, 0)
                self.assertEqual(result.function_value, 1)

    # Verify nonfinite quotient and candidate never enter trace.
    def test_nonfinite_quotient_and_candidate_never_enter_trace(self):
        for value, slope, x0 in ((1e308, 1e-308, 0), (-1e308, 1, 1e308)):
            function = Mock(return_value=value)
            # Supply an independent numerical callable for this case.
            result = newton_recurrence(function, lambda x: slope, x0=x0, tolerance=1e-6)
            self.assertEqual(result.stop_code, StopCode.INVALID_UPDATE)
            self.assertFalse(result.converged)
            self.assertEqual(result.updates, 0)
            self.assertEqual(result.approximation, x0)
            self.assertEqual(result.function_value, value)
            function.assert_called_once_with(x0)
            json.dumps(asdict(result), allow_nan=False)

    # Verify detectable underflow never claims an exact root.
    def test_detectable_underflow_never_claims_an_exact_root(self):
        for source in ("exp(-1000)", "1e-300*1e-300", "1e-300/1e300", "2^-2000", "1e-999"):
            with self.subTest(source=source):
                with patch("app.services.solver_service.prepare_derivative", side_effect=AssertionError("unneeded derivative")):
                    result = solve(source, 1)
                self.assertEqual(result.stop_code, StopCode.INVALID_UPDATE)
                self.assertFalse(result.converged)
                self.assertEqual(result.updates, 0)
                self.assertIsNone(result.function_value)
                self.assertIn("underflow", result.reason)
        partial = solve("x^2", 1e-160, 5e-324)
        self.assertEqual(partial.stop_code, StopCode.INVALID_UPDATE)
        self.assertFalse(partial.converged)
        self.assertGreater(partial.updates, 0)
        self.assertGreater(partial.function_value, 0)
        self.assertEqual(partial.approximation, partial.trace[-1].xi1)
        self.assertEqual(partial.updates, len(partial.trace))
        json.dumps(asdict(partial), allow_nan=False)


if __name__ == "__main__":
    unittest.main()
