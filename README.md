# Secantadia

## Description

Secantadia is an interactive web application for finding real roots of a function, where $f(x)=0$, using the Secant and Newton–Raphson methods. It combines a function editor, an interactive Cartesian graph, solver controls, a result summary and an iteration table in one workspace.

Secant is the default method and uses two initial guesses. Newton–Raphson uses one initial guess and a symbolic derivative calculated by the application. The interface includes an on-screen math keyboard, adjustable panels and light/dark appearance presets.

The application is built with Flask, HTML, CSS and JavaScript. It is a **[CCS 239] Final Project**.

## How to install and run

Install **Python 3.10 or newer**, then open a terminal in the project folder containing `main.py` and `requirements.txt`.

**Windows PowerShell**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

**macOS or Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

Open **<http://127.0.0.1:5000>** in your browser. Keep the terminal open while using the app, and press **Ctrl+C** in that terminal to stop it.

For later sessions, activate the same virtual environment and run `python main.py` from the project folder.

## How to use the web app

### Enter a function

1. Select **Function** in the navigation rail.
2. Type a function of lowercase `x` in the formatted math field, or paste a complete expression such as `x^3 - 2*x - 5` or `cos(x) - x`.
3. Use your physical keyboard or the on-screen **Math keyboard**. Powers, fractions and roots are editable groups. After typing `x^3`, press **ArrowRight** to continue outside the exponent. Function keys insert templates; fill the argument and use **Exit group** or **Alt+ArrowRight** to continue outside it.
4. Watch the graph update as you edit the expression. Select one of the expression examples for a starting point.

Names are case-sensitive. Use the following notation:

| What to enter | Supported notation | Example |
| --- | --- | --- |
| Variable | Lowercase `x` | `x^2 - 2` |
| Numbers | Integers, decimals and scientific notation | `2`, `.5`, `1e-3` |
| Constants | `pi` or `π`, and `e` | `sin(pi*x)` |
| Arithmetic | `+`, `-`, `*`, `/` | `(x+1)/(x-2)` |
| Powers | `^` | `x^3`, `2^-3` |
| Grouping | Parentheses | `(x+1)^2` |
| Trigonometric functions | `sin(...)`, `cos(...)`, `tan(...)` | `cos(x)-x` |
| Exponential and logarithms | `exp(...)`, `ln(...)`, `log(...)` | `exp(x)-3` |
| Square root and absolute value | `sqrt(...)`, `abs(...)` | `sqrt(x)-1`, `abs(x)-2` |

Trigonometric functions use **radians**. `ln(x)` is the natural logarithm, `log(x)` is base 10, and `exp(x)` means $e^x$. Each function takes one parenthesized argument, so type `sin(x)` rather than `sinx`.

Multiplication can be explicit, as in `2*x`, or implicit in supported forms such as `2x`, `3(x+1)` and `(x+1)(x-1)`. Explicit multiplication makes grouping clearer; use `2*e` when multiplying by Euler's constant. Use `^` for powers rather than `**`.

Powers associate to the right: `2^3^2` means `2^(3^2)`. Powers also take precedence over a leading minus: `-x^2` means `-(x^2)`. Multiplication and division associate to the left, so `2/3*x` means `(2/3)*x`. Use parentheses to express a different grouping.

The solver works with finite real values. For example, `sqrt(x)` requires $x\geq0$, `ln(x)` and `log(x)` require $x>0$, and division by zero is undefined. A valid expression can still fail if an initial guess or a later estimate leaves its domain. Negative bases with fractional exponents are unsupported.

### Run the solver

1. Select **Solver**.
2. Choose **Secant** or **Newton–Raphson**.
3. For **Secant**, enter `x0` and `x1`, normally distinct. For **Newton–Raphson**, enter only `x0`; the app calculates the symbolic derivative automatically.
4. Enter a positive, finite **Tolerance**, such as `0.000001` or `1e-6`.
5. Press **Calculate**.

The defaults are Secant, `x0 = 2`, `x1 = 3` and tolerance `0.000001`. Only **Calculate** runs a calculation. The math keyboard's return key opens Solver, and Enter in a numeric field moves through the controls.

The result summary shows the root or last available estimate, its signed function value, the completed iteration count, computation time in milliseconds, convergence status and stopping reason. Computation time uses the same high-resolution monotonic server clock and timing boundaries for both methods: from function setup through solver completion, including symbolic derivative preparation and evaluation when needed. A residual warning means the final function value remains large relative to the initial function values. Check that warning alongside the stopping reason: a small change in estimates does not prove that a mathematical root exists.

For a first calculation, paste `x^3 - 2*x - 5` or choose its example button and use the defaults. Secant completes six updates and estimates a root near **2.094551482**. Newton–Raphson with `x0 = 2` and the same tolerance completes four updates and reaches the same root to the displayed precision.

