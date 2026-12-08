# Independent symbolic rules, domain preservation, AST safety and work bounds.
from dataclasses import FrozenInstanceError
import math
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from app.math_engine.derivative import SymbolicDifferentiator, compile_derivative
from app.math_engine.derivative_evaluation import CompiledDerivative, DerivativeRestriction
from app.math_engine.errors import (
    DerivativeDomainError, ExpressionDomainError, ExpressionErrorCode,
    ExpressionResourceError, ExpressionSyntaxError, NondifferentiableError,
    UnsupportedDerivativeError,
)
from app.math_engine.expression_ast import Name, validate_ast
from app.math_engine.expression_parser import RestrictedExpressionParser
from app.math_engine.expressions import compile_expression
from app.services.expression_service import prepare_derivative, prepare_expression, sample_expression


# Derivative.
def derivative(source):
    return prepare_derivative(prepare_expression(source))


class SymbolicRuleTests(unittest.TestCase):
    # Verify reference values.
    def test_reference_values(self):
        cases = (
            ("x^3-x-2", 2, 11), ("x^2-2", 0, 0), ("sin(2x)", 0, 2),
            ("exp(x^2)", 1, 2 * math.e), ("ln(x)", 2, 0.5),
            ("log(x)", 10, 1 / (10 * math.log(10))), ("x/(x+1)", 1, 0.25),
            ("x^x", 2, 4 * (math.log(2) + 1)), ("sqrt(x)", 4, 0.25),
            ("5", 3, 0),
        )
        for source, x, expected in cases:
            with self.subTest(source=source):
                self.assertAlmostEqual(derivative(source)(x), expected)
        with self.assertRaises(NondifferentiableError):
            derivative("abs(x)")(0)
        with self.assertRaises(ExpressionDomainError):
            derivative("(x^2-1)/(x-1)")(1)

    # Verify all rules and compositions.
    def test_all_rules_and_compositions(self):
        cases = (
            ("x", 0, 1), ("-x", 2, -1), ("+x", -2, 1), ("--x", 2, 1),
            ("pi+e-7", -3, 0), ("x*x", -2, -4), ("2x+3x", 0, 5),
            ("cos(3x)", 0.2, -3 * math.sin(0.6)),
            ("tan(2x)", 0.1, 2 / math.cos(0.2)**2),
            ("ln(x^2+1)", -2, -4/5), ("log(2x)", 3, 1/(3 * math.log(10))),
            ("sqrt(2x+1)", 4, 1/3), ("abs(2x-1)", -2, -2),
            ("abs(2x-1)", 2, 2), ("x^-2", -2, 0.25),
            ("x^(1+2)", -2, 12), ("x^0.5", 4, 0.25),
            ("2^x", 3, 8 * math.log(2)), ("e^(x^2)", 1, 2 * math.e),
            ("(x+2)^(sin(x))", 0, math.log(2)),
            ("0^(x^2+1)", 0, 0), ("1^abs(x)", 0, 0),
            ("0", 1, 0), ("abs(0)", 0, 0), ("sqrt(0)", 0, 0),
            ("(-2)^3", 0, 0),
        )
        for source, x, expected in cases:
            with self.subTest(source=source):
                self.assertAlmostEqual(derivative(source)(x), expected)

    # Verify polynomials have no artificial zero singularities.
    def test_polynomials_have_no_artificial_zero_singularities(self):
        for source, expected in (("x", 1), ("x^1", 1), ("x^2", 0), ("x^3", 0),
                                 ("x^20", 0), ("(2x)^1", 2), ("(x-1)^0", 0)):
            with self.subTest(source=source):
                self.assertEqual(derivative(source)(0), expected)
        with self.assertRaises(ExpressionDomainError):
            derivative("x^0")(0)
        self.assertEqual(derivative("x^0")(2), 0)

    # Verify structurally proven nonnegative abs at zero.
    def test_structurally_proven_nonnegative_abs_at_zero(self):
        for source in ("abs(x^2)", "abs(x*x)", "abs(x^4+x^2)", "abs(+x^2)"):
            with self.subTest(source=source):
                compiled = derivative(source)
                self.assertEqual(compiled(0), 0)
        self.assertEqual(derivative("abs(x^2)")(-3), -6)
        for source in ("abs(x^3)", "abs(-x^2)", "sqrt(x^4)"):
            with self.subTest(source=source):
                with self.assertRaises(NondifferentiableError):
                    derivative(source)(0)

    # Verify central differences only as an independent test oracle.
    def test_central_differences_only_as_an_independent_test_oracle(self):
        cases = (
            ("x^3-x-2", (-2, 0, 2)), ("sin(2x)+cos(x)", (-1, 0.2, 2)),
            ("tan(x/2)", (-1, 0, 1)), ("exp(x^2)", (-0.5, 0.3, 1)),
            ("ln(x)+log(x)", (0.5, 2, 10)), ("x/(x+1)", (-2, 0, 1)),
            ("x^x", (0.5, 1, 2)), ("sqrt(x^2+1)", (-2, 0, 2)),
            ("abs(x-2)", (-1, 1, 3)), ("2^(sin(x))", (-1, 0, 2)),
        )
        step = 1e-5
        for source, xs in cases:
            function = prepare_expression(source)
            compiled = prepare_derivative(function)
            for x in xs:
                with self.subTest(source=source, x=x):
                    oracle = (function(x + step) - function(x - step)) / (2 * step)
                    self.assertTrue(math.isclose(compiled(x), oracle, rel_tol=2e-7, abs_tol=2e-7))


