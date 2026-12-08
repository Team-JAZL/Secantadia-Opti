# Graph-ready snapshots use one solve, original initial values and full precision.
import math
import unittest
from unittest.mock import patch

from app import create_app
from app.math_engine.expression_evaluation import CompiledFunction
from app.services.expression_service import prepare_derivative, prepare_expression
from app.services.solver_serialization import serialize_solver_result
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

    # Preserve fractional milliseconds and measure each submission independently.
    def test_computation_time_uses_nanosecond_differences_for_both_methods(self):
        for method in ("secant", "newton"):
            with self.subTest(method=method):
                base = 10**18
                with patch("app.services.solver_service.perf_counter_ns",
                           side_effect=[base, base + 1_234_567, base + 3_000_000, base + 4_000_000]) as clock:
                    first = self.calculate(method=method)
                    second = self.calculate(method=method)
                self.assertEqual(first["computationTimeMs"], 1.234567)
                self.assertEqual(second["computationTimeMs"], 1)
                self.assertEqual(clock.call_count, 4)
                self.assertEqual(first["root"], second["root"])

    # Include compilation and lazy differentiation but exclude graph-only work and serialization.
    def test_computation_timer_boundaries_are_shared_by_both_methods(self):
        for method in ("secant", "newton"):
            for initial_root in (False, True):
                with self.subTest(method=method, initial_root=initial_root):
                    snapshots = []
                    with patch("app.services.solver_service.prepare_expression", wraps=prepare_expression) as compiler, \
                         patch("app.services.solver_service.prepare_derivative", wraps=prepare_derivative) as derivative, \
                         patch.object(CompiledFunction, "evaluate_for_solver", autospec=True,
                                      side_effect=CompiledFunction.evaluate_for_solver) as evaluator, \
                         patch("app.services.calculation_service.serialize_solver_result", wraps=serialize_solver_result) as serializer:
                        # Snapshot work completed at each timer boundary without delaying the solver.
                        def clock():
                            snapshots.append((compiler.call_count, derivative.call_count,
                                              evaluator.call_count, serializer.call_count))
                            return len(snapshots) * 1_000_000

                        with patch("app.services.solver_service.perf_counter_ns", side_effect=clock):
                            result = self.calculate(method=method, source="x^2-1" if initial_root else "x^2-2")
                    self.assertEqual(snapshots[0], (0, 0, 0, 0))
                    self.assertEqual(snapshots[1][0], 1)
                    self.assertEqual(snapshots[1][1], int(method == "newton" and not initial_root))
                    self.assertGreater(snapshots[1][2], 0)
                    self.assertEqual(snapshots[1][3], 0)
                    extra_evaluations = int(method == "secant" and initial_root)
                    self.assertEqual(evaluator.call_count - snapshots[1][2], extra_evaluations)
                    self.assertEqual(result["computationTimeMs"], 1)
                    serializer.assert_called_once()

    # Return real finite durations even for immediate roots and unsuccessful solver outcomes.
    def test_computation_time_is_available_for_all_solver_outcomes(self):
        for method in ("secant", "newton"):
            for source, x0 in (("x^2-2", 1), ("x", 0), ("x^2+1", 0), ("ln(x)", -1)):
                with self.subTest(method=method, source=source):
                    duration = self.calculate(method=method, source=source, x0=x0)["computationTimeMs"]
                    self.assertIsInstance(duration, (int, float))
                    self.assertTrue(math.isfinite(duration))
                    self.assertGreater(duration, 0)


if __name__ == "__main__":
    unittest.main()
