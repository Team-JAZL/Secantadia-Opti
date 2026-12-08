# Phase 03 — Symbolic differentiation for Newton-Raphson

Implement `app/math_engine/derivative.py` using the phase 02 expression representation. Expose differentiation through the expression service; do not put differentiation rules in `methods/newton_raphson.py`.

## Objective
Build a reusable derivative compiler from the validated expression AST, with exact symbolic rules for the supported differentiable grammar. Newton-Raphson must use this derivative rather than a hardcoded formula or a silent finite-difference approximation.

## Tasks
- Reuse phase 02 parser and approved math semantics. Differentiate w.r.t. x only; constants -> 0, x -> 1, sum/difference -> termwise, product -> u'v+uv', quotient -> (u'v-uv')/v^2, constant exponent -> n*u^(n-1)*u', and general power -> u^v*(v'*ln(u)+v*u'/u) on its valid real domain (normally u>0 for variable exponent). Special-case constant exponent 0/1 and constant bases where valid; do not introduce avoidable singularities for polynomials at x=0. Unsupported real branches return explicit derivative errors rather than misleading values.
- Chain rules: sin(u)->cos(u)u', cos(u)->-sin(u)u', tan(u)->u'/cos(u)^2, exp(u)->exp(u)u', ln(u)->u'/u, log10(u)->u'/(u ln(10)), sqrt(u)->u'/(2sqrt(u)), abs(u)->sign(u)u' where u!=0. At u=0, conservatively report nondifferentiable unless a supported symbolic proof establishes differentiability (e.g. abs(x^2)); document limitation. For other approved functions, implement and test a correct rule or return unsupported derivative status for Newton only. Secant must still accept valid evaluable nondifferentiable functions.
- Use existing vetted symbolic library if it supports the grammar safely; validate derivative AST/compiled output as carefully as input. Otherwise implement recursive rules and controlled simplification. Avoid domain-changing simplification; retain original expression validity check at each derivative evaluation. Prevent expression explosion with node/depth bounds. Expose a readable derivative representation (optional if UI has no space; show outside table only if appropriate) and a compiled real evaluator.
- Derivative domain failures and near-zero derivative are distinct. Evaluate f(x) first: exact root at a valid point can stop without derivative. Do not silently fall back to numeric differentiation. Numerical central differences can be used solely as a test oracle away from singularities.

## Required tests
| f(x) | x | f'(x) |
|---|---:|---:|
| `x^3-x-2` | 2 | 11 |
| `x^2-2` | 0 | 0 |
| `sin(2x)` | 0 | 2 |
| `exp(x^2)` | 1 | 2e |
| `ln(x)` | 2 | 0.5 |
| `log(x)` | 10 | 1/(10 ln 10), under base 10 |
| `x/(x+1)` | 1 | 0.25 |
| `x^x` | 2 | 4*(ln 2+1) |
| `sqrt(x)` | 4 | 0.25 |
| `abs(x)` | 0 | nondifferentiable |
| `5` | 3 | 0 |
| `(x^2-1)/(x-1)` | 1 | domain error |

## Acceptance
Symbolic derivative is generated once per Newton solve (or lazily only when an update is necessary), used at each current iterate, and independently tested. No UI or table schema changes.
