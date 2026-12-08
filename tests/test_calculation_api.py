# Graph-ready snapshots use one solve, original initial values and full precision.
import math
import unittest
from unittest.mock import patch

from app import create_app
from app.math_engine.expression_evaluation import CompiledFunction
from app.services.expression_service import prepare_expression
from app.services.solver_service import solve_with_initial_points


# Payload.
def payload(source="x^2-2", method="secant", x0=1, x1=2, tolerance=1e-6):
    return {"expression": source, "method": method,
            "parameters": {"x0": x0, "tolerance": tolerance, **({"x1": x1} if method == "secant" else {})}}


class CalculationApiTests(unittest.TestCase):
    # Prepare isolated fixtures for each regression.
    def setUp(self):
        self.client = create_app().test_client()

    # Calculate.
    def calculate(self, **kwargs):
        response = self.client.post("/api/solve", json=payload(**kwargs))
        self.assertEqual(response.status_code, 200)
        return response.json

    # Verify initial points and root match the unrounded solve.
    def test_initial_points_and_root_match_the_unrounded_solve(self):
        for method in ("secant", "newton"):
            with self.subTest(method=method):
                with patch("app.services.solver_service.prepare_expression", wraps=prepare_expression) as compiler:
                    with patch.object(CompiledFunction, "evaluate_for_solver", autospec=True,
                                      side_effect=CompiledFunction.evaluate_for_solver) as evaluator:
                        result = self.calculate(method=method)
                compiler.assert_called_once_with("x^2-2")
                expected = result["iterations"] + 2 if method == "secant" else 3 * result["iterations"] + 1
                self.assertEqual(evaluator.call_count, expected)
                self.assertEqual(result["initialPoints"], [{"role": "x0", "x": 1, "y": -1}] +
                                 ([{"role": "x1", "x": 2, "y": 2}] if method == "secant" else []))
                self.assertAlmostEqual(result["root"], math.sqrt(2), places=14)
                self.assertEqual(result["root"], result["rows"][-1]["xi2" if method == "secant" else "xi1"])
                self.assertEqual(result["functionValue"], result["root"]**2-2)
                self.assertTrue(result["residualQuality"]["below_tolerance"])

    # Verify exact initial roots have markers without trace or derivative.
    def test_exact_initial_roots_have_markers_without_trace_or_derivative(self):
        with patch("app.services.solver_service.prepare_derivative", side_effect=AssertionError("Unneeded derivative")):
            newton = self.calculate(source="sqrt(x)", method="newton", x0=0)
        secant = self.calculate(source="x^2-1", x0=1, x1=2)
        second = self.calculate(source="x^2-1", x0=2, x1=1)
        for result in (newton, secant, second):
            self.assertEqual((result["root"], result["functionValue"], result["iterations"], result["rows"]),
                             (0 if result is newton else 1, 0, 0, []))
        self.assertEqual(newton["initialPoints"], [{"role": "x0", "x": 0, "y": 0}])
        self.assertEqual(secant["initialPoints"], [{"role": "x0", "x": 1, "y": 0}, {"role": "x1", "x": 2, "y": 3}])
        self.assertEqual(len(second["initialPoints"]), 2)

    # Verify failures and suspicious residual are not confirmed roots.
    def test_failures_and_suspicious_residual_are_not_confirmed_roots(self):
        failed = self.calculate(source="x^2+1", x0=-1, x1=1)
        self.assertFalse(failed["converged"])
        self.assertEqual(failed["stopCode"], "zero_denominator")
        self.assertEqual((failed["root"], failed["functionValue"]), (1, 2))
        domain = self.calculate(source="ln(x)", method="newton", x0=-1)
        self.assertFalse(domain["converged"])
        self.assertIsNone(domain["root"])
        self.assertEqual(domain["initialPoints"], [])
        suspicious = self.calculate(source="exp(100*x)", method="newton", x0=0, tolerance=.1)
        self.assertTrue(suspicious["converged"])
        self.assertFalse(suspicious["residualQuality"]["below_tolerance"])
        underflow = self.calculate(source="1e-400*x", x0=1, x1=2)
        self.assertFalse(underflow["converged"])
        self.assertNotEqual(underflow["stopCode"], "exact_zero")

    # Verify http boundary rejects invalid requests without solving.
    def test_http_boundary_rejects_invalid_requests_without_solving(self):
        for case in (None, [], {}, payload(source="sin("), {**payload(), "budget": 100},
                     {**payload(), "parameters": {**payload()["parameters"], "tolerance": 0}}):
            response = self.client.post("/api/solve", json=case)
            self.assertEqual(response.status_code, 400)
            self.assertIn("error", response.json)

    # Verify route calls the solver orchestrator once.
    def test_route_calls_the_solver_orchestrator_once(self):
        with patch("app.services.calculation_service.solve_with_initial_points", wraps=solve_with_initial_points) as solve:
            self.calculate()
        solve.assert_called_once()


if __name__ == "__main__":
    unittest.main()
