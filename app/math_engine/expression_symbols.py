"""One exact, case-sensitive allowlist shared by lexer, AST and evaluator."""
import math
from types import MappingProxyType


CONSTANTS = MappingProxyType({"pi": math.pi, "e": math.e})
FUNCTIONS = MappingProxyType({
    "sin": math.sin, "cos": math.cos, "tan": math.tan, "exp": math.exp,
    "ln": math.log, "log": math.log10, "sqrt": math.sqrt, "abs": math.fabs,
})
CONSTANT_NAMES = frozenset(CONSTANTS)
FUNCTION_NAMES = frozenset(FUNCTIONS)