**Load sample calculation** fills the inputs and displays a recorded example labelled **Sample data**. Press **Calculate** to run the solver using those inputs.

Changing the function, a guess, the tolerance or the method clears the previous result. Switching methods retains the second Secant guess for later use. **Reset** clears the expression and result and restores the default method and parameters.

### Inspect the iterations

Select **Iterations** after a calculation to inspect each completed update.

| Method | Columns shown |
| --- | --- |
| Secant | Iteration, $x_i$, $x_{i+1}$, $f(x_i)$, $f(x_{i+1})$, $x_{i+2}$, absolute step, tolerance check |
| Newton–Raphson | Iteration, $x_i$, $f(x_i)$, $f'(x_i)$, $x_{i+1}$, absolute step, tolerance check |

Row indices start at **0**. The summary count is the number of completed updates, so a calculation with six updates ends at row index 5.

The final column's heading displays the calculation's tolerance. Its cells show **TRUE** when the unrounded absolute step is strictly smaller than that tolerance, and **FALSE** otherwise. Equality is FALSE. This column describes the step comparison; read the summary for the overall stopping reason.

If an initial guess already evaluates to zero, the app shows **No updates required**, zero iterations and an empty table. If a calculation stops with an error, any completed rows remain available with the last valid estimate. A failure before the first completed update has no iteration rows.

Enable **Show iterations** on the graph after a calculation to inspect the method construction. Select an iteration from the dropdown, use the previous/next arrows, or select a table row. The selected row is highlighted while this mode is enabled. Iteration 0 is the first completed update, matching the table.

Each selected Secant step shows the two current points on `f(x)` and the dashed secant line through them. Each Newton–Raphson step shows the current point and the dashed tangent using the solver's symbolic derivative at that point. Dashed vertical guides connect the current points to `y = 0`. The line's x-axis intercept is labelled **Next x** until the selected step is the accepted converged step, when it is labelled **Approximate root**. Exact-root steps can converge without satisfying the step tolerance. Failed calculations and residual warnings retain the **Next x** label.

Turning this setting off restores the initial-point and final-result view. Selecting a step uses the saved unrounded calculation and does not run another solve or move the graph. **Fit calculation markers** brings the selected points and their axis projections into view. Editing inputs clears the construction; the next calculation starts at iteration 0. Sample previews and calculations with no completed updates have no selectable method steps.

Expand **Points and guides** to inspect the coordinate legend. It starts collapsed on small graphs to leave more room for the curve. During iteration mode, hover over a coordinate entry to inspect its unrounded solver values.

Numbers are formatted for readability, while calculations use unrounded values. Small or large values may use scientific notation. On narrow screens, scroll inside the table to see every column.

### Use the graph and workspace controls

- Drag the graph to pan, scroll to zoom, or use its zoom and reset buttons.
- With the graph focused, use the arrow keys to pan, `+`/`-` to zoom and `0` to reset the view.
- After a calculation, inspect the labelled initial points, their dashed guides to `y = 0`, and the approximate-root or last-estimate marker. **Fit calculation markers** brings those points and guides into view.
- Use the header controls to show or hide the input panel and math keyboard. Drag the panel divider to adjust its width.
- Open **Appearance** to choose Fire, Water, Air or Earth in Light or Dark mode, change panel position, or adjust spacing.

Resetting solver inputs preserves the graph view and appearance. Graph gaps indicate undefined values or suspected discontinuities; sampling can miss narrow features and some discontinuities.

## Structured function editor

The field uses **MathLive 0.109.2**, pinned and vendored in `app/static/vendor/mathlive/0.109.2/`. Flask serves the ES module and all 20 WOFF2 fonts from the same origin through the existing native JavaScript module loading strategy. No CDN, frontend framework, npm installation or build step is required at runtime. Keep `fonts/` alongside the module when deploying; the adapter sets an absolute font URL relative to its own module. Sounds and Compute Engine are disabled. The upstream MIT license and package metadata are included. See [vendor provenance](app/static/vendor/mathlive/0.109.2/README.md).

