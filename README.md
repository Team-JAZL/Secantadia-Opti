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
2. Type a function of lowercase `x`, such as `x^3 - 2*x - 5` or `cos(x) - x`.
3. Use your physical keyboard or the on-screen **Math keyboard**. Function keys such as `sin` and `sqrt` insert an opening parenthesis; complete the argument and closing parenthesis.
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

For a first calculation, enter `x^3 - 2*x - 5` and use the defaults. Secant completes six updates and estimates a root near **2.094551482**. Newton–Raphson with `x0 = 2` and the same tolerance completes four updates and reaches the same root to the displayed precision.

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
