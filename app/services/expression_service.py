"""Future expression orchestration using math_engine's parser and differentiator.

Compile once per request and reuse prepared callables for evaluation/sampling.
Apply shared workload caps and handle ExpressionError consistently with solving.
"""
