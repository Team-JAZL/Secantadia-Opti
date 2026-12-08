# Numerical reliability and abnormal termination

This implements [Phase 09](../references/09_numerical_reliability_and_edge_cases.md).
The solvers operate on finite binary64 values. A reported convergence condition
is a floating-point observation, not a proof that a mathematical root exists.

## Convergence and trace integrity

Each completed candidate is classified in this order:

1. An evaluated zero ends with `exact_zero`, unless detectable underflow occurred.
2. An unchanged estimate with a nonzero function value ends with `stagnation`.
3. An unrounded absolute step strictly below the submitted tolerance ends with
   `tolerance`. Equality is FALSE and does not stop the solve.
4. A repeated nonadjacent estimate in the bounded recent history ends with `cycle`.

Only `exact_zero` and `tolerance` set `converged: true`. Residual magnitude never
decides convergence. There is no relative-step stopping rule, damping, guess
adjustment or user iteration setting. Exact initial roots require no updates.

Only finite candidates with successfully evaluated function values enter the
trace. Failures preserve every completed row, the last valid estimate, its signed
function value and the last completed absolute step. Unavailable values are null;
failed attempts never produce a fabricated terminal row. A stagnation row may
have a TRUE tolerance cell while the result remains nonconverged.

## Residual warning policy

Residual quality is a separate diagnostic with a fixed internal policy:

```text
reference_scale = |f(x0)|                       # Newton
reference_scale = max(|f(x0)|, |f(x1)|)         # Secant
relative_residual = |f(last_estimate)| / reference_scale
satisfactory = relative_residual < sqrt(machine epsilon)
residualWarning = (satisfactory is false)
```

The threshold is approximately `1.49e-8`. The scale uses the successfully
evaluated initial values; an exact initial zero is satisfactory with ratio zero,
including when its reference scale is zero. If no function value is available,
the assessment is null. If the ratio overflows, the ratio is null and the
assessment is false. No nonfinite diagnostic is serialized.

Within representable arithmetic, multiplying the equation by a nonzero constant
does not change this assessment. The step tolerance does not change it either.
The `absolute_residual` and legacy `below_tolerance` fields remain available as
raw diagnostics. `below_tolerance` compares `|f|` with the step tolerance; it no
longer controls warnings or root markers. Presentation uses `satisfactory` and
retains a fallback for injected adapters that supply only the legacy field.

For Newton on `x^2-2`, starting at 1 with tolerance 1, the first candidate is 1.5.
Its step is 0.5, so the step tolerance is met. Its residual is 0.25 relative to an
initial magnitude of 1, so the result carries a warning and a last-estimate
marker. `1e-20*(x^2-2)` gives the same warning. Conversely, a large raw residual
from `1e200*(x^2-2)` can have satisfactory relative reduction.

This policy measures reduction from the chosen initial values. It does not
estimate conditioning, distance to a root, or mathematical existence. A small
step or residual, and the absence of a warning, cannot prove a root.

## Safety and arithmetic failures

All workload settings are centralized in `numerical_guards.py`:

| Resource | Internal ceiling |
| --- | ---: |
| Completed updates | 10,000 |
| Solver evaluation calls, including derivative calls | 40,002 |
| Expression length | 512 characters |
| Tokens / AST nodes | 256 each |
| Expression depth | 32 |
| Sample evaluations | 1,001 |
| Request body | 16 KiB |
| Recent cycle history | 32 estimates |

Bounded AST evaluation and differentiation combine with charged solver work to
bound server computation. A small update ceiling can be injected only into an
internal guard in tests; requests and public solver signatures cannot set it.
When solve work or derivative construction exceeds the internal policy, the
response is `safety_limit`, with `converged: false`, a partial trace and a message
explaining the safety abort. Request/parse policy violations remain structured
HTTP errors. Sampling stops refinement within its point budget and inserts gaps
where valid finite points cannot be established.

Secant denominator cancellation is checked relative to the two function-value
magnitudes, using eight machine epsilons. Power-of-two scaling in intercept
arithmetic avoids rejecting representable answers because intermediate products
or differences overflow. Newton accepts any finite nonzero slope; it checks the
quotient for overflow and detectable underflow. Both methods reject nonfinite
candidates and absolute steps.

Solver evaluation checks literal, product, division, power and exponential
underflow. Newton also uses checked derivative evaluation, so an underflowed
slope is a derivative-domain failure rather than a genuine zero derivative.
Derivative simplification retains the original function domain and symbolic
rule restrictions. Ordinary expression evaluation and graph sampling preserve
their established floating-point behavior.

Detectable underflow is necessarily limited: a custom callable returning only
a float must report its own underflow. Ordinary cancellation and rounding can
also produce an evaluated zero without proving a mathematical root.

Failure messages suggest changing guesses, inspecting the function/derivative
domain, simplifying an expression or using a feasible tolerance. Abnormal stops
never receive an approximate-root marker, even when the final tolerance cell is
TRUE or residual reduction is satisfactory.

## Module boundaries

| File | Responsibility |
| --- | --- |
| `app/math_engine/numerical_guards.py` | Finite checks, structured numerical aborts, workload policy, stop ordering, residual policy and actionable reasons |
| `app/math_engine/secant_arithmetic.py` | Scaled intercept arithmetic |
| `app/math_engine/expression_evaluation.py` | Allowlisted AST evaluation with solver underflow checks |
| `app/math_engine/derivative_evaluation.py` | Original-domain preservation, derivative restrictions and checked slopes |
| `methods/secant.py`, `methods/newton_raphson.py` | Pure recurrences and completed-update traces |
| `app/services/solver_serialization.py` | Finite HTTP response and diagnostic validation |
| `app/static/features/calculator/residual-diagnostics.js` | Shared presentation binding of server assessments |
| `tests/test_numerical_reliability.py` | Phase 09 HTTP and arithmetic acceptance cases |
| `tests/numerical_reliability_browser.py` | Warning, marker and response-contract checks in Chromium |

## Validation

```powershell
python -m unittest discover -s tests -p "test_*.py"
# With Flask running:
python tests/numerical_reliability_browser.py
python tests/iteration_binding_browser.py
python tests/integration_browser.py
python tests/graph_browser.py
```

The Phase 09 suite covers zero slopes/denominators, cycles, scaled equations,
domain holes, overflow, function/derivative/quotient underflow, loose-tolerance
warnings, exact tolerance equality, safety aborts and the 67-update Newton solve
of `x^2` from 1 at tolerance `1e-20`. Existing suites cover stagnation, partial
candidate failures, hostile expressions, request limits, bounded sampling,
discontinuity gaps, safe text rendering and late-response/teardown races.
