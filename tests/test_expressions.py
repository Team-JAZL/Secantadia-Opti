# Grammar, security, domain and workload regressions for the shared compiler.
from dataclasses import FrozenInstanceError
import itertools
import math
import subprocess
import sys
import unittest
from unittest.mock import patch

from app.math_engine.errors import (
    ExpressionDomainError, ExpressionError, ExpressionErrorCode,
    ExpressionResourceError, ExpressionSyntaxError,
)
from app.math_engine.expression_ast import Binary, Call, Name, Number, Unary, validate_ast
from app.math_engine.expression_evaluation import CompiledFunction, TAN_POLE_COSINE_TOLERANCE
from app.math_engine.expression_parser import RestrictedExpressionParser
from app.math_engine.expressions import compile_expression
from app.math_engine.numerical_guards import (
    EXPRESSION_DEPTH_CEILING, EXPRESSION_LENGTH_CEILING, EXPRESSION_NODE_CEILING,
    EXPRESSION_TOKEN_CEILING, SAMPLING_POINT_CEILING,
)
from app.services.expression_service import evaluate_expression, prepare_expression, sample_expression


class GrammarTests(unittest.TestCase):
    # Verify reference examples and implicit products.
    def test_reference_examples_and_implicit_products(self):
        cases = (
            ("f(x)=2x²−3x+1", 2, 3), ("3(x+1)", 2, 9),
            ("(x+1)(x-1)", 3, 8), ("2sin(x)", 0, 0),
            ("-x^2", -2, -4), ("(-x)^2", -2, 4),
            ("2^3^2", 0, 512), ("2^-3", 0, 0.125),
            ("1e-3*x", 2, 0.002), ("ln(e)", 0, 1), ("log(100)", 0, 2),
            ("x(x+1)", 2, 6), ("2π", 0, 2 * math.pi), ("2 pi", 0, 2 * math.pi),
            ("2exp(x)", 0, 2), ("2/3x", 6, 4), ("2/(3x)", 2, 1/3),
            ("8/4/2", 0, 1), ("8-4-2", 0, 2), ("-2^-2", 0, -0.25),
            ("2^--3", 0, 8), ("x+-2", 3, 1), ("--x", 3, 3),
            ("sin(x)cos(x)", math.pi/4, 0.5), ("(x+1)2", 2, 6),
            ("0", 10, 0), ("-7", 0, -7), ("e", 0, math.e),
            ("cos(pi)", 0, -1), ("tan(pi/4)", 0, 1),
            ("exp(1)", 0, math.e), ("sqrt(9)", 0, 3), ("abs(-x)", -2, 2),
            (".5x+1.", 2, 2), ("1E+2*x", 2, 200), ("1.e-3x", 2, 0.002),
        )
        for source, x, expected in cases:
            with self.subTest(source=source):
                self.assertAlmostEqual(compile_expression(source)(x), expected)

    # Verify supported normalization and original source.
    def test_supported_normalization_and_original_source(self):
        cases = (
            ("  f ( x ) = 2×x³ − 3·x ÷ 2  ", 2, 13),
            (" y = x² ", -2, 4), ("x¹²", 2, 4096),
            ("x⁻²", 2, 0.25), ("x⁺³", 2, 8), ("x⁰", 2, 1),
            ("x²³", 1, 1), ("2\t x\n+1", 3, 7),
        )
        for source, x, expected in cases:
            with self.subTest(source=source):
                expression = compile_expression(source)
                self.assertEqual(expression.source, source)
                self.assertEqual(expression(x), expected)
                self.assertNotIn("×", expression.canonical)
                self.assertNotIn("−", expression.canonical)

    # Verify canonical reparse preserves precedence and domain.
    def test_canonical_reparse_preserves_precedence_and_domain(self):
        for source in ("-x^2", "(-x)^2", "2^3^2", "2^-3", "2/3x", "1e-3*x",
                       "f(x)=2x²−3x+1", "2exp(x)", "ln(e)", "log(100)"):
            with self.subTest(source=source):
                expression = compile_expression(source)
                recompiled = compile_expression(expression.canonical)
                self.assertEqual(recompiled.canonical, expression.canonical)
                for x in (-2, 0, 3):
                    self.assertEqual(recompiled(x), expression(x))
        hole = compile_expression("(x^2-1)/(x-1)")
        with self.assertRaises(ExpressionDomainError):
            compile_expression(hole.canonical)(1)

    # Verify malformed or unsupported input is rejected.
    def test_malformed_or_unsupported_input_is_rejected(self):
        invalid = (
            "", " ", "f(x)=", "x+", "2**x", "sin()", "()", "2 3", "y+1", "x=2",
            "x;alert(1)", "constructor.constructor(1)", "sinx", "xy", "xsin(x)",
            "sin x", "sin(x,2)", "log(100,10)", "sqrt(1,2)", "sin", "2pi2", "xπ",
            "F(x)=x", "X+1", "Sin(x)", "PI", "nan", "inf", "1e999", "1e", "2e",
            "1e-", "1E+", "1e2e3", "1.2.3", "2..3", ".", ".e2", "1e-3.2",
            "[x]", "x[0]", "{x:1}", "'x'", '"x"', "x.foo", "x//2", "x%2", "x!",
            "x|2", "x&2", "x<2", "x==2", "x:=2", "x\\2", "x@2", "x\x00+1",
            "__import__('os')", "lambda x:x", "x if x else 0", "True", "None",
            "y=x=2", "f(x)=y=x", "x+y=0", "y=f(x)=x", "f(y)=y", "z=2",
            "(x", "x)", "x(,)", "x^^2", "2/*x", "x⁻", "x²⁻³", "x⁺⁺²", "xⁿ",
            "１+x", "χ+1", "√x", "abs|x|",
        )
        for source in invalid:
            with self.subTest(source=source):
                with self.assertRaises(ExpressionSyntaxError) as caught:
                    compile_expression(source)
                self.assertEqual(caught.exception.code, ExpressionErrorCode.SYNTAX)
                self.assertTrue(caught.exception.reason)
        for source in (None, 1, True, [], {}):
            with self.subTest(source=source):
                with self.assertRaises(ExpressionSyntaxError):
                    compile_expression(source)

    # Verify error positions refer to raw input after normalization.
    def test_error_positions_refer_to_raw_input_after_normalization(self):
        for source, character in (("  f(x)= x² + @", "@"), (" y = 2×x + y", "y"), ("x²+z", "z")):
            with self.subTest(source=source):
                with self.assertRaises(ExpressionSyntaxError) as caught:
                    compile_expression(source)
                self.assertEqual(caught.exception.position, source.rindex(character))
        source = "  f(x)= x² +   "
        with self.assertRaises(ExpressionSyntaxError) as caught:
            compile_expression(source)
        self.assertEqual(caught.exception.position, len(source.rstrip()))


