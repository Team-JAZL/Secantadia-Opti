# Phase 09 — Numerical reliability and abnormal termination

## Implement
- Consolidate finite-real checks, structured domain/derivative/denominator errors and internal safety policy in `app/math_engine/numerical_guards.py`. Normal convergence is controlled by strict absolute step tolerance (`error < tolerance`), except exact evaluated zero. Do not add residual tolerance as a user setting, relative error stopping, fixed user iteration counts, silent damping or hidden changes to guesses. Report residual quality separately with a documented, scale-aware warning policy; small residual/step alone is not proof of a mathematical root.
- Keep one centralized, non-user-configurable emergency work ceiling (suggest 10,000 updates), bounded expression/sampling complexity and request size; use a server-side time/work guard as appropriate. Use a small injected policy only in tests. If safety budget expires, return `safety_limit`, `converged:false`, last valid estimate and partial trace; message explains the safety abort rather than implying tolerance was met. This is not a user-configurable stopping condition and must not truncate a valid run at 50. Do not instruct users to increase an iteration setting.
- Detect zero denominator and cancellation relative to f magnitudes in Secant; zero/undefined derivative in Newton. Avoid fixed absolute cutoffs that reject scaled equations. Check all intermediate and candidate values; guard nonfinite absolute differences, underflow, invalid powers, poles and overflow. Preserve original domain when simplifying. If evaluated zero is due to detectable underflow, flag it rather than claiming exact root. Detect repeated nonadjacent iterates/cycles without treating them as convergence. At candidate: exact evaluated zero first, then nonzero-residual stagnation, then strict step tolerance, then cycle detection before continuing. Never force fabricated final row on failure.
- Keep failure output finite or null; map codes to actionable text (change guesses, inspect domain or use feasible tolerance). No success marker for abnormal termination. Bound resources for hostile expressions; never evaluate raw user input as executable code, allow arbitrary library symbols or inject HTML. Validate graph gaps and request races.

## Required tests
| Case | Expected |
|---|---|
| Newton `x^2+1`, x0=0 | zero derivative |
| Secant `x^2+1`, -1,1 | zero denominator |
| Newton `x^3-2x+2`, x0=0 | cycle or safety abort, never accepted root |
| `1e-20*(x^2-2)` | no spurious absolute cutoff |
| `1/x`, `sqrt(x)`, `ln(x)` | domain errors/gaps |
| `1e308*x` at 10 | explicit nonfinite failure |
| `exp(x)` at -1000 | detect/describe underflow limitation |
| Newton `x^2`, x0=1, tol=1e-20 | 67 updates; no premature 50-update stop |
| Newton `x^2-2`, x0=1, tol=1 | tolerance met but residual warning according to policy |
| deterministic exact equality of step and tolerance | FALSE, continue unless another valid stop applies |
| injected small internal budget | `safety_limit`, valid partial trace, no public budget option |
| repeated iterate with nonzero residual | stagnation, not success |

## Acceptance
No unsafe code execution, unbounded requests, silent domain coercion, misleading convergence or user-facing iteration-limit setting. Tests cover abnormal termination and legitimate long-running convergence.