class DerivativeDomainTests(unittest.TestCase):
    # Verify original domain survives all reductions.
    def test_original_domain_survives_all_reductions(self):
        for source, x in (("(x^2-1)/(x-1)", 1), ("0*(1/x)", 0),
                          ("0*ln(x)", -1), ("sqrt(-1)", 0), ("1/0", 3),
                          ("0^0", 0), ("x^0", 0), ("(1/x)^0", 0),
                          ("1^ln(x)", -1), ("0^x", 0), ("0^x", -1),
                          ("(-8)^(1/3)", 0), ("tan(x)", math.pi/2),
                          ("exp(x)", 1000)):
            with self.subTest(source=source, x=x):
                with self.assertRaises(ExpressionDomainError) as caught:
                    derivative(source)(x)
                self.assertEqual(caught.exception.code, ExpressionErrorCode.DOMAIN)

    # Verify derivative failures have distinct codes.
    def test_derivative_failures_have_distinct_codes(self):
        for source in ("abs(x)", "sqrt(x)", "0*abs(x)"):
            with self.subTest(source=source):
                with self.assertRaises(NondifferentiableError) as caught:
                    derivative(source)(0)
                self.assertEqual(caught.exception.code, ExpressionErrorCode.NONDIFFERENTIABLE)
        with self.assertRaises(DerivativeDomainError) as caught:
            derivative("ln(x)")(1e-320)
        self.assertEqual(caught.exception.code, ExpressionErrorCode.DERIVATIVE_DOMAIN)
        self.assertEqual(derivative("x^2")(0), 0)

    # Verify unsupported power branches remain evaluable functions.
    def test_unsupported_power_branches_remain_evaluable_functions(self):
        for source, x in (("(-2)^x", 2), ("x^(x+1)", 0), ("x^1.5", 0),
                          ("0*((-2)^x)", 2), ("((-2)^x)^0", 2), ("1^((-2)^x)", 2)):
            with self.subTest(source=source):
                function = prepare_expression(source)
                self.assertTrue(math.isfinite(function(x)))
                with self.assertRaises(UnsupportedDerivativeError) as caught:
                    prepare_derivative(function)(x)
                self.assertEqual(caught.exception.code, ExpressionErrorCode.UNSUPPORTED_DERIVATIVE)
        function = prepare_expression("abs(x)")
        self.assertEqual(function(0), 0)
        self.assertEqual([sample.value for sample in sample_expression(function, (-1, 0, 1))], [1, 0, 1])

    # Verify invalid x is rejected even for zero derivatives.
    def test_invalid_x_is_rejected_even_for_zero_derivatives(self):
        for x in (True, "1", 1j, None, math.nan, math.inf, 10**1000):
            with self.subTest(x_type=type(x).__name__):
                with self.assertRaises(ExpressionDomainError):
                    derivative("5")(x)


class DerivativeCompilationTests(unittest.TestCase):
    # Verify uses ast once without reparsing and returns readable output.
    def test_uses_ast_once_without_reparsing_and_returns_readable_output(self):
        expression = prepare_expression("f(x)=sin(2x)")
        with patch.object(RestrictedExpressionParser, "parse", side_effect=AssertionError("reparsed")):
            compiled = SymbolicDifferentiator().differentiate(expression)
            self.assertEqual(compiled.source, expression.source)
            self.assertIn("cos", compiled.canonical)
            for x in (0, 0.5, 1):
                self.assertAlmostEqual(compiled(x), 2 * math.cos(2*x))
        validate_ast(compiled.ast)
        self.assertEqual(compile_expression(compiled.canonical)(1), compiled(1))
        with self.assertRaises(FrozenInstanceError):
            compiled.original = expression

    # Verify input and output ast validation.
    def test_input_and_output_ast_validation(self):
        with self.assertRaises(ExpressionSyntaxError):
            compile_derivative(SimpleNamespace(source="unsafe", ast=Name("eval")))
        with self.assertRaises(ExpressionSyntaxError):
            CompiledDerivative(prepare_expression("x"), SimpleNamespace(ast=Name("eval")))
        with self.assertRaises(UnsupportedDerivativeError):
            DerivativeRestriction("unknown", Name("x"))
        with self.assertRaises(UnsupportedDerivativeError):
            DerivativeRestriction([], Name("x"))
        function = prepare_expression("x")
        with self.assertRaises(ExpressionSyntaxError):
            CompiledDerivative(function, function, [])
        with self.assertRaises(ExpressionSyntaxError):
            CompiledDerivative(function, function, (object(),))

    # Verify derivative growth is bounded without rejecting input for other methods.
    def test_derivative_growth_is_bounded_without_rejecting_input_for_other_methods(self):
        function = prepare_expression("exp(" * 24 + "x" + ")" * 24)
        with self.assertRaises(ExpressionResourceError):
            prepare_derivative(function)
        self.assertIsNotNone(function.ast)

    # Verify restriction evaluation work is bounded too.
    def test_restriction_evaluation_work_is_bounded_too(self):
        original = prepare_expression("x^2")
        formula = prepare_expression("0")
        restriction = DerivativeRestriction("abs_nonzero", original.ast)
        with self.assertRaises(ExpressionResourceError):
            CompiledDerivative(original, formula, (restriction,) * 100)


if __name__ == "__main__":
    unittest.main()
