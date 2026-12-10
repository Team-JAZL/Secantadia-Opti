# Secantadia

## Description

Secantadia is an interactive web app for finding real roots of a function using the **Secant** and **Newton–Raphson** methods. A root is an input $r$ for which:

$$
f(r) = 0
$$

Enter a function, choose a method and initial guesses, and follow the calculation through an interactive graph, a result summary and an iteration table. The graph can show the secant or tangent line used in each completed update, connecting the numerical steps to their geometric meaning.

The app includes a formatted function editor, an on-screen math keyboard, resizable panels, and light/dark appearance presets. It is built with **Python, Flask, HTML, CSS and JavaScript** as a **[CCS 239] Final Project**.

## How to install and run

### Requirements

- **Python 3.10 or newer**, with `pip` and `venv` available.
- A modern web browser with JavaScript enabled.
- A local copy of this repository. Download and extract it, or clone it with Git.

Open a terminal in the project folder containing `main.py` and `requirements.txt`. The frontend assets are included in the repository; no Node.js installation or frontend build is required.

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

If PowerShell blocks activation, use the environment's Python directly:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

### macOS or Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python main.py
```

### Open and stop the app

Open **<http://127.0.0.1:5000>** in your browser. Keep the terminal running while you use the app. Press **Ctrl+C** in that terminal to stop the server.

For later sessions, open a terminal in the same project folder, activate the existing virtual environment, and run `python main.py` again. You only need to reinstall dependencies when they change.

## How to use the web app

### Tutorial 1: Find a root with Secant

Find a root of $f(x)=x^3-2x-5$ using two initial guesses.

1. Start the app and open it in your browser.
2. Select **Function** in the navigation rail.
3. Click the `x^3 - 2*x - 5` example, or paste that expression into the function field. Enter only the expression, without `f(x)=` or `=0`. The graph updates as you edit.
4. Select **Solver** and choose **Secant** under **Root-finding method**.
5. Set **Initial guess x₀** to `2`, **Initial guess x₁** to `3`, and **Tolerance** to `0.000001` (equivalently, `1e-6`).
6. Press **Calculate**.
7. Read the result summary. For these inputs, expect **Converged**, a root near **2.094551482**, and **6** completed iterations.
8. Select **Iterations** to inspect how the estimates changed. Row **0** produces the first new estimate, approximately **2.058823529**.

### Tutorial 2: Solve the same function with Newton–Raphson

1. Keep `x^3 - 2*x - 5` in the function field.
2. Open **Solver** and change the method to **Newton–Raphson**. Changing a method or input clears the previous result.
3. Set **Initial guess x₀** to `2` and **Tolerance** to `0.000001`. This method uses one initial guess; the app calculates the symbolic derivative automatically.
4. Press **Calculate**. Expect a root near **2.094551482** after **4** completed iterations.
5. Open **Iterations**. The first row shows $f(2)=-1$, $f'(2)=10$, and the new estimate $x_1=2.1$.

Both methods reach the same root in this example. The number of iterations depends on the function, initial guesses and stopping rule; this example does not establish which method is always faster.

### Tutorial 3: Watch each method on the graph

1. Complete either calculation above.
2. Enable **Show iterations** on the graph.
3. Choose an iteration from the dropdown, use the previous/next arrows, or select a row in the iteration table.
4. For **Secant**, inspect the two current points and the dashed line through them. For **Newton–Raphson**, inspect the current point and its dashed tangent.
5. Follow the line to its x-axis intercept: this is the next estimate. Vertical guides connect the current points to the x-axis.
6. Use **Fit** (**Fit calculation markers**) if the relevant points are outside the visible graph. Expand **Points and guides** to inspect their coordinates.
7. Disable **Show iterations** to return to the initial-point and final-result view.

The graph labels the intercept **Next x** until the accepted converged step, when it becomes **Approximate root**. Calculations with residual warnings retain **Next x**. Selecting a step displays saved calculation values without running the solver again.

### Practice with another function

Repeat the tutorials with `cos(x) - x`, using the following inputs:

| Method | Initial guess x₀ | Initial guess x₁ | Tolerance | Expected root | Completed iterations |
| --- | --- | --- | --- | --- | --- |
| Secant | `0` | `1` | `0.000001` | Approximately `0.739085133` | 5 |
| Newton–Raphson | `1` | Not required | `0.000001` | Approximately `0.739085133` | 4 |

Trigonometric functions use **radians**. Try other initial guesses and inspect how the lines and estimates change. Different guesses can lead to a different root or prevent convergence.

### Entering and editing functions

Use your physical keyboard or the on-screen **Math keyboard**. When typing a power such as `x^3`, press **ArrowRight** at the end of the exponent to continue outside it. Use **Exit group** or **Alt+ArrowRight** to leave a nested group. For fractions, **ArrowUp** and **ArrowDown** move between numerator and denominator. Complete all empty templates before calculating.

Names are case-sensitive. Use lowercase `x` as the variable and the following notation:

| Expression type | Supported input | Example |
| --- | --- | --- |
| Numbers | Integers, decimals, scientific notation | `2`, `.5`, `1e-3` |
| Constants | `pi` or `π`, and `e` | `sin(pi*x)` |
| Arithmetic | `+`, `-`, `*`, `/` | `(x+1)/(x-2)` |
| Powers | `^` | `x^3`, `x^(-2)` |
| Grouping | Parentheses | `(x+1)^2` |
| Trigonometry | `sin(...)`, `cos(...)`, `tan(...)` | `cos(x)-x` |
| Exponentials | `exp(...)` | `exp(x)-3` |
| Logarithms | `ln(...)` for natural log; `log(...)` for base 10 | `ln(x)-1` |
| Square root | `sqrt(...)` | `sqrt(x)-1` |
| Absolute value | `abs(...)` | `abs(x)-2` |

Each named function takes one parenthesized argument: enter `sin(x)`. To square its value, enter `(sin(x))^2`. Use `^` for powers rather than `**`.

Explicit multiplication, such as `2*x` or `2*e`, makes grouping clear. Supported implicit forms include `2x`, `3(x+1)` and `(x+1)(x-1)`. Powers associate to the right, so `2^3^2` means `2^(3^2)`; `-x^2` means `-(x^2)`. Use parentheses whenever you need a different grouping.

Only finite real values are supported. For example, `sqrt(x)` requires $x\geq0$, `ln(x)` and `log(x)` require $x>0$, and a denominator cannot be zero. Negative bases with fractional exponents are unsupported. Even valid starting guesses can produce a later estimate outside the function's domain.

### Understanding results and tolerance

The result summary displays the root estimate or last available estimate, the signed value **f(root)**, the completed iteration count, computation time, convergence status and stopping reason. Computation time measures server-side function setup and solving, including derivative preparation when needed; it excludes network time and graph rendering.

**Tolerance controls the absolute change between consecutive estimates.** It does not directly specify the distance to the true root or a required value of $f(x)$. For a positive tolerance $\varepsilon$, the step check is:

$$
E_i \leq \varepsilon
$$

The iteration table displays $E_i$ for each completed update. Its final column is headed by the submitted tolerance and shows **TRUE** when the unrounded step is less than or equal to that tolerance. Equality gives **TRUE**. Displayed values are rounded, while calculations and comparisons use unrounded values. For example, a step of `0.5` meets a tolerance of `0.5`; a step greater than `0.5` does not.

Row numbering starts at **0**. Six completed updates therefore appear as rows **0–5**. The app also accepts a function value that evaluates to exactly zero in floating-point arithmetic, so a successful exact-zero step can have a **FALSE** tolerance cell. An initial guess that already evaluates to zero produces **No updates required**, zero iterations and an empty table.

Always read the stopping reason and any **Residual warning**. The residual is $\lvert f(x)\rvert$; a warning means it remains large relative to the initial function values. A small step or a floating-point zero does not prove the existence or accuracy of a mathematical root. If solving stops early, any completed rows and the last available estimate remain available.

### Samples, reset and workspace controls

- **Load sample calculation** replaces the inputs with a recorded example for the selected method and shows a **Sample data** preview. Press **Calculate** to run those inputs yourself. Recorded previews do not have selectable graph iteration steps.
- **Reset** clears the function and results and restores Secant with `x0 = 2`, `x1 = 3` and tolerance `0.000001`. It preserves the graph view and appearance.
- Editing the function, guesses, tolerance or method clears the previous result. Press **Calculate** again after making changes. Enter in a numeric field advances through the solver controls.
- Drag the graph to pan and scroll to zoom, or use its zoom/reset buttons. With the graph focused, use arrow keys to pan, `+`/`-` to zoom and `0` to reset the view.
- Use the header controls to show or hide the input panel and math keyboard. Drag the panel divider to resize it; scroll horizontally within the iteration table on narrow screens.
- Open **Appearance** to choose Fire, Water, Air or Earth in Light or Dark mode, change the input panel position, or adjust spacing.

Graph sampling can miss narrow features and discontinuities. Use the graph to help choose guesses, then inspect the numerical result and the function's domain.

### Troubleshooting

| Problem | What to try |
| --- | --- |
| Function is incomplete or unsupported | Complete every template, check parentheses, and use the supported notation above. |
| Invalid guesses or tolerance | Enter finite numbers, a strictly positive tolerance, and distinct Secant guesses unless an initial guess is already a root. |
| Secant function values are equal or too close | Choose guesses with different function values; distinct x-values alone are insufficient. |
| Newton derivative is zero or unavailable | Choose a differentiable point with a nonzero derivative, or try Secant with valid guesses. |
| An estimate leaves the domain | Check logarithms, roots and denominators, then choose different starting guesses. |
| Stagnation, a repeated cycle or an internal safety stop | Inspect the graph, try different guesses, simplify the expression, or use a tolerance feasible at the scale of the inputs. |
| Residual warning despite convergence | Inspect `f(root)` and the stopping reason; reconsider the guesses, function scale and domain. |
| Solver backend is not connected | Run `python main.py`, keep the terminal open, and open the local address shown above. |

## How the Secant method works in root-finding

### From two points to the next estimate

The Secant method approximates the curve by a straight line through two current points, $(x_i,f(x_i))$ and $(x_{i+1},f(x_{i+1}))$. The slope of this line is:

$$
m_i = \frac{f(x_{i+1})-f(x_i)}{x_{i+1}-x_i}
$$

Its equation is:

$$
y = f(x_{i+1}) + m_i(x-x_{i+1})
$$

Set $y=0$ and solve for the x-axis intercept to obtain the next estimate:

$$
x_{i+2} = x_{i+1} - \frac{f(x_{i+1})(x_{i+1}-x_i)}{f(x_{i+1})-f(x_i)}
$$

Start with $x_0$ and $x_1$, compute $x_2$, then keep $x_1$ and $x_2$ as the next pair. Repeat this process, discarding the older point at each update. No symbolic derivative is required.

### Worked example

For $f(x)=x^3-2x-5$, choose $x_0=2$ and $x_1=3$:

$$
f(2)=-1, \qquad f(3)=16
$$

The first new estimate is:

$$
x_2 = 3 - \frac{16(3-2)}{16-(-1)} = \frac{35}{17} \approx 2.058823529
$$

The absolute step is:

$$
E_0 = \lvert x_2-x_1\rvert \approx 0.941176471
$$

With $\varepsilon=10^{-6}$, this first step is too large to stop. Further updates reach approximately $2.094551481542327$ after six completed updates.

### Stopping and limitations

For Secant, the app's absolute step is:

$$
E_i = \lvert x_{i+2}-x_{i+1}\rvert
$$

The app accepts a non-stagnating step when $E_i \leq \varepsilon$, or stops successfully if an evaluated function value is exactly zero. An exact initial root needs no update.

Secant does not require initial guesses on opposite sides of a root and does not preserve a bracket. Convergence is not guaranteed. Equal or nearly equal function values make the denominator unusable; domain errors, nonfinite arithmetic, stagnation or repeated cycles can also stop the calculation. A fixed internal safeguard limits excessive computation; there is no user-configurable iteration limit.

## How the Newton–Raphson method works in root-finding

### From a tangent to the next estimate

Newton–Raphson uses the tangent to the curve at the current point $(x_i,f(x_i))$. Its slope is the derivative $f'(x_i)$, so the tangent equation is:

$$
y = f(x_i) + f'(x_i)(x-x_i)
$$

Set $y=0$ and solve for the x-axis intercept:

$$
x_{i+1} = x_i - \frac{f(x_i)}{f'(x_i)}
$$

Start with one initial guess $x_0$, calculate the next estimate, and repeat using the tangent at each new point. Secant approximates a slope from two points; Newton–Raphson uses the derivative at one point. The app obtains this derivative symbolically from the entered function.

### Worked example

For the same function:

$$
f(x)=x^3-2x-5, \qquad f'(x)=3x^2-2
$$

Starting at $x_0=2$ gives:

$$
f(2)=-1, \qquad f'(2)=10
$$

Therefore:

$$
x_1 = 2 - \frac{-1}{10} = 2.1
$$

The first absolute step is:

$$
E_0 = \lvert x_1-x_0\rvert = 0.1
$$

With $\varepsilon=10^{-6}$, more updates are required. The next estimates are approximately $2.094568121$, $2.094551482$ and $2.0945514815423265$, giving four completed updates in total. These displayed approximations are rounded; the solver retains full floating-point values.

### Stopping and limitations

For Newton–Raphson, the app's absolute step is:

$$
E_i = \lvert x_{i+1}-x_i\rvert
$$

The app uses the same inclusive step check, $E_i \leq \varepsilon$, and exact-zero handling as Secant. If the initial guess evaluates to zero, no derivative evaluation or update is needed.

Every attempted Newton update requires a supported, finite, nonzero derivative at the current point. A horizontal tangent gives a zero denominator; a very small slope can produce a large jump. For example, `abs(x)` has no derivative at zero, and the app cannot take a Newton update for `sqrt(x)-1` starting at zero. Some power expressions also have restricted derivative domains.

Convergence depends on the function and starting guess. Newton–Raphson can leave the domain, diverge, stagnate or cycle, and the app reports these failures with any completed updates. The same internal safeguard and residual checks apply. Inspect the stopping reason and residual alongside the estimated root.