class DomainTests(unittest.TestCase):
    # Verify valid syntax is independent of point domain.
    def test_valid_syntax_is_independent_of_point_domain(self):
        cases = (
            ("sqrt(x)", -1), ("ln(x)", 0), ("log(x)", -1),
            ("(x^2-1)/(x-1)", 1), ("1/x", 0), ("1/x", -0.0),
            ("0^0", 0), ("0^-1", 0), ("(-2)^.5", 0), ("(-8)^(1/3)", 0),
            ("exp(x)", 1000), ("x*x", 1e308), ("x+x", 1e308),
            ("1e308/1e-308", 0), ("1e308^2", 0), ("2^(2^100)", 0),
            ("0*(1/x)", 0), ("sqrt(-1)^0", 0), ("0*exp(1000)", 0),
        )
        for source, x in cases:
            with self.subTest(source=source, x=x):
                expression = compile_expression(source)
                with self.assertRaises(ExpressionDomainError) as caught:
                    expression(x)
                self.assertEqual(caught.exception.code, ExpressionErrorCode.DOMAIN)
                self.assertTrue(caught.exception.reason)
        for source, x, value in (("sqrt(x)", 4, 2), ("ln(x)", math.e, 1),
                                 ("(-2)^3", 0, -8), ("(-2)^-3", 0, -0.125),
                                 ("0^2", 0, 0), ("sqrt(0)", 0, 0), ("exp(-1000)", 0, 0)):
            self.assertAlmostEqual(compile_expression(source)(x), value)

    # Verify tan poles and nearby finite values.
    def test_tan_poles_and_nearby_finite_values(self):
        expression = compile_expression("tan(x)")
        for pole in (-3 * math.pi/2, -math.pi/2, math.pi/2, 3 * math.pi/2):
            for delta in (0, TAN_POLE_COSINE_TOLERANCE / 4):
                with self.subTest(pole=pole, delta=delta):
                    with self.assertRaises(ExpressionDomainError):
                        expression(pole + delta)
        for x in (0, math.pi/4, math.pi/2 - 1e-8, math.pi/2 + 1e-8):
            self.assertEqual(expression(x), math.tan(x))

    # Verify only finite numeric x even for constants.
    def test_only_finite_numeric_x_even_for_constants(self):
        for source in ("x", "0", "7"):
            expression = compile_expression(source)
            for x in (True, None, "2", [], {}, 1j, math.nan, math.inf, -math.inf, 10**1000):
                with self.subTest(source=source, x_type=type(x).__name__):
                    with self.assertRaises(ExpressionDomainError):
                        expression(x)
        self.assertEqual(compile_expression("x")(-0.125), -0.125)

    # Verify solver underflow checks preserve ordinary evaluation.
    def test_solver_underflow_checks_preserve_ordinary_evaluation(self):
        for source in ("exp(-1000)", "1e-300*1e-300", "1e-300/1e300", "2^-2000", "1e-999"):
            with self.subTest(source=source):
                expression = compile_expression(source)
                self.assertEqual(expression(1), 0)
                self.assertEqual(evaluate_expression(expression, 1), 0)
                self.assertEqual(sample_expression(expression, [1])[0].value, 0)
                with self.assertRaises(ExpressionDomainError) as caught:
                    expression.evaluate_for_solver(1)
                self.assertIn("underflow", caught.exception.reason)
        for source in ("x-x", "0*x", "x^2", "0e-999"):
            self.assertEqual(compile_expression(source).evaluate_for_solver(0), 0)