The implementation follows the [interaction](https://mathlive.io/mathfield/guides/interacting/), [commands](https://mathlive.io/mathfield/guides/commands/), [shortcuts](https://mathlive.io/mathfield/guides/shortcuts/) and [API](https://mathlive.io/mathfield/api/) documentation, checked against the 0.109.2 package's TypeScript declarations and [versioned source](https://github.com/arnog/mathlive/tree/v0.109.2/src/public). Settings that require a mounted field are applied on its `mount` event.

### Editing and navigation

| Input or key | Behavior |
| --- | --- |
| `^` / Power | Enter a superscript. `smartSuperscript` is false, so all digits remain in it. Negative, expression and nested exponents work. |
| ArrowRight | Advance within a group; at the right boundary of a superscript, return to the surrounding expression. |
| Alt+ArrowRight / Symbols → Exit | Leave the current group, preserving its content. Repeat to leave nested groups. |
| `/` / Divide | Create a stacked fraction using MathLive's documented `#@` operand selection: the selection or appropriate preceding operand becomes the numerator. Select a sum or enclose it in parentheses first. |
| `a/b` / Fraction template | Insert an empty numerator and denominator (available in Numbers and Symbols). |
| ArrowUp / ArrowDown | Navigate numerator and denominator. Arrow keys and Tab also navigate groups using MathLive defaults. |
| Root / function keys | Insert a root or a parenthesized function template at the saved selection. Fill it, then exit the group. |
| `sin`, `cos`, `ln`, `exp`, `sqrt`, `pi` | Inline shortcuts give mathematical notation while typing. |
| Ctrl/Cmd+Z, Ctrl/Cmd+Shift+Z | Native MathLive undo and redo; Ctrl+Y also follows platform defaults. |

Selection, replacement, Backspace/Delete, clipboard operations, mouse caret placement and physical input use MathLive's editor. The application's keyboard remains primary; MathLive's automatic virtual keyboard, keyboard toggle and menu toggle are disabled or hidden. The external `f(x)` label is never part of the document. Theme colors come from existing semantic tokens through supported CSS variables and parts. Long content scrolls horizontally within the field; tall expressions expand its height.

### Component and state contract

All editor modules live in `app/static/components/function-editor/`:

| Module | Responsibility |
| --- | --- |
| `function-editor.js` | Markup, accessible label/help, explicit validation messages, public methods and snapshot change callbacks. |
| `mathfield-adapter.js` | The only direct MathLive import/API usage; configuration, templates, commands, focus, selection, paste and deduplicated change notifications. |
| `expression-codec.js` | Pure tokenization, recursive parsing and serialization; no workspace DOM or evaluation. |
| `function-editor.css` | Layout and supported MathLive styling hooks mapped to semantic theme tokens. |
| `features/workspace/workspace-controller.js` | State changes, keyboard callbacks and graph/solver coordination. It never depends on MathLive. |

The public component provides `element`, `getLatex()`, `setLatex(latex)`, `getValue()`, `getSnapshot()`, `insertText(text)`, `insertMath(action)`, `focus()`, `setError(message, source?)`, `destroy()`, and the existing `setConnected()`, `backspace()` and `moveCursor(direction)` helpers. `value` initialization and `setValue(plainExpression)` still accept complete supported backend expressions. They parse and convert to LaTeX once; invalid plain initialization throws without changing the document. Use `setLatex()` for incomplete structured documents. Programmatic replacements emit a change when content differs.

**Callback migration:** `onChange` now receives `{latex, expression, status, message}` instead of a string. Status is `empty`, `incomplete`, `valid` or `unsupported`. `getValue()` returns the normalized backend string only when valid, otherwise `null`; it never returns an older valid value. For example:

```javascript
{ latex: "x^{}", expression: null, status: "incomplete",
  message: "Finish the expression before calculating." }
```

`insertText()` accepts existing application keyboard tokens and complete supported expressions. `insertMath()` accepts `power`, `square`, `cube`, `fraction`, `divide`, `sqrt`, `reciprocal`, `sin`, `cos`, `tan`, `ln`, `log`, `exp`, `abs`, `power-e`, `power-ten`, `left`, `right`, `up`, `down`, `backspace`, `delete`, `exit-group`, `next-placeholder`, `undo` and `redo`.

Workspace state stores `latex`, nullable `expression`, `expressionStatus` and `expressionMessage` separately. Typing updates state without writing back into the field. Reset, sample loading and initial setup explicitly replace the document. Switching panels or appearance keeps the same component. Before Calculate, the controller reads the current snapshot again, so even a pending native input notification cannot submit old content. Incomplete or unsupported input clears plot data, cancels pending work and blocks calculation; its message appears when Calculate is requested. Backend validation remains authoritative.

For explicit document replacement, the adapter uses MathLive's text insertion mode with a math-delimited fragment (`$...$`). In 0.109.2, math-mode `replaceAll` can leave an empty superscript behind; the text-mode replacement clears the complete document and parses its math fragment in a single history operation. This workaround runs only for explicit setters, never while handling input.

### Conversion and limitations

The codec reads MathLive's documented `getValue("latex")` output, including placeholders. A full-coverage lexer and bounded recursive-descent parser build a syntax tree for numbers, `x`, `pi`, `e`, signs, arithmetic, parentheses, braced powers, fractions, roots and the functions listed above. A tree serializer emits explicit multiplication and parenthesized powers/division in the existing Python grammar. For example, `\frac{x+1}{x-1}` becomes `(x+1)/(x-1)`, and `x^{-2}+3` becomes `x^(-2)+3`. Nested fractions retain each numerator/denominator boundary. This does not use ASCIIMath export, regex substitution of nested LaTeX, `eval()` or `new Function()`.

The reverse parser handles complete plain expressions, including scientific notation and supported implicit multiplication, for initialization and plain-text paste. Scientific numbers become a mantissa times a power of ten. Local conversion describes syntax completeness; the Python parser still enforces its own size limits, grammar, finite-real domain and solver rules.

This is a single-variable arithmetic editor. Subscripts, equations, integrals, matrices, indexed roots, arbitrary variables/macros and function-name powers such as `\sin^2(x)` are unsupported; enter `(sin(x))^2` instead. Partial templates remain editable and produce no backend expression. Use ArrowRight or Exit group when you intend to continue outside a root, fraction or power. Native mobile input remains enabled, but real-device IME and mobile OS keyboard behavior require device testing.

### Validation

With the Flask app running, run the focused real-Chromium checks (Chrome/Edge must be installed):

```powershell
$env:PYTHONPATH = "."
python tests/function_editor_browser.py
python tests/browser_smoke.py
python tests/graph_browser.py
python tests/integration_browser.py
python tests/appearance_browser.py
python tests/iteration_binding_browser.py
python -m unittest discover -s tests
```

The focused suite covers physical exponent entry/navigation, fraction grouping and nesting, codec rejection/completeness, numerical roundtrips through the actual Python parser, functions, initialization, selection, clipboard, deletion, history, one-notification edits and stale-submission blocking. Existing suites cover workspace, solver, graph and appearance behavior.

## How the Secant method works

The Secant method estimates a root using the line through two points on the function. The point where that line crosses the x-axis becomes the next estimate. It does not require a derivative or initial guesses on opposite sides of a root.

For the two current estimates $x_i$ and $x_{i+1}$, the update is:

$$
x_{i+2}
=
x_{i+1}
-
f(x_{i+1})
\frac{x_{i+1}-x_i}{f(x_{i+1})-f(x_i)}
$$

The app then uses $x_{i+1}$ and $x_{i+2}$ as the next pair. The absolute step shown in the table is:

$$
E_i = \left|x_{i+2}-x_{i+1}\right|
$$

For a submitted tolerance $\varepsilon>0$, the step stopping rule is:

$$
E_i < \varepsilon
$$

The app also stops successfully when an evaluated function value is exactly zero. An exact initial root needs no update; a later exact root can end a calculation even if that row's tolerance cell is FALSE.

For example, with $f(x)=x^3-2x-5$, $x_0=2$ and $x_1=3$:

$$
f(2)=-1,\qquad f(3)=16
$$

$$
x_2 = 3-16\frac{3-2}{16-(-1)}
= \frac{35}{17}
\approx 2.058823529
$$

The first absolute step is approximately $0.941176471$, so further updates are needed for tolerance $0.000001$.

The method can fail when function values are equal or too close to distinguish safely, when an estimate leaves the function's domain, or when arithmetic becomes nonfinite. It can also stagnate or cycle. The app reports these outcomes with any completed iterations. A fixed internal emergency safeguard can abort excessive computation; there is no user-configurable iteration budget.

## How the Newton–Raphson method works

Newton–Raphson estimates a root using the tangent line at the current point on the function. The tangent's x-axis intercept becomes the next estimate.

For the current estimate $x_i$, the update is:

$$
x_{i+1} = x_i-\frac{f(x_i)}{f'(x_i)}
$$

The application calculates $f'(x)$ symbolically from the entered expression. You supply the function, one initial guess and a tolerance.

The absolute step shown in the table is:

$$
E_i = \left|x_{i+1}-x_i\right|
$$

As with Secant, the app stops successfully when an evaluated function value is exactly zero or when the unrounded absolute step satisfies:

$$
E_i < \varepsilon,\qquad \varepsilon>0
$$

If the initial guess already evaluates to zero, no derivative evaluation or update is required.

For example, with $f(x)=x^3-2x-5$:

$$
f'(x)=3x^2-2
$$

Starting at $x_0=2$:

$$
x_1
=
2-\frac{2^3-2(2)-5}{3(2^2)-2}
=
2-\frac{-1}{10}
=
2.1
$$

The first absolute step is $0.1$. Further tangent updates produce a root near $2.094551482$.

Newton–Raphson requires a supported, finite, nonzero derivative at each point where an update is attempted. For example, `abs(x)` has no supported derivative at zero, and `sqrt(x)-1` cannot take a Newton update from zero under the app's derivative policy. Some power expressions also have restricted derivative domains.

A zero derivative, unsupported derivative, invalid-domain estimate, nonfinite arithmetic, stagnation or cycle can stop the calculation. The same fixed internal emergency safeguard applies. Convergence depends on the function and initial guess; a small step or small residual alone does not establish that a mathematical root exists.
