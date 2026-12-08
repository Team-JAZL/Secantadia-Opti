# Unrounded HTTP rows stay compatible with both presentation schemas.
import math
import unittest

from app import create_app
from app.services.solver_service import parse_solve_request, serialize_iteration_rows, solve_with_initial_points
from test_calculation_api import payload
from test_table_schemas import EXPECTED_COLUMNS


class IterationBindingTests(unittest.TestCase):
    # Prepare isolated fixtures for each regression.
    def setUp(self):
        self.client = create_app().test_client()

    # Calculate.
    def calculate(self, **kwargs):
        response = self.client.post("/api/solve", json=payload(**kwargs))
        self.assertEqual(response.status_code, 200)
        return response.json

    # Verify service and http rows match both schemas and raw recurrence.
    def test_service_and_http_rows_match_both_schemas_and_raw_recurrence(self):
        # Supply an independent numerical callable for this case.
        polynomial = lambda x: x**3 - 2*x - 5
        for method in EXPECTED_COLUMNS:
            with self.subTest(method=method):
                request = payload(source="x^3-2*x-5", method=method, x0=2, x1=3)
                raw, _, _ = solve_with_initial_points(parse_solve_request(request))
                rows = serialize_iteration_rows(raw)
                result = self.client.post("/api/solve", json=request).json
                keys = [key for key, _ in EXPECTED_COLUMNS[method]]
                self.assertEqual(result["rows"], rows)
                self.assertEqual(result["iterations"], len(rows))
                for index, row in enumerate(rows):
                    self.assertEqual(list(row), keys)
                    self.assertEqual(row["iteration"], index)
                    self.assertEqual(row["fxi"], polynomial(row["xi"]))
                    if method == "secant":
                        previous, candidate = row["xi1"], row["xi2"]
                        self.assertEqual(row["fxi1"], polynomial(previous))
                        expected = previous - row["fxi1"] * (previous-row["xi"]) / (row["fxi1"]-row["fxi"])
                    else:
                        previous, candidate = row["xi"], row["xi1"]
                        self.assertAlmostEqual(row["dfxi"], 3*previous**2-2, places=13)
                        expected = previous - row["fxi"]/row["dfxi"]
                    self.assertAlmostEqual(candidate, expected, places=14)
                    self.assertEqual(row["error"], abs(candidate-previous))
                    self.assertIs(row["withinTolerance"], row["error"] < 1e-6)
                self.assertEqual(result["root"], rows[-1]["xi2" if method == "secant" else "xi1"])
                self.assertEqual(result["functionValue"], polynomial(result["root"]))

    # Verify terminal exact root keeps false at tolerance equality.
    def test_terminal_exact_root_keeps_false_at_tolerance_equality(self):
        for method in EXPECTED_COLUMNS:
            with self.subTest(method=method):
                result = self.calculate(source="x-1", method=method, x0=0, x1=2, tolerance=1)
                self.assertEqual(result["stopCode"], "exact_zero")
                self.assertEqual(result["iterations"], 1)
                self.assertEqual(len(result["rows"]), 1)
                self.assertEqual(result["rows"][0]["error"], 1)
                self.assertIs(result["rows"][0]["withinTolerance"], False)
                self.assertEqual((result["root"], result["functionValue"]), (1, 0))

    # Verify all updates beyond fifty survive serialization.
    def test_all_updates_beyond_fifty_survive_serialization(self):
        for method, tolerance, count in (("secant", 1e-16, 76), ("newton", 1e-20, 67)):
            with self.subTest(method=method):
                result = self.calculate(source="x^2", method=method, tolerance=tolerance)
                rows = result["rows"]
                self.assertEqual(result["iterations"], count)
                self.assertEqual([row["iteration"] for row in rows], list(range(count)))
                self.assertEqual(result["root"], rows[-1]["xi2" if method == "secant" else "xi1"])
                self.assertGreater(rows[-1]["error"], 0)
                self.assertLess(rows[-1]["error"], tolerance)
                self.assertIs(rows[-1]["withinTolerance"], True)

    # Verify partial domain failure keeps last completed row and signed value.
    def test_partial_domain_failure_keeps_last_completed_row_and_signed_value(self):
        for method, x0 in (("secant", 1), ("newton", 2)):
            with self.subTest(method=method):
                result = self.calculate(source="sqrt(x)+x^2+1", method=method, x0=x0)
                self.assertFalse(result["converged"])
                self.assertEqual(result["stopCode"], "domain_error")
                self.assertGreater(result["iterations"], 0)
                self.assertEqual(result["iterations"], len(result["rows"]))
                self.assertEqual(result["root"], result["rows"][-1]["xi2" if method == "secant" else "xi1"])
                self.assertEqual(result["functionValue"], math.sqrt(result["root"])+result["root"]**2+1)


if __name__ == "__main__":
    unittest.main()
