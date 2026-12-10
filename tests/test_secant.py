# Independent recurrence oracles and Secant failure/trace contracts.
from dataclasses import asdict
from fractions import Fraction
import inspect
import math
import unittest
from unittest.mock import patch

from app.math_engine.contracts import StopCode
from app.math_engine.errors import ExpressionDomainError, ExpressionResourceError
from app.math_engine.numerical_guards import SolveGuard
from app.services.expression_service import prepare_expression
from app.services.solver_service import SolverRequestError, parse_solve_request, solve_secant
from methods.secant import solve_secant as secant_recurrence
from test_table_schemas import EXPECTED_COLUMNS


# Solve.
def solve(source, x0=1, x1=2, tolerance=1e-6):
    return solve_secant(parse_solve_request({
        "expression": source, "method": "secant",
        "parameters": {"x0": x0, "x1": x1, "tolerance": tolerance},
    }))


class SecantRecurrenceTests(unittest.TestCase):
    # Verify square root reference steps and final row.
    def test_square_root_reference_steps_and_final_row(self):
        result = solve("x^2-2")
        self.assertTrue(result.converged)
        self.assertEqual(result.stop_code, StopCode.TOLERANCE)
        first, second = result.trace[:2]
        self.assertEqual(first.xi2, 1.3333333333333333)
        self.assertEqual(first.error, 0.6666666666666667)
        self.assertEqual(second.xi2, 1.4)
        self.assertAlmostEqual(second.error, 0.0666666666666667)
        self.assertAlmostEqual(result.approximation, math.sqrt(2), places=14)
        self.assertEqual(result.updates, len(result.trace))
        self.assertEqual(result.approximation, result.trace[-1].xi2)
        self.assertEqual(result.terminal_step, result.trace[-1].error)
        self.assertTrue(result.trace[-1].withinTolerance)

    # Verify cubic every row against independent recurrence.
    def test_cubic_every_row_against_independent_recurrence(self):
        # it shares neither production arithmetic nor the expression evaluator.
        polynomial = lambda x: x**3 - 2*x - 5
        result = solve("x^3-2*x-5", 2, 3)
        self.assertEqual(result.updates, 6)
        x0, x1 = 2.0, 3.0
        for index, row in enumerate(result.trace):
            f0, f1 = polynomial(x0), polynomial(x1)
            x2 = x1 - f1 * (x1 - x0) / (f1 - f0)
            self.assertEqual(list(asdict(row)), [key for key, _ in EXPECTED_COLUMNS["secant"]])
            self.assertEqual(row.iteration, index)
            for actual, expected in zip(
                (row.xi, row.xi1, row.fxi, row.fxi1, row.xi2, row.error),
                (x0, x1, f0, f1, x2, abs(x2-x1)),
            ):
                self.assertAlmostEqual(actual, expected, places=14)
            self.assertEqual(row.withinTolerance, row.error <= 1e-6)
            x0, x1 = x1, x2
        self.assertTrue(result.converged)
        self.assertAlmostEqual(result.approximation, 2.094551481542327, places=14)
        self.assertEqual(result.function_value, polynomial(result.approximation))
        self.assertEqual(result.residual_quality.absolute_residual, abs(result.function_value))
        self.assertEqual(result.function_value, 3.552713678800501e-15)
        self.assertFalse(any(row.withinTolerance for row in result.trace[:-1]))
        self.assertTrue(result.trace[-1].withinTolerance)

    # Verify values are cached and evaluation order is preserved.
    def test_values_are_cached_and_evaluation_order_is_preserved(self):
        evaluations = []

        # Function.
        def function(x):
            evaluations.append(x)
            return x*x-2

        result = secant_recurrence(function, x0=1, x1=2, tolerance=1e-6)
        self.assertEqual(evaluations, [1, 2] + [row.xi2 for row in result.trace])
        self.assertEqual(len(evaluations), result.updates + 2)
        for previous, following in zip(result.trace, result.trace[1:]):
            self.assertEqual((following.xi, following.fxi), (previous.xi1, previous.fxi1))
            self.assertEqual(following.xi1, previous.xi2)

    # Verify open method does not require opposite signs.
    def test_open_method_does_not_require_opposite_signs(self):
        result = solve("x^2-2", 2, 3, tolerance=1e-12)
        self.assertTrue(result.converged)
        self.assertGreater(result.trace[0].fxi * result.trace[0].fxi1, 0)
        self.assertAlmostEqual(result.approximation, math.sqrt(2), places=12)

    # Verify scaled functions do not use an absolute denominator floor.
    def test_scaled_functions_do_not_use_an_absolute_denominator_floor(self):
        reference = solve("x^2-2")
        for scale in ("1e-200", "1e-20", "1e200", "-1e-20"):
            with self.subTest(scale=scale):
                result = solve(f"{scale}*(x^2-2)")
                self.assertTrue(result.converged)
                self.assertEqual(result.updates, reference.updates)
                for actual, expected in zip(result.trace, reference.trace):
                    self.assertAlmostEqual(actual.xi2, expected.xi2, places=14)
                self.assertEqual(result.function_value, float(scale) * (result.approximation**2-2))

    # Verify multiple root continues beyond fifty updates.
    def test_multiple_root_continues_beyond_fifty_updates(self):
        a, b, oracle = Fraction(1), Fraction(2), []
        while True:
            candidate = a*b/(a+b)
            oracle.append(candidate)
            if abs(candidate-b) < Fraction(1, 10**16):
                break
            a, b = b, candidate
        self.assertEqual(len(oracle), 76)
        result = solve("x^2", tolerance=1e-16)
        self.assertTrue(result.converged)
        self.assertEqual(result.stop_code, StopCode.TOLERANCE)
        self.assertEqual(result.updates, len(oracle))
        for row, expected in zip(result.trace, oracle):
            self.assertTrue(math.isclose(row.xi2, float(expected), rel_tol=3e-15))
        self.assertGreater(result.function_value, 0)
        self.assertTrue(all(row.error >= 1e-16 for row in result.trace[:-1]))
        self.assertLess(result.terminal_step, 1e-16)


