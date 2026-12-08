# Phase 08 HTTP boundaries and the shared workspace result contract.
from copy import deepcopy
import json
import math
import unittest
from unittest.mock import patch

from app import create_app
from app.services.solver_serialization import validate_solver_response
from test_calculation_api import payload
from test_sampling import payload as sample_payload
from test_table_schemas import EXPECTED_COLUMNS


class IntegrationApiTests(unittest.TestCase):
    # Prepare isolated fixtures for each regression.
    def setUp(self):
        self.app = create_app()
        self.client = self.app.test_client()

    # Assert json error.
    def assert_json_error(self, response, status=400, field=None):
        self.assertEqual(response.status_code, status)
        self.assertEqual(response.mimetype, "application/json")
        self.assertIsInstance(response.json["error"], str)
        self.assertIsInstance(response.json["code"], str)
        if field is not None:
            self.assertEqual(response.json["field"], field)

    # Verify home static assets and blueprints remain available.
    def test_home_static_assets_and_blueprints_remain_available(self):
        self.assertEqual(self.client.get("/").status_code, 200)
        with self.client.get("/static/js/main.js") as response:
            self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.post("/api/sample", json=sample_payload("x^2-2")).status_code, 200)
        self.assert_json_error(self.client.get("/api/solve"), 405)
        self.assert_json_error(self.client.get("/api/missing"), 404)

    # Verify both methods include complete columns steps and diagnostics.
    def test_both_methods_include_complete_columns_steps_and_diagnostics(self):
        required = {"root", "functionValue", "iterations", "converged", "stoppingReason", "columns", "rows",
                    "stopCode", "absoluteStep", "residualWarning", "residualQuality", "initialPoints", "computationTimeMs"}
        for method in EXPECTED_COLUMNS:
            with self.subTest(method=method):
                response = self.client.post("/api/solve", json=payload(method=method))
                self.assertEqual(response.status_code, 200)
                result = response.json
                self.assertLessEqual(required, result.keys())
                self.assertEqual([column["key"] for column in result["columns"]], [key for key, _ in EXPECTED_COLUMNS[method]])
                self.assertEqual(result["columns"][-1]["label"], "0.000001")
                self.assertEqual(result["iterations"], len(result["rows"]))
                self.assertEqual(result["absoluteStep"], result["rows"][-1]["error"])
                self.assertIs(result["residualWarning"], False)
                self.assertAlmostEqual(result["root"], math.sqrt(2), places=14)
                json.dumps(result, allow_nan=False)

    # Verify tolerance headings use decimal and scientific notation.
    def test_tolerance_headings_use_decimal_and_scientific_notation(self):
        for tolerance, label in ((1.0, "1"), (1e-6, "0.000001"), (1.5e-7, "1.5e-7"), (1e20, "100000000000000000000"), (1e21, "1e+21")):
            with self.subTest(tolerance=tolerance):
                result = self.client.post("/api/solve", json=payload(source="x", x0=0, tolerance=tolerance)).json
                self.assertEqual(result["columns"][-1]["label"], label)

    # Verify exact equal guesses shortcut and nonroot field error.
    def test_exact_equal_guesses_shortcut_and_nonroot_field_error(self):
        result = self.client.post("/api/solve", json=payload(source="x^2-1", x0=1, x1=1)).json
        self.assertTrue(result["converged"])
        self.assertEqual(result["rows"], [])
        self.assertEqual(result["iterations"], 0)
        self.assertIsNone(result["absoluteStep"])
        self.assertEqual([point["role"] for point in result["initialPoints"]], ["x0", "x1"])
        self.assert_json_error(self.client.post("/api/solve", json=payload(x0=2, x1=2)), field="x1")

    # Verify algorithm failures are 200 and keep truthful partial results.
    def test_algorithm_failures_are_200_and_keep_truthful_partial_results(self):
        for method, x0 in (("secant", 1), ("newton", 2)):
            with self.subTest(method=method):
                response = self.client.post("/api/solve", json=payload(source="sqrt(x)+x^2+1", method=method, x0=x0))
                self.assertEqual(response.status_code, 200)
                result = response.json
                self.assertFalse(result["converged"])
                self.assertEqual(result["stopCode"], "domain_error")
                self.assertGreater(result["iterations"], 0)
                self.assertEqual(result["root"], result["rows"][-1]["xi2" if method == "secant" else "xi1"])
                self.assertEqual(result["absoluteStep"], result["rows"][-1]["error"])
        result = self.client.post("/api/solve", json=payload(source="ln(x)", method="newton", x0=-1)).json
        self.assertFalse(result["converged"])
        for key in ("root", "functionValue", "absoluteStep"):
            self.assertIsNone(result[key])
        warning = self.client.post("/api/solve", json=payload(source="exp(100*x)", method="newton", x0=0, tolerance=.1)).json
        self.assertTrue(warning["converged"])
        self.assertTrue(warning["residualWarning"])

    # Verify malformed and nonstandard json is rejected before services.
    def test_malformed_and_nonstandard_json_is_rejected_before_services(self):
        for route, service in (("solve", "app.routes.solver.calculate"), ("sample", "app.routes.expressions.parse_sample_request")):
            with patch(service) as calculation:
                for body, media in (("", "application/json"), ("{", "application/json"), ("{}", "text/plain"),
                                    ('{"x":NaN}', "application/json"), ('{"x":Infinity}', "application/json"),
                                    ('{"x":-Infinity}', "application/json")):
                    with self.subTest(route=route, body=body[:40]):
                        self.assert_json_error(self.client.post(f"/api/{route}", data=body, content_type=media))
                calculation.assert_not_called()
            self.assert_json_error(self.client.post(f"/api/{route}", data="[" * 1200 + "]" * 1200, content_type="application/json"))

    # Verify request size is bounded for both routes.
    def test_request_size_is_bounded_for_both_routes(self):
        for route in ("solve", "sample"):
            with self.subTest(route=route):
                self.assert_json_error(self.client.post(f"/api/{route}", data=" " * (self.app.config["MAX_CONTENT_LENGTH"] + 1), content_type="application/json"), 413)
        self.assert_json_error(self.client.post("/api/solve", json=payload(source="x" * 513)), field="expression")

    # Verify syntax errors preserve expression field code and offset.
    def test_syntax_errors_preserve_expression_field_code_and_offset(self):
        for route, body in (("solve", payload(source="sin(")), ("sample", sample_payload("sin("))):
            with self.subTest(route=route):
                response = self.client.post(f"/api/{route}", json=body)
                self.assert_json_error(response, field="expression")
                self.assertEqual(response.json["code"], "expression_syntax")
                self.assertEqual(response.json["position"], 4)

    # Verify numeric types fields and legacy budgets are rejected.
    def test_numeric_types_fields_and_legacy_budgets_are_rejected(self):
        for method in EXPECTED_COLUMNS:
            for key in payload(method=method)["parameters"]:
                for value in (True, False, "2", None, [], {}, math.nan, math.inf, -math.inf, 10**1000):
                    body = payload(method=method)
                    body["parameters"][key] = value
                    with self.subTest(method=method, key=key, value=repr(value)[:20]):
                        self.assert_json_error(self.client.post("/api/solve", data=json.dumps(body), content_type="application/json"))
            for key in ("maxIterations", "max_iterations", "iterationLimit", "budget", "unexpected"):
                for nested in (False, True):
                    body = payload(method=method)
                    (body["parameters"] if nested else body)[key] = 10
                    self.assert_json_error(self.client.post("/api/solve", json=body))
        body = payload(method="newton")
        body["parameters"]["x1"] = 2
        self.assert_json_error(self.client.post("/api/solve", json=body))
        for value in (0, -1, 1e-400):
            self.assert_json_error(self.client.post("/api/solve", json=payload(tolerance=value)), field="tolerance")

    # Verify corrupt internal snapshots cannot be serialized as results.
    def test_corrupt_internal_snapshots_cannot_be_serialized_as_results(self):
        result = self.client.post("/api/solve", json=payload()).json
        for duration in (-1, math.nan, math.inf, -math.inf, True, None, "1"):
            with self.subTest(duration=duration), self.assertRaises(ValueError):
                validate_solver_response({**result, "computationTimeMs": duration}, "secant")
        mutations = (
            # Corrupt one response field to verify the finite response contract.
            lambda data: data.update(root=None),
            # Corrupt one response field to verify the finite response contract.
            lambda data: data.update(iterations=data["iterations"] + 1),
            # Corrupt one response field to verify the finite response contract.
            lambda data: data.update(columns=[]),
            # Corrupt one response field to verify the finite response contract.
            lambda data: data.update(absoluteStep=100),
            # Corrupt one response field to verify the finite response contract.
            lambda data: data.update(residualWarning=True),
            # Corrupt one response field to verify the finite response contract.
            lambda data: data["rows"][0].update(xi=math.inf),
            # Corrupt one response field to verify the finite response contract.
            lambda data: data["rows"][0].update(withinTolerance="TRUE"),
            # Corrupt one response field to verify the finite response contract.
            lambda data: data["initialPoints"][0].update(y=math.nan),
        )
        keys = [key for key, _ in EXPECTED_COLUMNS["secant"]]
        result["rows"] = [{key: row[key] for key in keys} for row in result["rows"]]
        validate_solver_response(result, "secant")
        for mutate in mutations:
            broken = deepcopy(result)
            mutate(broken)
            with self.assertRaises(ValueError):
                validate_solver_response(broken, "secant")
        for value in (math.nan, math.inf, -math.inf):
            with self.assertRaises(ValueError):
                self.app.json.dumps({"value": value})


if __name__ == "__main__":
    unittest.main()
