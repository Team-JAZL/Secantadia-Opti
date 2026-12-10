# Compile-once Newton integration and numerical termination semantics.
import inspect
import math
import unittest
from unittest.mock import patch

from app.math_engine.contracts import StopCode
from app.math_engine.numerical_guards import SolveGuard
from app.services.expression_service import prepare_derivative, prepare_expression
from app.services.solver_service import SolverRequestError, parse_solve_request, solve_newton
from methods.newton_raphson import solve_newton as newton_recurrence


# Solve.
def solve(source, x0, tolerance=1e-10):
    return solve_newton(parse_solve_request({
        "expression": source, "method": "newton",
        "parameters": {"x0": x0, "tolerance": tolerance},
    }))


class NewtonIntegrationTests(unittest.TestCase):
    # Verify symbolic derivative prepared once and used at each iterate.
    def test_symbolic_derivative_prepared_once_and_used_at_each_iterate(self):
        with patch("app.services.solver_service.prepare_expression", wraps=prepare_expression) as parser:
            with patch("app.services.solver_service.prepare_derivative", wraps=prepare_derivative) as compiler:
                result = solve("x^3-x-2", 2)
        self.assertTrue(result.converged)
        self.assertAlmostEqual(result.approximation, 1.5213797068045676)
        self.assertGreater(result.updates, 1)
        self.assertEqual(parser.call_count, 1)
        self.assertEqual(compiler.call_count, 1)
        self.assertEqual(result.updates, len(result.trace))
        for row in result.trace:
            self.assertAlmostEqual(row.dfxi, 3 * row.xi**2 - 1)
            self.assertEqual(row.xi1, row.xi - row.fxi / row.dfxi)
            self.assertEqual(row.error, abs(row.xi1 - row.xi))

    # Verify exact initial roots skip derivative compilation entirely.
    def test_exact_initial_roots_skip_derivative_compilation_entirely(self):
        with patch("app.services.solver_service.prepare_derivative", side_effect=AssertionError("unneeded derivative")):
            for source, x0 in (("x^2", 0), ("abs(x)", 0), ("sqrt(x)", 0), ("0", 3), ("(-2)^x-1", 0)):
                with self.subTest(source=source):
                    result = solve(source, x0)
                    self.assertEqual(result.stop_code, StopCode.EXACT_ZERO)
                    self.assertTrue(result.converged)
                    self.assertEqual(result.updates, 0)
                    self.assertEqual(result.trace, ())
                    self.assertIsNone(result.terminal_step)

    # Verify domain nondifferentiability unsupported and zero slope are distinct.
    def test_domain_nondifferentiability_unsupported_and_zero_slope_are_distinct(self):
        cases = (
            ("ln(x)", -1, StopCode.DOMAIN_ERROR),
            ("(x^2-1)/(x-1)", 1, StopCode.DOMAIN_ERROR),
            ("abs(x)+1", 0, StopCode.NONDIFFERENTIABLE),
            ("sqrt(x)+1", 0, StopCode.NONDIFFERENTIABLE),
            ("sqrt(x)-1", 0, StopCode.NONDIFFERENTIABLE),
            ("(-2)^x", 2, StopCode.UNSUPPORTED_DERIVATIVE),
            ("ln(x)+1000", 1e-320, StopCode.DERIVATIVE_DOMAIN_ERROR),
            ("x^2+1", 0, StopCode.ZERO_DERIVATIVE),
            ("5", 3, StopCode.ZERO_DERIVATIVE),
        )
        for source, x0, code in cases:
            with self.subTest(source=source):
                result = solve(source, x0)
                self.assertEqual(result.stop_code, code)
                self.assertFalse(result.converged)
                self.assertEqual(result.updates, 0)
                self.assertEqual(result.approximation, None if code == StopCode.DOMAIN_ERROR else x0)
                self.assertTrue(result.reason)

    # Verify inclusive absolute step tolerance.
    def test_inclusive_absolute_step_tolerance(self):
        at_boundary = solve("x^2-2", 2, 0.5)
        self.assertTrue(at_boundary.trace[0].withinTolerance)
        self.assertEqual(at_boundary.updates, 1)
        self.assertEqual(at_boundary.stop_code, StopCode.TOLERANCE)
        below_boundary = solve("x^2-2", 2, 0.5000001)
        self.assertEqual(below_boundary.stop_code, StopCode.TOLERANCE)
        self.assertEqual(below_boundary.updates, 1)
        self.assertEqual(below_boundary.terminal_step, 0.5)

    # Verify invalid candidate preserves last valid iterate.
    def test_invalid_candidate_preserves_last_valid_iterate(self):
        for source, x0, residual in (("ln(x)+10", 1, 10), ("ln(x)", 10, math.log(10))):
            with self.subTest(source=source):
                result = solve(source, x0)
                self.assertEqual(result.stop_code, StopCode.DOMAIN_ERROR)
                self.assertEqual(result.approximation, x0)
                self.assertEqual(result.function_value, residual)
                self.assertEqual(result.updates, 0)

    # Verify cycles stagnation and nonfinite updates do not converge.
    def test_cycles_stagnation_and_nonfinite_updates_do_not_converge(self):
        cycle = solve("x^3-2x+2", 0)
        self.assertEqual(cycle.stop_code, StopCode.CYCLE)
        self.assertEqual(cycle.updates, 2)
        # Supply an independent numerical callable for this case.
        stagnant = newton_recurrence(lambda x: 1, lambda x: 1, x0=1e20, tolerance=1e-6)
        self.assertEqual(stagnant.stop_code, StopCode.STAGNATION)
        invalid = solve("x+1e308", 1e308)
        self.assertEqual(invalid.stop_code, StopCode.DOMAIN_ERROR)
        # Supply an independent numerical callable for this case.
        overflow = newton_recurrence(lambda x: 1e308, lambda x: 0.1, x0=0, tolerance=1e-6)
        self.assertEqual(overflow.stop_code, StopCode.INVALID_UPDATE)
        self.assertEqual(overflow.updates, 0)
        for result in (cycle, stagnant, invalid, overflow):
            self.assertFalse(result.converged)

    # Verify resource stops do not count attempted updates.
    def test_resource_stops_do_not_count_attempted_updates(self):
        with patch("methods.newton_raphson.SolveGuard", return_value=SolveGuard(_test_update_ceiling=1)):
            result = solve("x^2-2", 2)
        self.assertEqual(result.stop_code, StopCode.SAFETY_LIMIT)
        self.assertEqual(result.updates, 1)
        self.assertEqual(result.approximation, 1.5)
        result = solve("tan(" * 24 + "x" + ")" * 24 + "+1", 0)
        self.assertEqual(result.stop_code, StopCode.SAFETY_LIMIT)
        self.assertEqual(result.updates, 0)
        self.assertFalse(result.converged)

    # Verify transcendental solve uses chain rule.
    def test_transcendental_solve_uses_chain_rule(self):
        result = solve("exp(2x)-3", 0.5)
        self.assertTrue(result.converged)
        self.assertAlmostEqual(result.approximation, math.log(3)/2)
        self.assertAlmostEqual(result.trace[0].dfxi, 2 * math.e)

    # Verify wrong method and extra solver parameters are rejected.
    def test_wrong_method_and_extra_solver_parameters_are_rejected(self):
        request = parse_solve_request({
            "expression": "x", "method": "secant",
            "parameters": {"x0": 1, "x1": 2, "tolerance": 1e-6},
        })
        with self.assertRaises(SolverRequestError):
            solve_newton(request)
        self.assertEqual(set(inspect.signature(newton_recurrence).parameters), {"function", "derivative", "x0", "tolerance"})
        for key in ("x1", "maxIterations", "max_iterations", "_test_update_ceiling", "budget"):
            with self.assertRaises(TypeError):
                # Supply an independent numerical callable for this case.
                newton_recurrence(lambda x: x, lambda x: 1, x0=1, tolerance=1e-6, **{key: 1})


if __name__ == "__main__":
    unittest.main()