class SecantStoppingTests(unittest.TestCase):
    # Verify exact initial roots have no updates and x0 is checked first.
    def test_exact_initial_roots_have_no_updates_and_x0_is_checked_first(self):
        for x0, x1, expected, calls in ((0, 1, 0, [0]), (1, 0, 0, [1, 0]), (0, 0, 0, [0])):
            evaluations = []

            # Function.
            def function(x):
                evaluations.append(x)
                return x

            result = secant_recurrence(function, x0=x0, x1=x1, tolerance=1e-6)
            self.assertEqual(evaluations, calls)
            self.assertEqual(result.approximation, expected)
            self.assertEqual(result.stop_code, StopCode.EXACT_ZERO)
            self.assertTrue(result.converged)
            self.assertEqual(result.trace, ())
            self.assertEqual(result.updates, 0)
            self.assertIsNone(result.terminal_step)
        self.assertEqual(solve("sqrt(x)", 0, -1).stop_code, StopCode.EXACT_ZERO)

    # Verify identical nonroot guesses and zero denominators.
    def test_identical_nonroot_guesses_and_zero_denominators(self):
        identical = solve("x^2-2", 1, 1)
        self.assertEqual(identical.stop_code, StopCode.INVALID_INPUT)
        for result in (identical, solve("7"), solve("x^2+1", -1, 1)):
            self.assertFalse(result.converged)
            self.assertEqual(result.updates, 0)
            self.assertEqual(result.trace, ())
        self.assertEqual(solve("7").stop_code, StopCode.ZERO_DENOMINATOR)
        self.assertEqual(solve("x^2+1", -1, 1).stop_code, StopCode.ZERO_DENOMINATOR)

    # Verify invalid inputs are rejected before any evaluation.
    def test_invalid_inputs_are_rejected_before_any_evaluation(self):
        for field in ("x0", "x1", "tolerance"):
            values = [None, True, "2", [], {}, 1j, math.nan, math.inf, -math.inf, 10**1000]
            if field == "tolerance":
                values += [0, -1]
            for value in values:
                with self.subTest(field=field, value_type=type(value).__name__):
                    parameters = dict(x0=1, x1=2, tolerance=1e-6)
                    parameters[field] = value
                    result = secant_recurrence(
                        # Supply an independent numerical callable for this case.
                        lambda x: self.fail("invalid inputs must not be evaluated"), **parameters,
                    )
                    self.assertEqual(result.stop_code, StopCode.INVALID_INPUT)
                    self.assertFalse(result.converged)
                    self.assertIsNone(result.approximation)
                    self.assertIsNone(result.function_value)
                    self.assertEqual(result.trace, ())

    # Verify equality is accepted and adjacent tolerances use unrounded steps.
    def test_exact_equality_to_tolerance_is_true_without_rounding(self):
        # All values and the first step (4) are exactly representable.
        function = lambda x: {0: 1, 2: 2, -2: 3}.get(x, 0)
        boundary = secant_recurrence(function, x0=0, x1=2, tolerance=4)
        self.assertEqual(boundary.trace[0].error, 4)
        self.assertTrue(boundary.trace[0].withinTolerance)
        self.assertEqual(boundary.updates, 1)
        self.assertEqual(boundary.stop_code, StopCode.TOLERANCE)
        above = secant_recurrence(function, x0=0, x1=2, tolerance=math.nextafter(4, 0))
        self.assertFalse(above.trace[0].withinTolerance)
        self.assertEqual(above.updates, 2)
        below = secant_recurrence(function, x0=0, x1=2, tolerance=math.nextafter(4, math.inf))
        self.assertEqual(below.updates, 1)
        self.assertEqual(below.stop_code, StopCode.TOLERANCE)
        self.assertTrue(below.trace[0].withinTolerance)

    # Verify exact candidate root does not override row tolerance boolean.
    def test_exact_candidate_root_does_not_override_row_tolerance_boolean(self):
        result = solve("x-1", 0, 2, tolerance=0.5)
        self.assertEqual(result.stop_code, StopCode.EXACT_ZERO)
        self.assertTrue(result.converged)
        self.assertEqual(result.updates, 1)
        self.assertEqual(result.trace[0].error, 1)
        self.assertFalse(result.trace[0].withinTolerance)

    # Verify small step reports a large signed residual separately.
    def test_small_step_reports_a_large_signed_residual_separately(self):
        result = secant_recurrence(
            # Supply an independent numerical callable for this case.
            lambda x: 1e10 if x == 0 else -1e5, x0=0, x1=1e-10, tolerance=1e-6,
        )
        self.assertEqual(result.stop_code, StopCode.TOLERANCE)
        self.assertTrue(result.converged)
        self.assertEqual(result.function_value, -1e5)
        self.assertEqual(result.residual_quality.absolute_residual, 1e5)
        self.assertFalse(result.residual_quality.below_tolerance)
        self.assertFalse(result.residual_quality.satisfactory)
        self.assertIn("residual", result.reason)

    # Verify stagnation never claims step convergence.
    def test_stagnation_never_claims_step_convergence(self):
        result = secant_recurrence(
            # Supply an independent numerical callable for this case.
            lambda x: -1e300 if x == 0 else 1, x0=0, x1=1, tolerance=1e-6,
        )
        self.assertEqual(result.stop_code, StopCode.STAGNATION)
        self.assertFalse(result.converged)
        self.assertEqual(result.updates, 1)
        self.assertEqual(result.terminal_step, 0)
        self.assertTrue(result.trace[0].withinTolerance)
        self.assertEqual(result.function_value, 1)

    # Verify cycle including initial guess preserves final completed row.
    def test_cycle_including_initial_guess_preserves_final_completed_row(self):
        result = secant_recurrence(
            # Supply an independent numerical callable for this case.
            lambda x: {0: 1, 1: 2, -1: 1, -3: 3}[x], x0=0, x1=1, tolerance=1e-6,
        )
        self.assertEqual(result.stop_code, StopCode.CYCLE)
        self.assertFalse(result.converged)
        self.assertEqual([row.xi2 for row in result.trace], [-1, -3, 0])
        self.assertEqual(result.updates, 3)
        self.assertEqual(result.approximation, 0)
        self.assertEqual(result.function_value, 1)

    # Verify internal safety abort preserves completed work.
    def test_internal_safety_abort_preserves_completed_work(self):
        guard = SolveGuard(_test_update_ceiling=1)
        with patch("methods.secant.SolveGuard", return_value=guard):
            result = solve("x^3-2*x-5", 2, 3)
        self.assertEqual(result.stop_code, StopCode.SAFETY_LIMIT)
        self.assertFalse(result.converged)
        self.assertEqual(result.updates, 1)
        self.assertEqual(guard.evaluations, 3)
        self.assertEqual(result.approximation, result.trace[-1].xi2)
        self.assertEqual(result.terminal_step, result.trace[-1].error)
        with patch("app.math_engine.numerical_guards.FUNCTION_EVALUATION_CEILING", 2):
            result = solve("x^2-2")
        self.assertEqual(result.stop_code, StopCode.SAFETY_LIMIT)
        self.assertEqual(result.updates, 0)
        self.assertEqual(result.approximation, 2)
        self.assertEqual(result.function_value, 2)


