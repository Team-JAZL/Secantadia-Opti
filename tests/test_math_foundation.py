# Contract and protective-stop checks; no parser, solver or Flask server needed.
from dataclasses import asdict, fields, replace
import unittest

from app.math_engine.contracts import NewtonStep, SecantStep, SolverResult, StopCode
from app.math_engine.errors import ExpressionDomainError, ExpressionError, ExpressionErrorCode, ExpressionSyntaxError
from app.math_engine.numerical_guards import (
    CYCLE_HISTORY_SIZE, EMERGENCY_UPDATE_CEILING, FUNCTION_EVALUATION_CEILING,
    NumericalAbort, SolveGuard, residual_quality,
)
from app.services.solver_service import SolverRequestError, parse_solve_request
from test_table_schemas import EXPECTED_COLUMNS


# Request.
def request(method="secant"):
    return {"expression": "x^3 - 2*x - 5", "method": method,
            "parameters": {"x0": 2, "tolerance": 1e-6, **({"x1": 3} if method == "secant" else {})}}


class RequestTests(unittest.TestCase):
    # Verify method specific requests have no workload setting.
    def test_method_specific_requests_have_no_workload_setting(self):
        for method in ("secant", "newton"):
            parsed = parse_solve_request(request(method))
            self.assertEqual(parsed.method, method)
            self.assertEqual(parsed.x1, 3 if method == "secant" else None)
            self.assertEqual(set(asdict(parsed)), {"expression", "method", "x0", "x1", "tolerance"})

    # Verify legacy and hidden limits are rejected at both levels.
    def test_legacy_and_hidden_limits_are_rejected_at_both_levels(self):
        for method in ("secant", "newton"):
            for key in ("maxIterations", "max_iterations", "iterationLimit", "_test_update_ceiling", "budget"):
                for nested in (False, True):
                    with self.subTest(method=method, key=key, nested=nested):
                        payload = request(method)
                        (payload["parameters"] if nested else payload)[key] = 1
                        with self.assertRaises(SolverRequestError) as caught:
                            parse_solve_request(payload)
                        self.assertEqual(caught.exception.status_code, 400)
                        self.assertIn("client iteration limits", caught.exception.reason)

    # Verify bad numbers and missing fields.
    def test_bad_numbers_and_missing_fields(self):
        for method in ("secant", "newton"):
            for key in request(method)["parameters"]:
                for value in (None, True, "2", [], {}, float("nan"), float("inf"), 10**1000):
                    with self.subTest(method=method, key=key, value_type=type(value).__name__):
                        payload = request(method)
                        payload["parameters"][key] = value
                        with self.assertRaises(SolverRequestError):
                            parse_solve_request(payload)
                payload = request(method)
                del payload["parameters"][key]
                with self.assertRaises(SolverRequestError):
                    parse_solve_request(payload)
        for tolerance in (0, -1):
            payload = request()
            payload["parameters"]["tolerance"] = tolerance
            with self.assertRaises(SolverRequestError):
                parse_solve_request(payload)

    # Verify shape method expression and extra guess.
    def test_shape_method_expression_and_extra_guess(self):
        for payload in (None, [], {}, {**request(), "method": "other"},
                        {**request(), "expression": " "}, {**request(), "expression": "x" * 513},
                        {**request(), "parameters": []}, {**request("newton"), "parameters": request()["parameters"]}):
            with self.subTest(payload=payload):
                with self.assertRaises(SolverRequestError):
                    parse_solve_request(payload)


