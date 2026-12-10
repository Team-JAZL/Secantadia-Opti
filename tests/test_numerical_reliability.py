# Phase 09 acceptance checks across arithmetic, solver and HTTP boundaries.
from dataclasses import asdict
import json
import math
import unittest
from unittest.mock import patch

from app import create_app
from app.math_engine.contracts import StopCode
from app.math_engine.errors import DerivativeDomainError
from app.math_engine.numerical_guards import (
    RESIDUAL_RELATIVE_WARNING_THRESHOLD, SolveGuard, residual_quality,
)
from app.services.expression_service import prepare_derivative, prepare_expression
from methods.newton_raphson import solve_newton
from test_calculation_api import payload


class ReliabilityApiTests(unittest.TestCase):
    # Prepare isolated fixtures for each regression.
    def setUp(self):
        self.client = create_app().test_client()

    # Calculate.
    def calculate(self, **kwargs):
        response = self.client.post("/api/solve", json=payload(**kwargs))
        self.assertEqual(response.status_code, 200, response.get_data(as_text=True))
        result = response.json
        # Also reject overflowing JSON exponents, which parse_constant misses.
        def check_finite(value):
            if isinstance(value, dict):
                for item in value.values():
                    check_finite(item)
            elif isinstance(value, list):
                for item in value:
                    check_finite(item)
            elif type(value) in (int, float):
                self.assertTrue(math.isfinite(value))
        check_finite(result)
        json.dumps(result, allow_nan=False)
        self.assertEqual(result["iterations"], len(result["rows"]))
        if result["rows"]:
            key = "xi1" if kwargs.get("method") == "newton" else "xi2"
            self.assertEqual(result["root"], result["rows"][-1][key])
            self.assertEqual(result["absoluteStep"], result["rows"][-1]["error"])
        else:
            self.assertIsNone(result["absoluteStep"])
        return result

    # Verify required abnormal cases never claim convergence.
    def test_required_abnormal_cases_never_claim_convergence(self):
        cases = [
            ("newton", "x^2+1", 0, 1, "zero_derivative", "different initial guess"),
            ("secant", "x^2+1", -1, 1, "zero_denominator", "distinct function values"),
            ("newton", "x^3-2x+2", 0, 1, "cycle", "repeated"),
        ]
        for method in ("secant", "newton"):
            for source, initial, code, message in (
                ("1/x", 0, "domain_error", "domain"),
                ("sqrt(x)", -1, "domain_error", "domain"),
                ("ln(x)", -1, "domain_error", "domain"),
                ("0*(1/x)", 0, "domain_error", "domain"),
                ("(x^2-1)/(x-1)", 1, "domain_error", "domain"),
                ("1e308*x", 10, "domain_error", "nonfinite"),
                ("exp(x)", -1000, "invalid_update", "underflow"),
            ):
                cases.append((method, source, initial, 2, code, message))
        for method, source, x0, x1, code, message in cases:
            with self.subTest(method=method, source=source):
                result = self.calculate(source=source, method=method, x0=x0, x1=x1)
                self.assertFalse(result["converged"])
                self.assertEqual(result["stopCode"], code)
                self.assertIn(message, result["stoppingReason"])
                self.assertEqual(result["iterations"], 2 if code == "cycle" else 0)

    # Verify loose step tolerance warns at every equation scale.
    def test_loose_step_tolerance_warns_at_every_equation_scale(self):
        for method in ("secant", "newton"):
            ratios = []
            for scale in ("1", "1e-20", "1e20", "-1e-20"):
                with self.subTest(method=method, scale=scale):
                    result = self.calculate(source=f"{scale}*(x^2-2)", method=method, tolerance=1)
                    quality = result["residualQuality"]
                    self.assertEqual(result["stopCode"], "tolerance")
                    self.assertTrue(result["converged"])
                    self.assertEqual(result["iterations"], 1)
                    self.assertEqual(quality["below_tolerance"], scale != "1e20")
                    self.assertFalse(quality["satisfactory"])
                    self.assertTrue(result["residualWarning"])
                    self.assertIn("residual", result["stoppingReason"])
                    self.assertAlmostEqual(quality["reference_scale"] / abs(float(scale)), 1 if method == "newton" else 2)
                    ratios.append(quality["relative_residual"])
            for ratio in ratios:
                self.assertAlmostEqual(ratio, .25 if method == "newton" else 1/9)

    # Verify large raw residual can pass the scale aware diagnostic.
    def test_large_raw_residual_can_pass_the_scale_aware_diagnostic(self):
        for method in ("secant", "newton"):
            result = self.calculate(source="1e200*(x^2-2)", method=method)
            self.assertTrue(result["converged"])
            self.assertFalse(result["residualQuality"]["below_tolerance"])
            self.assertTrue(result["residualQuality"]["satisfactory"])
            self.assertFalse(result["residualWarning"])

    # Verify internal safety abort preserves partial trace for both methods.
    def test_internal_safety_abort_preserves_partial_trace_for_both_methods(self):
        for method in ("secant", "newton"):
            target = f"methods.{'secant' if method == 'secant' else 'newton_raphson'}.SolveGuard"
            with self.subTest(method=method), patch(target, return_value=SolveGuard(_test_update_ceiling=1)):
                result = self.calculate(method=method)
            self.assertEqual(result["stopCode"], "safety_limit")
            self.assertFalse(result["converged"])
            self.assertEqual(result["iterations"], 1)
            self.assertEqual(result["functionValue"], result["root"]**2-2)
            self.assertIn("safety", result["stoppingReason"])
            self.assertIn("convergence was not established", result["stoppingReason"])
            self.assertNotIn("increase", result["stoppingReason"])

    # Verify derivative work abort is also a safety limit.
    def test_derivative_work_abort_is_also_a_safety_limit(self):
        result = self.calculate(source="tan(" * 24 + "x" + ")" * 24 + "+1", method="newton", x0=0)
        self.assertEqual(result["stopCode"], "safety_limit")
        self.assertFalse(result["converged"])
        self.assertEqual((result["root"], result["functionValue"], result["rows"]), (0, 1, []))

    # Verify long run and unrounded inclusive step boundary.
    def test_long_run_and_unrounded_inclusive_step_boundary(self):
        long = self.calculate(source="x^2", method="newton", tolerance=1e-20)
        self.assertEqual((long["stopCode"], long["iterations"], long["root"]), ("tolerance", 67, 2**-67))
        for method in ("secant", "newton"):
            boundary = self.calculate(source="x^2-2" if method == "newton" else "x^2+x-1",
                                      method=method, x0=2 if method == "newton" else 0, x1=1, tolerance=.5)
            self.assertEqual(boundary["rows"][0]["error"], .5)
            self.assertTrue(boundary["rows"][0]["withinTolerance"])
            self.assertEqual(boundary["iterations"], 1)
            self.assertEqual(boundary["stopCode"], "tolerance")
            self.assertIn("less than or equal to", boundary["stoppingReason"])
            self.assertIn("less than or equal to", boundary["columns"][-1]["title"])
            above = self.calculate(source="x^2-2" if method == "newton" else "x^2+x-1",
                                   method=method, x0=2 if method == "newton" else 0, x1=1,
                                   tolerance=math.nextafter(.5, 0))
            self.assertFalse(above["rows"][0]["withinTolerance"])
            self.assertGreater(above["iterations"], 1)
            exact = self.calculate(source="x-1", method=method, x0=0, x1=2, tolerance=1)
            self.assertEqual(exact["stopCode"], "exact_zero")
            self.assertTrue(exact["rows"][0]["withinTolerance"])

    # Verify derivative underflow is not misreported as a zero slope.
    def test_derivative_underflow_is_not_misreported_as_a_zero_slope(self):
        result = self.calculate(source="1+cos(1e-200*x)", method="newton", x0=1e-100)
        self.assertEqual(result["stopCode"], "derivative_domain_error")
        self.assertFalse(result["converged"])
        self.assertIn("underflow", result["stoppingReason"])
        self.assertEqual((result["root"], result["functionValue"], result["rows"]), (1e-100, 2, []))


