# Phase 04 — Secant Method

## Implement `methods/secant.py`
Write a pure Python solver consuming a compiled real evaluator, finite `x0`, `x1` and positive finite `tolerance`. Do not accept a user-specified maximum iteration count. Use shared contracts and internal safeguards from phase 01. Secant is an open method; do not require opposite signs.

## Recurrence and stopping
```text
validate x0, x1, tolerance
f0 = evaluate(x0); if valid evaluated zero: return exact_root(x0, 0 rows)
f1 = evaluate(x1); if valid evaluated zero: return exact_root(x1, 0 rows)
if x0 == x1: return invalid_input
while true:
    check internal safety budget before update
    denominator = f1 - f0
    guard zero/cancellation and nonfinite arithmetic
    x2 = x1 - f1 * (x1 - x0) / denominator
    evaluate f2 = f(x2); guard invalid/nonfinite result
    error = abs(x2 - x1); guard nonfinite error
    append row with iteration = len(rows) before append
    if valid evaluated zero at x2: return exact_root
    if x2 == x1: return stagnation (not converged)
    if error < tolerance: return tolerance_reached with residual diagnostic
    if cycle detected: return cycle (not converged)
    x0, f0 = x1, f1
    x1, f1 = x2, f2
```
An internal ceiling or resource abort returns `safety_limit`, not success; preserve all completed rows and last valid estimate. No hardcoded limit such as 50 should truncate a normal solve. Check tolerance strictly, without rounding; do not use `abs(x2-x0)` or relative error. Exact evaluated zero is a floating-point result, not proof; detectable underflow must not be called an exact root.

## Row contract
Return the existing eight columns in their existing order via phase 07: `iteration`, `xi`, `xi1`, `fxi`, `fxi1`, `xi2`, `error`, `withinTolerance`. Store candidate f(x2) internally for residual and next iteration; do not add a table column. `withinTolerance = error < tolerance` even for exact-root termination. Zero-based rows count completed updates only.

## Requirements
- Cache f-values between updates. Prefer scale-aware denominator reliability checks, not the user's tolerance or blanket absolute cutoff. Use numerically stable arithmetic where practical and test scaled functions. Keep valid partial traces when the next candidate cannot be evaluated; never append invented values. Preserve signed residual `f(root)` and explicit convergence status. A tiny step can occur far from a true root; report suspicious residuals separately.
- No fallback to other methods, damping, bracket enforcement, artificial rows or hidden adjustment of user guesses. Exact initial roots produce zero updates. Distinct guesses are required unless the initial root shortcut applies. Evaluate x0 before x1 and document that order.

## Required tests
- `x^2-2`, guesses 1,2, tolerance 1e-6: first update 1.3333333333333333, error ~0.6666666666666667; second 1.4, error ~0.0666666666666667; root near sqrt(2).
- `x^3-2*x-5`, guesses 2,3, tolerance 1e-6: six updates, root ~2.094551481542327. Verify every row, final row inclusion and actual residual independently.
- Exact initial root at either guess, identical nonroot guesses, constant nonzero function, zero denominator (`x^2+1`, -1,1), invalid tolerance, domain errors, nonfinite arithmetic and scaled `1e-20*(x^2-2)`.
- Equality boundary: `error == tolerance` gives FALSE; use deterministic controlled evaluator/fixture for exact equality. Exercise internal safety abort with test-only injected budget; verify it is not available via user parameters. Include a convergent multiple-root or slow-convergence case requiring more than 50 updates with a sufficiently small achievable tolerance (derive/verify fixture independently).

## Acceptance
Run solver tests and report results. A normal calculation continues until strict tolerance or exact evaluated zero; abnormal termination is explicit and never masquerades as convergence.
