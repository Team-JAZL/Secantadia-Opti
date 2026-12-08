# Phase 05 — Newton–Raphson Method

## Implement `methods/newton_raphson.py`
Write a pure Python solver consuming a compiled f(x), a symbolic derivative evaluator (built lazily when needed), finite `x0`, and positive finite `tolerance`. Do not require x1 or a user-controlled iteration budget. Reuse phase 01 contracts and internal safeguards and phase 03 differentiation.

## Recurrence and stopping
```text
validate x0, tolerance
x = x0; fx = evaluate(x)
if valid evaluated zero: return exact_root(x, 0 rows)
compile validated symbolic derivative once
while true:
    check internal safety budget before update
    d = evaluate_derivative(x)
    guard undefined/zero derivative and nonfinite arithmetic
    xNext = x - fx / d
    fNext = evaluate(xNext); guard invalid/nonfinite result
    error = abs(xNext - x); guard nonfinite error
    append row with iteration = len(rows) before append
    if valid evaluated zero at xNext: return exact_root
    if xNext == x: return stagnation (not converged)
    if error < tolerance: return tolerance_reached with residual diagnostic
    if cycle detected: return cycle (not converged)
    x, fx = xNext, fNext
```
An internal resource/iteration ceiling abort returns `safety_limit` with completed trace and last valid estimate. Never stop simply because 50 iterations have elapsed. Use strict unrounded `error < tolerance`, not relative error or residual alone. A detectable underflow is not an exact root.

## Row contract
Preserve `iteration`, `xi`, `fxi`, `dfxi`, `xi1`, `error`, `withinTolerance` in this order. The derivative is evaluated at xi, not xi1. Store f(xNext) internally without introducing a table column. `withinTolerance = error < tolerance`; exact-root termination need not imply TRUE. Zero-based rows count completed updates only.

## Requirements
- Compile derivative once; reuse candidate function value on next update. Test exact initial roots before derivative generation/evaluation, including multiple roots and nondifferentiable zeros. Report unsupported or undefined derivative distinctly from zero derivative.
- Avoid arbitrary absolute derivative cutoffs that reject well-scaled equations. Check quotient and candidate finiteness; no silent finite-difference fallback, damping, backtracking or other method. Retain partial traces for invalid candidate evaluations; no NaN/Infinity in output. Report signed residual and quality separately, particularly for large tolerances or stagnation.

## Required tests
- `x^2-2`, x0=1, tol=1e-6: first update 1.5, f(x0)=-1, derivative 2, error 0.5; second 1.4166666666666667, error ~0.0833333333333333; root near sqrt(2).
- `x^3-2*x-5`, x0=2, tol=1e-6: four updates, root ~2.0945514815423265. Independently verify recurrence, derivative values and final residual.
- `x^2`, x0=0; `abs(x)`, x0=0: exact initial roots, zero updates. `x^2+1`, x0=0: zero derivative. `sqrt(x)-1`, x0=0: undefined derivative. `ln(x)`, x0=10: candidate outside domain; preserve valid trace.
- `x^3-2x+2`, x0=0: cycle/nonconvergence; no false success. `1e-20*(x^2-2)`, x0=1: scaled-function regression. Test invalid tolerances, equality boundary, stagnation and safety abort via test-only injected policy.
- `x^2`, x0=1, tol=1e-20: 67 updates with exact binary halving, last estimate 2^-67 and final step 2^-67 (strict tolerance); demonstrates continuation past the obsolete 50-iteration default. Do not use residual alone to stop early.

## Acceptance
Run derivative and solver tests. Both algorithms use the same stopping semantics but independent recurrences. No iteration-limit UI/API setting or fabricated successful result.