class ReliabilityArithmeticTests(unittest.TestCase):
    # Verify warning threshold is strict and independent of step tolerance.
    def test_warning_threshold_is_strict_and_independent_of_step_tolerance(self):
        threshold = RESIDUAL_RELATIVE_WARNING_THRESHOLD
        for tolerance in (1e-30, 1):
            at = residual_quality(threshold, tolerance, reference_scale=1)
            below = residual_quality(math.nextafter(threshold, 0), tolerance, reference_scale=1)
            self.assertFalse(at.satisfactory)
            self.assertTrue(below.satisfactory)
        self.assertTrue(residual_quality(0, 1e-6, reference_scale=0).satisfactory)
        self.assertIsNone(residual_quality(None, 1e-6).satisfactory)
        self.assertIsNone(residual_quality(1, 1e-6).satisfactory)
        overflow = residual_quality(1e308, 1e-6, reference_scale=5e-324)
        self.assertFalse(overflow.satisfactory)
        self.assertIsNone(overflow.relative_residual)
        json.dumps(asdict(overflow), allow_nan=False)

    # Verify quotient underflow aborts before creating a stagnant row.
    def test_quotient_underflow_aborts_before_creating_a_stagnant_row(self):
        # Supply an independent numerical callable for this case.
        result = solve_newton(lambda x: 1e-300, lambda x: 1e300, x0=1, tolerance=1e-6)
        self.assertEqual(result.stop_code, StopCode.INVALID_UPDATE)
        self.assertFalse(result.converged)
        self.assertIn("underflow", result.reason)
        self.assertEqual((result.approximation, result.function_value, result.trace), (1, 1e-300, ()))
        json.dumps(asdict(result), allow_nan=False)

    # Verify checked derivative preserves ordinary evaluation and original domain.
    def test_checked_derivative_preserves_ordinary_evaluation_and_original_domain(self):
        derivative = prepare_derivative(prepare_expression("1+cos(1e-200*x)"))
        self.assertEqual(derivative(1e-100), 0)
        with self.assertRaisesRegex(DerivativeDomainError, "underflow"):
            derivative.evaluate_for_solver(1e-100)
        result = solve_newton(derivative.original, derivative, x0=1e-100, tolerance=1e-6)
        self.assertEqual(result.stop_code, StopCode.DERIVATIVE_DOMAIN_ERROR)


if __name__ == "__main__":
    unittest.main()
