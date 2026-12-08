# Phase 02 — Function validation, normalization and evaluation

Implement the reusable Python expression modules under `app/math_engine/` and expose them through `app/services/expression_service.py`. Use the same compiler for solver and sampling; update `requirements.txt` only for a justified dependency.

## Objective
Accept common mathematical notation for a single-variable real function f(x), convert it into a safe canonical expression, and evaluate at arbitrary finite real x through a reusable compiler. Implement this before the derivative and solver phases.

## Tasks
1. Normalize only supported tokens: trim; Unicode minus `−` -> `-`, multiplication `×` or `·` -> `*`, division `÷` -> `/`, common superscripts (e.g. `²`, `³` -> `^2`, `^3`; general superscript sequences only if explicitly parsed); optionally strip a single leading `f(x)=` or `y=` with an anchored regex. Reject arbitrary equations, multiple equals signs and other variable names unless the existing UI explicitly supports a documented equation-to-zero form. Do not lower-case the whole input blindly.
2. Tokenize via anchored/sticky regex or grammar lexer with full coverage (no silently skipped characters). Recognize decimal and scientific notation, `x`, constants `pi`/`π`, `e`, arithmetic `+ - * / ^`, parentheses, and allowlisted functions `sin`, `cos`, `tan`, `exp`, `ln`, `log`, `sqrt`, `abs` (plus existing explicitly vetted functions). Define `ln` as natural log, `log` as base 10 for the suggested coursework convention; if the current app documents another meaning, preserve it and explicitly label it. Trig uses radians. Map names by exact token, not substring replacement; distinguish exponent notation `1e-3` from constant `e`. Reject malformed numbers, unsupported identifiers, empty parentheses, invalid operator sequences, bad arity, trailing tokens, assignment, accessors, indexing, arrays, strings, object syntax and unexpected punctuation.
3. Support unambiguous implicit multiplication: `2x`, `3(x+1)`, `(x+1)(x-1)`, `2sin(x)`, `x(x+1)`, and `2π` using token adjacency, not broad textual substitutions. Preserve known function-call syntax; require parentheses for function calls and reject ambiguous concatenated identifiers (`sinx`, `xy`, `xsin(x)`) unless a precise, tested existing grammar supports them. Explicitly document whether `2/3x` is parsed as `(2/3)*x` (recommended left-associative multiplication/division) and require parentheses for alternatives. Never concatenate two numeric literals or accept `2 3` as multiplication.
4. Parse with standard precedence: powers right-associative, power binds tighter than leading unary minus (`-x^2 = -(x^2)`), signed exponents allowed (`2^-3`), multiplication/division before addition/subtraction. Check AST node types, names and arity recursively. Reuse one compiled evaluator with a scope containing only numeric x and approved constants/functions. Do not implement substitution via global replacement of `x` inside strings. For display-only worked substitutions, parenthesize negative numbers and use the AST or token-aware rendering.
5. Distinguish syntax validity from per-point domain validity: `sqrt(x)` is valid even though x=-1 fails. Guard division by zero, negative sqrt, nonpositive logarithms, invalid real powers, poles (document handling of tan near odd pi/2), nonfinite inputs/results and unsupported constructs. Do not simplify away domain holes such as `(x^2-1)/(x-1)` at x=1. Avoid accepting `0^0` silently; document domain policy and test it. Do not reject constant functions solely for being constant: zero/nonzero handled by solvers.
6. Bound raw length, token count, nesting depth and evaluator complexity; suggested 512 chars, 256 tokens, depth 32, with documented configuration. Reject invalid values cleanly with actionable input messages. Keep canonical text and original raw input separate. Compile once per solve; sample graph through the same evaluator.

## Required tests
| Raw expression | x | Expected |
|---|---:|---|
| `f(x)=2x²−3x+1` | 2 | 3 |
| `3(x+1)` | 2 | 9 |
| `(x+1)(x-1)` | 3 | 8 |
| `2sin(x)` | 0 | 0 |
| `-x^2` | -2 | -4 |
| `(-x)^2` | -2 | 4 |
| `2^3^2` | 0 | 512 |
| `2^-3` | 0 | 0.125 |
| `1e-3*x` | 2 | 0.002 |
| `ln(e)` | 0 | 1 |
| `log(100)` | 0 | 2 under base-10 convention |
| `sqrt(x)` | -1 | domain error |
| `(x^2-1)/(x-1)` | 1 | domain error |
| `x+`, `2**x` (unless explicitly supported), `sin()`, `2 3`, `y+1`, `x=2`, `x;alert(1)`, `constructor.constructor(1)` | any | rejected under documented grammar |

## Acceptance
Valid syntax is evaluated consistently in solver, derivative and graph; errors are structured, no dynamic code execution, all allowed syntax documented and covered by tests. Do not change existing table columns or UI design.
