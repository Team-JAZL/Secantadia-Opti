# Independent value, domain, discontinuity and workload checks for phase 06.
import json
import math
import unittest
from unittest.mock import patch

from app import create_app
from app.math_engine.numerical_guards import SAMPLING_POINT_CEILING
from app.services.expression_service import evaluate_expression, prepare_expression
from app.services.sampling_service import parse_sample_request, sample_viewport


# Payload.
def payload(source, x_min=-3, x_max=3):
    return {"expression": source, "viewport": {"xMin": x_min, "xMax": x_max, "yMin": -4, "yMax": 4}}


# Points.
def points(source, x_min=-3, x_max=3):
    return sample_viewport(parse_sample_request(payload(source, x_min, x_max)))["series"][0]["points"]


class SamplingTests(unittest.TestCase):
    # Verify polynomial real values zero and single compilation.
    def test_polynomial_real_values_zero_and_single_compilation(self):
        with patch("app.services.sampling_service.prepare_expression", wraps=prepare_expression) as compiler:
            curve = points("x^2-2")
        compiler.assert_called_once_with("x^2-2")
        self.assertIn({"x": 0, "y": -2}, curve)
        self.assertNotIn(None, curve)
        for point in curve:
            self.assertEqual(point["y"], point["x"]**2-2)
        self.assertEqual([p["x"] for p in curve], sorted({p["x"] for p in curve}))

    # Verify unaligned poles are separated even for small amplitudes.
    def test_unaligned_poles_are_separated_even_for_small_amplitudes(self):
        cases = [("1/x", 0), ("1/(x-0.1234567)", .1234567),
                 ("1e-8/(x-0.1234567)", .1234567),
                 ("1/(x-0.1234567)^2", .1234567),
                 ("tan(x)", math.pi/2), ("tan(x)", -math.pi/2)]
        for source, pole in cases:
            with self.subTest(source=source, pole=pole):
                curve = points(source, -2.037, 2.113)
                self.assertIn(None, curve)
                previous = None
                for point in curve:
                    if previous is not None and point is not None:
                        self.assertFalse(previous["x"] < pole < point["x"], (source, previous, point))
                    previous = point

    # Verify domain gaps never become zero and empty domains are valid.
    def test_domain_gaps_never_become_zero_and_empty_domains_are_valid(self):
        for source, minimum, oracle in [("sqrt(x)", 0, math.sqrt), ("ln(x)", 0, math.log)]:
            with self.subTest(source=source):
                curve = points(source)
                self.assertIn(None, curve)
                for point in filter(None, curve):
                    self.assertGreaterEqual(point["x"], minimum)
                    if source == "ln(x)":
                        self.assertGreater(point["x"], 0)
                    self.assertEqual(point["y"], oracle(point["x"]))
                self.assertEqual(points(source, -3, -1), [None])
        self.assertEqual(points("sqrt(-1)"), [None])
        self.assertIn({"x": 0, "y": 0}, points("sqrt(x)"))

    # Verify evaluations refinement and output stay bounded.
    def test_evaluations_refinement_and_output_stay_bounded(self):
        for source in ("sin(2000*x)", "tan(200*x)", "1/x", "exp(x)"):
            with self.subTest(source=source):
                with patch("app.services.sampling_service.evaluate_expression", wraps=evaluate_expression) as evaluator:
                    curve = points(source)
                self.assertLessEqual(evaluator.call_count, SAMPLING_POINT_CEILING)
                self.assertEqual(len({call.args[1] for call in evaluator.call_args_list}), evaluator.call_count)
                self.assertLessEqual(len(curve), 2*SAMPLING_POINT_CEILING)
                self.assertTrue(all(p is None or all(math.isfinite(p[k]) for k in ("x", "y")) for p in curve))

    # Verify small and large valid viewports remain finite.
    def test_small_and_large_valid_viewports_remain_finite(self):
        for low, high in ((5e-324, 1e-323), (1e300, 1.01e300), (-1e307, 1e307)):
            curve = points("x", low, high)
            self.assertTrue(all(low <= p["x"] <= high and math.isfinite(p["y"]) for p in filter(None, curve)))


class SamplingHttpTests(unittest.TestCase):
    # Prepare isolated fixtures for each regression.
    def setUp(self):
        self.client = create_app().test_client()

    # Verify route returns json values and gaps.
    def test_route_returns_json_values_and_gaps(self):
        response = self.client.post("/api/sample", json=payload("1/x"))
        self.assertEqual(response.status_code, 200)
        self.assertIn(None, response.json["series"][0]["points"])
        self.assertNotIn("NaN", response.get_data(as_text=True))

    # Verify invalid syntax and untrusted viewports are json 400.
    def test_invalid_syntax_and_untrusted_viewports_are_json_400(self):
        cases = [None, [], {}, payload("sin("), payload("x"*513),
                 {**payload("x"), "samples": 1000000}]
        for key in ("xMin", "xMax", "yMin", "yMax"):
            for value in (None, True, "2", math.nan, math.inf, -math.inf, 10**1000):
                case = payload("x")
                case["viewport"][key] = value
                cases.append(case)
        for low, high in ((1, 1), (2, 1), (-1e308, 1e308)):
            cases.append(payload("x", low, high))
        cases += [{**payload("x"), "viewport": []}, {**payload("x"), "viewport": {"xMin": 0}}]
        for case in cases:
            with self.subTest(case=repr(case)[:150]):
                response = self.client.post("/api/sample", data=json.dumps(case), content_type="application/json")
                self.assertEqual(response.status_code, 400)
                self.assertIsInstance(response.json["error"], str)
                self.assertIn("code", response.json)
        for body, content_type in (("{bad", "application/json"), ("x", "text/plain")):
            self.assertEqual(self.client.post("/api/sample", data=body, content_type=content_type).status_code, 400)


if __name__ == "__main__":
    unittest.main()