class GuardTests(unittest.TestCase):
    # Verify inclusive step boundary and independent residual diagnostic.
    def test_inclusive_step_boundary_and_residual_diagnostic(self):
        self.assertEqual(SolveGuard().record_update(0, 1, 5, 1), StopCode.TOLERANCE)
        self.assertIsNone(SolveGuard().record_update(0, 1, 5, 0.99))
        self.assertEqual(SolveGuard().record_update(0, 1, 5, 1.01), StopCode.TOLERANCE)
        self.assertIsNone(SolveGuard().record_update(0, 1, 1e-12, 1e-6))
        quality = residual_quality(-5, 1e-6)
        self.assertEqual(quality.absolute_residual, 5)
        self.assertFalse(quality.below_tolerance)
        self.assertIsNone(residual_quality(None, 1e-6).below_tolerance)
        self.assertFalse(residual_quality(-1, 1).below_tolerance)

    # Verify exact zero stagnation and cycle.
    def test_exact_zero_stagnation_and_cycle(self):
        self.assertEqual(SolveGuard().record_update(1, 1, 0, 1e-6), StopCode.EXACT_ZERO)
        self.assertEqual(SolveGuard().record_update(1, 1, 9, 1e-6), StopCode.STAGNATION)
        guard = SolveGuard()
        self.assertIsNone(guard.record_update(0, 1, 1, 1e-6))
        self.assertEqual(guard.record_update(1, 0, -1, 1e-6), StopCode.CYCLE)
        self.assertEqual(guard.completed_updates, 2)

    # Verify tolerance precedes cycle after stagnation check.
    def test_tolerance_precedes_cycle_after_stagnation_check(self):
        guard = SolveGuard()
        self.assertIsNone(guard.record_update(0, 1, 1, 1e-6))
        self.assertEqual(guard.record_update(1, 0, -1, 2), StopCode.TOLERANCE)

    # Verify emergency abort counts only completed updates.
    def test_emergency_abort_counts_only_completed_updates(self):
        guard = SolveGuard(_test_update_ceiling=2)
        for previous in range(2):
            guard.before_update()
            self.assertIsNone(guard.record_update(previous, previous + 1, 1, 1e-6))
        with self.assertRaises(NumericalAbort) as caught:
            guard.before_update()
        self.assertEqual(caught.exception.code, StopCode.SAFETY_LIMIT)
        self.assertEqual(guard.completed_updates, 2)
        with self.assertRaises(NumericalAbort):
            guard.record_update(2, 3, 1, 1e-6)
        self.assertEqual(EMERGENCY_UPDATE_CEILING, 10_000)
        for invalid in (0, -1, True, 1.5, 10_001):
            with self.assertRaises(ValueError):
                SolveGuard(_test_update_ceiling=invalid)

    # Verify invalid update does not count.
    def test_invalid_update_does_not_count(self):
        for previous, candidate, value in ((0, float("inf"), 1), (0, 1, float("nan")),
                                           (-1e308, 1e308, 1)):
            guard = SolveGuard()
            with self.assertRaises(NumericalAbort) as caught:
                guard.record_update(previous, candidate, value, 1e-6)
            self.assertEqual(caught.exception.code, StopCode.INVALID_UPDATE)
            self.assertEqual(guard.completed_updates, 0)

    # Verify evaluations and history are bounded.
    def test_evaluations_and_history_are_bounded(self):
        guard = SolveGuard()
        for _ in range(FUNCTION_EVALUATION_CEILING):
            guard.before_evaluation()
        with self.assertRaises(NumericalAbort):
            guard.before_evaluation()
        for previous in range(CYCLE_HISTORY_SIZE * 2):
            guard.record_update(previous, previous + 1, 1, 1e-6)
        self.assertEqual(len(guard._recent), CYCLE_HISTORY_SIZE)
        self.assertEqual(SolveGuard().evaluations, 0)


class ResultTests(unittest.TestCase):
    # Verify internal trace preserves public table schema.
    def test_internal_trace_preserves_public_table_schema(self):
        for method, row_type in (("secant", SecantStep), ("newton", NewtonStep)):
            self.assertEqual([field.name for field in fields(row_type)], [key for key, _ in EXPECTED_COLUMNS[method]])

    # Verify signed unrounded result and nullable failure.
    def test_signed_unrounded_result_and_nullable_failure(self):
        step = NewtonStep(0, 2, -1, 10, 2.1, 0.10000000000000009, False)
        result = SolverResult(2.1, -0.123456789012345, 1, False, StopCode.DOMAIN_ERROR,
                              "Next evaluation left the real domain.", (step,), step.error,
                              residual_quality(-0.123456789012345, 1e-6))
        self.assertEqual(asdict(result)["function_value"], -0.123456789012345)
        self.assertEqual(result.trace[0].error, 0.10000000000000009)
        empty = SolverResult(None, None, 0, False, StopCode.DOMAIN_ERROR, "No finite estimate.",
                             (), None, residual_quality(None, 1e-6))
        self.assertIsNone(empty.approximation)
        for patch in ({"converged": True}, {"approximation": float("inf")}, {"updates": 2}, {"terminal_step": -1}):
            with self.assertRaises(ValueError):
                replace(result, **patch)

    # Verify shared structured errors.
    def test_shared_structured_errors(self):
        for error in (ExpressionSyntaxError("Unexpected token", position=3), ExpressionDomainError("ln requires positive x")):
            self.assertIsInstance(error, ExpressionError)
            self.assertEqual(str(error), error.reason)
        self.assertEqual(ExpressionDomainError("Invalid domain").code, ExpressionErrorCode.DOMAIN)
        self.assertEqual(ExpressionSyntaxError("Invalid", position=3).position, 3)


if __name__ == "__main__":
    unittest.main()