class SecantFailureTests(unittest.TestCase):
    # Verify initial domain failures preserve only successfully evaluated estimates.
    def test_initial_domain_failures_preserve_only_successfully_evaluated_estimates(self):
        first = solve("ln(x)", -1, 2)
        self.assertEqual(first.stop_code, StopCode.DOMAIN_ERROR)
        self.assertIsNone(first.approximation)
        self.assertIsNone(first.function_value)
        second = solve("sqrt(x)+1", 1, -1)
        self.assertEqual(second.stop_code, StopCode.DOMAIN_ERROR)
        self.assertEqual(second.approximation, 1)
        self.assertEqual(second.function_value, 2)
        self.assertEqual(second.trace, ())

    # Verify failed next candidate preserves partial trace and residual.
    def test_failed_next_candidate_preserves_partial_trace_and_residual(self):
        for exception, code in (
            (ExpressionDomainError("candidate left domain"), StopCode.DOMAIN_ERROR),
            (ExpressionResourceError("evaluator budget exhausted"), StopCode.SAFETY_LIMIT),
        ):
            evaluations = []

            # Function.
            def function(x):
                evaluations.append(x)
                if x not in {0, 1, -1}:
                    raise exception
                return {0: 1, 1: 2, -1: 4}[x]

            result = secant_recurrence(function, x0=0, x1=1, tolerance=1e-6)
            self.assertEqual(evaluations, [0, 1, -1, 3])
            self.assertEqual(result.stop_code, code)
            self.assertFalse(result.converged)
            self.assertEqual(result.updates, 1)
            self.assertEqual(result.approximation, -1)
            self.assertEqual(result.function_value, 4)
            self.assertEqual(result.terminal_step, 2)

    # Verify nonfinite or invalid evaluator output never enters a row.
    def test_nonfinite_or_invalid_evaluator_output_never_enters_a_row(self):
        for bad in (math.inf, math.nan, 1j, True, "0"):
            result = secant_recurrence(
                # Supply an independent numerical callable for this case.
                lambda x: {0: 1, 1: 2}.get(x, bad), x0=0, x1=1, tolerance=1e-6,
            )
            self.assertEqual(result.stop_code, StopCode.DOMAIN_ERROR)
            self.assertFalse(result.converged)
            self.assertEqual(result.updates, 0)
            self.assertEqual(result.approximation, 1)
            self.assertEqual(result.function_value, 2)
        self.assertEqual(solve("exp(x)", 1000, 1001).stop_code, StopCode.DOMAIN_ERROR)

    # Verify unrepresentable candidate and error do not count updates.
    def test_unrepresentable_candidate_and_error_do_not_count_updates(self):
        overflow = secant_recurrence(
            # Supply an independent numerical callable for this case.
            lambda x: 2 if x > 0 else 1, x0=1e308, x1=-1e308, tolerance=1e-6,
        )
        error_overflow = secant_recurrence(
            # Supply an independent numerical callable for this case.
            lambda x: x/1e308 - 1, x0=1.5e308, x1=-1.5e308, tolerance=1e-6,
        )
        for result, last in ((overflow, -1e308), (error_overflow, -1.5e308)):
            self.assertEqual(result.stop_code, StopCode.INVALID_UPDATE)
            self.assertFalse(result.converged)
            self.assertEqual(result.updates, 0)
            self.assertEqual(result.approximation, last)
            self.assertEqual(result.trace, ())

    # Verify detectable underflow is never an exact root.
    def test_detectable_underflow_is_never_an_exact_root(self):
        for source in ("exp(-1000)", "1e-300*1e-300", "1e-300/1e300", "2^-2000", "1e-999"):
            with self.subTest(source=source):
                result = solve(source)
                self.assertEqual(result.stop_code, StopCode.INVALID_UPDATE)
                self.assertFalse(result.converged)
                self.assertEqual(result.updates, 0)
                self.assertIsNone(result.function_value)
                self.assertIn("underflow", result.reason)
        partial = solve("x^2", 1e-160, 2e-160, tolerance=5e-324)
        self.assertEqual(partial.stop_code, StopCode.INVALID_UPDATE)
        self.assertFalse(partial.converged)
        self.assertGreater(partial.updates, 0)
        self.assertGreater(partial.function_value, 0)
        self.assertEqual(partial.approximation, partial.trace[-1].xi2)
        for source in ("0", "0e-999", "x-x", "0*x", "x^2"):
            self.assertEqual(solve(source, 0, 1).stop_code, StopCode.EXACT_ZERO)

    # Verify nearly equal denominators are rejected at every scale.
    def test_nearly_equal_denominators_are_rejected_at_every_scale(self):
        for scale in (1e-200, 1.0, 1e200):
            result = secant_recurrence(
                # Supply an independent numerical callable for this case.
                lambda x: scale if x == 0 else math.nextafter(scale, math.inf),
                x0=0, x1=1, tolerance=1e-6,
            )
            self.assertEqual(result.stop_code, StopCode.ZERO_DENOMINATOR)
            self.assertFalse(result.converged)
            self.assertEqual(result.updates, 0)

    # Verify representable intercepts survive overflowing intermediates.
    def test_representable_intercepts_survive_overflowing_intermediates(self):
        for source, x0, x1 in (("x", -1e308, 1e308), ("1e308*x", -1, 1), ("1e308*x", 0.5, 1)):
            result = solve(source, x0, x1)
            self.assertEqual(result.stop_code, StopCode.EXACT_ZERO)
            self.assertEqual(result.updates, 1)
            self.assertEqual(result.approximation, 0)

    # Verify extreme value ratio is not prematurely rounded to zero.
    def test_extreme_value_ratio_is_not_prematurely_rounded_to_zero(self):
        tiny, large = math.ulp(0.0), 1e308
        oracle = float(-Fraction(tiny)*Fraction(large)/(Fraction(large)-Fraction(tiny)))
        result = secant_recurrence(
            # Supply an independent numerical callable for this case.
            lambda x: {0: tiny, large: large}.get(x, 0), x0=0, x1=large, tolerance=1e-6,
        )
        self.assertEqual(oracle, -tiny)
        self.assertEqual(result.approximation, oracle)
        self.assertEqual(result.stop_code, StopCode.EXACT_ZERO)


