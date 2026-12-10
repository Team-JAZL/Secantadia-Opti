# Cross-check final HTTP traces against independent functions and literal recurrences.
import math
import unittest

from app import create_app
from test_table_schemas import EXPECTED_COLUMNS
from validation_cases import CASES, case_payload, oracle_updates


class FinalValidationTests(unittest.TestCase):
    # Create an isolated HTTP client for each regression.
    def setUp(self):
        self.client = create_app().test_client()

    # Compare unrounded values while permitting a few floating-point rounding differences.
    def assert_numeric(self, actual, expected):
        self.assertTrue(math.isclose(actual, expected, rel_tol=2e-12, abs_tol=2e-14), (actual, expected))

    # Validate every row, including the first two and terminal update, for both methods.
    def test_independent_function_and_recurrence_matrix(self):
        for case in CASES:
            for method in ("secant", "newton"):
                with self.subTest(expression=case.source, method=method):
                    response = self.client.post("/api/solve", json=case_payload(case, method))
                    self.assertEqual(response.status_code, 200, response.get_data(as_text=True))
                    result = response.json
                    self.assertTrue(result["converged"], result)
                    self.assertEqual(result["iterations"], oracle_updates(case, method))
                    self.assertEqual(result["iterations"], len(result["rows"]))
                    self.assertEqual([column["key"] for column in result["columns"]],
                                     [key for key, _ in EXPECTED_COLUMNS[method]])
                    previous = case.x0
                    current = case.x1 if method == "secant" else case.x0
                    for index, row in enumerate(result["rows"]):
                        self.assertEqual(set(row), {key for key, _ in EXPECTED_COLUMNS[method]})
                        self.assertEqual(row["iteration"], index)
                        self.assertEqual(row["xi"], previous if method == "secant" else current)
                        self.assert_numeric(row["fxi"], case.function(row["xi"]))
                        if method == "secant":
                            self.assertEqual(row["xi1"], current)
                            self.assert_numeric(row["fxi1"], case.function(current))
                            expected = current-case.function(current)*(current-previous)/(case.function(current)-case.function(previous))
                            candidate = row["xi2"]
                        else:
                            self.assert_numeric(row["dfxi"], case.derivative(current))
                            expected = current-case.function(current)/case.derivative(current)
                            candidate = row["xi1"]
                        self.assert_numeric(candidate, expected)
                        self.assertEqual(row["error"], abs(candidate-current))
                        self.assertIs(type(row["withinTolerance"]), bool)
                        self.assertEqual(row["withinTolerance"], row["error"] <= case.tolerance)
                        previous, current = current, candidate
                    self.assertEqual(result["root"], current)
                    self.assertEqual(result["functionValue"], case.function(current))
                    self.assertEqual(result["absoluteStep"], result["rows"][-1]["error"])
                    self.assertLess(abs(current-case.root), 2e-6)
                    if case.source == "x^3-2*x-5":
                        self.assertEqual(result["iterations"], 6 if method == "secant" else 4)

    # Check combinations whose syntax is valid but whose initial or candidate domain fails.
    def test_domain_and_nondifferentiable_combinations(self):
        cases = (
            ("sqrt(ln(x))-1", .5, .8, "domain_error", "domain_error"),
            ("ln(sqrt(x))", -1, -2, "domain_error", "domain_error"),
            ("1/(sin(x)-sin(x))", 1, 2, "domain_error", "domain_error"),
            ("sqrt(x)+1", 1, 4, "domain_error", "domain_error"),
            ("abs(x)+1", 0, 1, "zero_denominator", "nondifferentiable"),
            ("ln(x)+sqrt(-x)", 1, 2, "domain_error", "domain_error"),
            ("0*(1/ln(x))", 1, 2, "domain_error", "domain_error"),
        )
        for expression, x0, x1, secant_code, newton_code in cases:
            for method, code in (("secant", secant_code), ("newton", newton_code)):
                with self.subTest(expression=expression, method=method):
                    parameters = {"x0": x0, "tolerance": 1e-6}
                    if method == "secant":
                        parameters["x1"] = x1
                    response = self.client.post("/api/solve", json={"expression": expression, "method": method, "parameters": parameters})
                    self.assertEqual(response.status_code, 200)
                    self.assertFalse(response.json["converged"])
                    self.assertEqual(response.json["stopCode"], code)
                    self.assertEqual(response.json["iterations"], len(response.json["rows"]))

    # Reject malformed and unsafe compositions before either solver can run.
    def test_invalid_compositions_for_each_method(self):
        expressions = ("sin(cos(x)", "sqrt(x,1)", "ln()", "sinx+cos(x)", "exp(x);x",
                       "x.__class__", "__import__('os')", "sin(x)[0]", "x**2", "y=sin(x)=0")
        for expression in expressions:
            for method in ("secant", "newton"):
                with self.subTest(expression=expression, method=method):
                    parameters = {"x0": 1, "tolerance": 1e-6}
                    if method == "secant":
                        parameters["x1"] = 2
                    response = self.client.post("/api/solve", json={"expression": expression, "method": method, "parameters": parameters})
                    self.assertEqual(response.status_code, 400)
                    self.assertEqual(response.json["code"], "expression_syntax")


if __name__ == "__main__":
    unittest.main()
