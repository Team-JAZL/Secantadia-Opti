"""Structured failures to be shared by parsing, both solvers and sampling."""
from enum import Enum


class ExpressionErrorCode(str, Enum):
    SYNTAX = "expression_syntax"
    DOMAIN = "expression_domain"
    RESOURCE = "expression_resource"
    UNSUPPORTED_DERIVATIVE = "unsupported_derivative"


class ExpressionError(ValueError):
    def __init__(self, code: ExpressionErrorCode, reason: str, *, position: int | None = None):
        super().__init__(reason)
        self.code = code
        self.reason = reason
        self.position = position


class ExpressionSyntaxError(ExpressionError):
    def __init__(self, reason: str, *, position: int | None = None):
        super().__init__(ExpressionErrorCode.SYNTAX, reason, position=position)


class ExpressionDomainError(ExpressionError):
    def __init__(self, reason: str):
        super().__init__(ExpressionErrorCode.DOMAIN, reason)


class ExpressionResourceError(ExpressionError):
    def __init__(self, reason: str):
        super().__init__(ExpressionErrorCode.RESOURCE, reason)