class SecantServiceTests(unittest.TestCase):
    # Verify compile once and never prepare a derivative.
    def test_compile_once_and_never_prepare_a_derivative(self):
        with patch("app.services.solver_service.prepare_expression", wraps=prepare_expression) as compiler:
            with patch("app.services.solver_service.prepare_derivative", side_effect=AssertionError("Secant has no derivative")):
                result = solve("x^3-2*x-5", 2, 3)
        self.assertEqual(compiler.call_count, 1)
        self.assertTrue(result.converged)

    # Verify wrong method and user supplied budgets are rejected.
    def test_wrong_method_and_user_supplied_budgets_are_rejected(self):
        wrong = parse_solve_request({"expression": "x", "method": "newton", "parameters": {"x0": 1, "tolerance": 1e-6}})
        with self.assertRaises(SolverRequestError):
            solve_secant(wrong)
        self.assertEqual(set(inspect.signature(secant_recurrence).parameters), {"function", "x0", "x1", "tolerance"})
        for key in ("maxIterations", "max_iterations", "_test_update_ceiling", "budget"):
            with self.assertRaises(TypeError):
                # Supply an independent numerical callable for this case.
                secant_recurrence(lambda x: x, x0=1, x1=2, tolerance=1e-6, **{key: 1})


if __name__ == "__main__":
    unittest.main()
