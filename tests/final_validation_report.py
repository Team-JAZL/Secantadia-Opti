# Export reproducible full-precision numerical regression results from the live Flask boundary.
import csv
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import create_app
from validation_cases import CASES, case_payload, oracle_updates


# Collect the acceptance matrix and additional exact, long-run and failure outcomes.
def regression_rows():
    client = create_app().test_client()
    requests = []
    for case in CASES:
        for method in ("secant", "newton"):
            requests.append((case_payload(case, method), oracle_updates(case, method)))
    for method, expression, x0, x1, tolerance, count in (
        ("newton", "x^2", 1, 2, 1e-20, 67),
        ("secant", "x^2", 1, 2, 1e-16, 76),
        ("newton", "abs(x)", 0, 1, 1e-6, 0),
        ("secant", "sqrt(x)", 0, -1, 1e-6, 0),
        ("newton", "abs(x)+1", 0, 1, 1e-6, 0),
        ("secant", "abs(x)+1", 0, 1, 1e-6, 1),
        ("newton", "x^2+1", 0, 1, 1e-6, 0),
        ("secant", "x^2+1", -1, 1, 1e-6, 0),
        ("newton", "x^3-2*x+2", 0, 1, 1e-6, 2),
        ("newton", "exp(x)", -1000, 1, 1e-6, 0),
        ("newton", "x^2-2", 2, 1, .5, 2),
    ):
        parameters = {"x0": x0, "tolerance": tolerance}
        if method == "secant":
            parameters["x1"] = x1
        requests.append(({"expression": expression, "method": method, "parameters": parameters}, count))
    for payload, expected_count in requests:
        response = client.post("/api/solve", json=payload)
        if response.status_code != 200:
            raise AssertionError(response.get_data(as_text=True))
        result = response.json
        if result["iterations"] != expected_count:
            raise AssertionError((payload, expected_count, result["iterations"]))
        yield {"function": payload["expression"], "method": payload["method"],
               **payload["parameters"], "estimate": result["root"], "residual": result["functionValue"],
               "step": result["absoluteStep"], "updates": result["iterations"], "status": result["stopCode"]}


# Write an ignored CSV artifact without changing the tracked validation documentation.
def main():
    destination = ROOT / ".artifacts/final-regressions.csv"
    destination.parent.mkdir(exist_ok=True)
    rows = list(regression_rows())
    fields = ("function", "method", "x0", "x1", "tolerance", "estimate", "residual", "step", "updates", "status")
    with destination.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print(f"PASS: {len(rows)} numerical regression records written to {destination}")


if __name__ == "__main__":
    main()
