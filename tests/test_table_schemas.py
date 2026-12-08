"""Lock the spreadsheet schemas before changing solver controls.

Run without a server: python -m unittest discover -s tests -p "test_*.py"
"""
from pathlib import Path
import re
import unittest


CONFIG = Path(__file__).resolve().parents[1] / "app/static/features/calculator/method-config.js"
EXPECTED_COLUMNS = {
    "secant": [
        ("iteration", "Iteration"), ("xi", "xᵢ"), ("xi1", "xᵢ₊₁"),
        ("fxi", "f(xᵢ)"), ("fxi1", "f(xᵢ₊₁)"), ("xi2", "xᵢ₊₂"),
        ("error", "|xᵢ₊₂ − xᵢ₊₁|"), ("withinTolerance", "Tolerance"),
    ],
    "newton": [
        ("iteration", "Iteration"), ("xi", "xᵢ"), ("fxi", "f(xᵢ)"),
        ("dfxi", "f′(xᵢ)"), ("xi1", "xᵢ₊₁"),
        ("error", "|xᵢ₊₁ − xᵢ|"), ("withinTolerance", "Tolerance"),
    ],
}


class TableSchemaTests(unittest.TestCase):
    def test_exact_method_keys_labels_and_order(self):
        source = CONFIG.read_text(encoding="utf-8")
        for method, expected in EXPECTED_COLUMNS.items():
            with self.subTest(method=method):
                block = re.search(rf"\b{method}:\s*\{{.*?iterationColumns: Object.freeze\(\[(.*?)\]", source, re.S)
                self.assertIsNotNone(block)
                columns = re.findall(r'\{ key: "([^"]+)", label: "([^"]+)"', block[1])
                self.assertEqual(columns, expected)


if __name__ == "__main__":
    unittest.main()