class WorkloadAndAstTests(unittest.TestCase):
    # Verify raw length is checked before trimming.
    def test_raw_length_is_checked_before_trimming(self):
        self.assertEqual(compile_expression("x" + " " * (EXPRESSION_LENGTH_CEILING - 1))(2), 2)
        for source in ("x" + " " * EXPRESSION_LENGTH_CEILING, " " * (EXPRESSION_LENGTH_CEILING + 1)):
            with self.assertRaises(ExpressionResourceError):
                compile_expression(source)

    # Verify token count includes implicit products.
    def test_token_count_includes_implicit_products(self):
        for source in ("+".join(["1"] * (EXPRESSION_TOKEN_CEILING // 2 + 1)), "2x " * 65):
            with self.assertRaises(ExpressionResourceError) as caught:
                compile_expression(source)
            self.assertIn("tokens", caught.exception.reason)

    # Verify parse nesting signs powers and ast depth are bounded.
    def test_parse_nesting_signs_powers_and_ast_depth_are_bounded(self):
        self.assertEqual(compile_expression("(" * 31 + "x" + ")" * 31)(2), 2)
        self.assertEqual(compile_expression("+".join(["x"] * 32))(1), 32)
        for source in ("(" * 32 + "x" + ")" * 32, "-" * 32 + "x", "^".join(["2"] * 33),
                       "+".join(["x"] * 33), "sin(" * 32 + "x" + ")" * 32):
            with self.subTest(source=source):
                with self.assertRaises(ExpressionResourceError):
                    compile_expression(source)

    # Verify ast validation rejects unapproved shapes and names.
    def test_ast_validation_rejects_unapproved_shapes_and_names(self):
        for node in (object(), Name("y"), Name("sin"), Name([]), Call([], Number(1.0)),
                     Unary([], Number(1.0)), Binary([], Number(1.0), Number(2.0)), Call("eval", Number(1.0)),
                     Call("sin", ()), Unary("~", Number(1.0)), Binary("%", Number(1.0), Number(2.0)),
                     Binary("+", Number(1.0), object()), Number(True), Number(math.inf)):
            with self.subTest(node=node):
                with self.assertRaises(ExpressionSyntaxError):
                    validate_ast(node)
        node = Name("x")
        for _ in range(EXPRESSION_DEPTH_CEILING):
            node = Unary("-", node)
        with self.assertRaises(ExpressionResourceError):
            validate_ast(node)
        node = Number(1.0)
        for _ in range(8):
            node = Binary("+", node, node)
        self.assertEqual(EXPRESSION_NODE_CEILING, 256)
        with self.assertRaises(ExpressionResourceError):
            validate_ast(node)

    # Verify compiled tree is immutable and reusable.
    def test_compiled_tree_is_immutable_and_reusable(self):
        parser = RestrictedExpressionParser()
        expression = parser.parse("exp(x)+x")
        for x in (-2, 0, 2, 3):
            self.assertEqual(expression(x), math.exp(x) + x)
        with self.assertRaises(FrozenInstanceError):
            expression.source = "x"
        with self.assertRaises(FrozenInstanceError):
            expression.ast.operator = "-"
        self.assertEqual(parser.parse("x^2")(3), 9)

    # Verify direct construction validates before evaluation.
    def test_direct_construction_validates_before_evaluation(self):
        with self.assertRaises(ExpressionSyntaxError):
            CompiledFunction("unsupported", Name("open"))
        expression = CompiledFunction("negative literal base", Binary("^", Number(-2.0), Number(2.0)))
        self.assertEqual(compile_expression(expression.canonical)(0), expression(0))

    # Verify foundation and compiler import orders.
    def test_foundation_and_compiler_import_orders(self):
        for module in ("app.math_engine.contracts", "app.math_engine.numerical_guards",
                       "app.math_engine.expression_parser", "app.services.expression_service"):
            result = subprocess.run(
                [sys.executable, "-c", f"import {module}; from app.math_engine.expressions import compile_expression; assert compile_expression('2x')(3) == 6"],
                capture_output=True, text=True, check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)


class ServiceTests(unittest.TestCase):
    # Verify prepare once evaluate and sample with same compiled expression.
    def test_prepare_once_evaluate_and_sample_with_same_compiled_expression(self):
        with patch("app.services.expression_service.compile_expression", wraps=compile_expression) as compiler:
            expression = prepare_expression("sqrt(x)")
            self.assertEqual(evaluate_expression(expression, 9), 3)
            points = sample_expression(expression, iter((-1, 0, 4)))
            self.assertEqual(compiler.call_count, 1)
        self.assertEqual([point.value for point in points], [None, 0, 2])
        self.assertEqual(points[0].error_code, ExpressionErrorCode.DOMAIN)
        self.assertIn("nonnegative", points[0].reason)
        self.assertIsNone(points[1].error_code)
        self.assertEqual([point.x for point in points], [-1, 0, 4])

    # Verify domain errors match single evaluation and samples.
    def test_domain_errors_match_single_evaluation_and_samples(self):
        expression = prepare_expression("(x^2-1)/(x-1)")
        with self.assertRaises(ExpressionError) as caught:
            evaluate_expression(expression, 1)
        samples = sample_expression(expression, (0, 1, 2))
        self.assertEqual(samples[1].reason, caught.exception.reason)
        self.assertEqual(samples[1].error_code, caught.exception.code)
        self.assertEqual([sample.value for sample in samples], [1, None, 3])

    # Verify sampling caps infinite iterables and invalid x.
    def test_sampling_caps_infinite_iterables_and_invalid_x(self):
        expression = prepare_expression("x")
        self.assertEqual(len(sample_expression(expression, range(SAMPLING_POINT_CEILING))), SAMPLING_POINT_CEILING)
        with self.assertRaises(ExpressionResourceError):
            sample_expression(expression, itertools.repeat(0))
        for x in (math.nan, math.inf, True, "2"):
            with self.assertRaises(ExpressionDomainError):
                sample_expression(expression, (x,))
        self.assertEqual(sample_expression(expression, ()), ())


if __name__ == "__main__":
    unittest.main()
