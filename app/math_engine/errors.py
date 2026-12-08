# Structured failures to be shared by parsing, both solvers and sampling.
from enum import Enum


class ExpressionErrorCode(str, Enum):
    SYNTAX = "expression_syntax"
    DOMAIN = "expression_domain"
    RESOURCE = "expression_resource"
    UNSUPPORTED_DERIVATIVE = "unsupported_derivative"
    DERIVATIVE_DOMAIN = "derivative_domain"
    NONDIFFERENTIABLE = "nondifferentiable"


class ExpressionError(ValueError):
    # Initialize the instance and its validated dependencies.
    def __init__(self, code: ExpressionErrorCode, reason: str, *, position: int | None = None):
        super().__init__(reason)
        self.code = code
        self.reason = reason
        self.position = position


class ExpressionSyntaxError(ExpressionError):
    # Initialize the instance and its validated dependencies.
    def __init__(self, reason: str, *, position: int | None = None):
        super().__init__(ExpressionErrorCode.SYNTAX, reason, position=position)


class ExpressionDomainError(ExpressionError):
    # Initialize the instance and its validated dependencies.
    def __init__(self, reason: str):
        super().__init__(ExpressionErrorCode.DOMAIN, reason)


class ExpressionUnderflowError(ExpressionDomainError):
    pass


class ExpressionResourceError(ExpressionError):
    # Initialize the instance and its validated dependencies.
    def __init__(self, reason: str):
        super().__init__(ExpressionErrorCode.RESOURCE, reason)


class DerivativeError(ExpressionError):
    pass


class DerivativeDomainError(DerivativeError):
    # Initialize the instance and its validated dependencies.
    def __init__(self, reason: str):
        super().__init__(ExpressionErrorCode.DERIVATIVE_DOMAIN, reason)


class NondifferentiableError(DerivativeError):
    # Initialize the instance and its validated dependencies.
    def __init__(self, reason: str):
        super().__init__(ExpressionErrorCode.NONDIFFERENTIABLE, reason)


class UnsupportedDerivativeError(DerivativeError):
    # Initialize the instance and its validated dependencies.
    def __init__(self, reason: str):
        super().__init__(ExpressionErrorCode.UNSUPPORTED_DERIVATIVE, reason)
