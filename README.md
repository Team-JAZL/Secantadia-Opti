# Secantadia

[CCS 239] Final Project. A GeoGebra-inspired root-finding workspace built with Flask, HTML/CSS and vanilla JavaScript ES modules. Secant is the default method; Newton–Raphson is the alternative.

## Install and run

Use Python 3.10 or newer. Run these commands from the `Secantadia-Opti` project root:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m flask --app app:create_app run --debug
```

Open <http://127.0.0.1:5000>. On macOS/Linux, activate with `source .venv/bin/activate`. Flask runs the app; the merged requirements also include websockets for browser tests. There is no Node dependency, bundler or frontend framework. Serve through Flask so the template's static URLs and ES modules resolve correctly.

The application lives directly in the project root:

```text
Secantadia-Opti/
├── app/              # Flask application, templates and static assets
├── methods/          # Pure Secant and Newton recurrences
├── tests/            # Expression/derivative, solver, schema and browser checks
├── README.md
└── requirements.txt
```

## Workspace

The 66px header, 72px navigation rail, resizable 320px input panel, coordinate plane and 222px math keyboard follow the reference layout. Below 700px, the input panel stacks above the graph. The menu collapses/restores it; the header's keyboard button remains available when the keyboard is closed. The panel divider supports dragging and Left/Right/Home/End keys. The keyboard scrolls internally on narrow screens. On desktop, Iterations expands to fit the full table, while Function and Solver retain their own panel width.

Function, Solver and Iterations panels retain their component instances and input values. Method switching preserves the hidden second Secant guess. Reset clears the expression, restores Secant and its default parameters, and clears results; it preserves navigation and graph view. Editing an expression or parameter clears previous results. Graph bounds are independent of initial guesses. Drag the graph to pan, scroll to zoom, or use its buttons. With the graph focused, arrow keys pan, `+`/`-` zoom and `0` resets the view.

The math keyboard always edits the function expression, including when opened from another panel. It restores the Function panel before inserting, replaces selected text, and preserves the caret. Its return key opens Solver; Enter in a numeric field moves to the next field or focuses Calculate. Only activating Calculate runs the solver. Examples and physical typing use the same input event path. Nonempty expressions are never presented as mathematically validated.

## Responsibilities

| Module | Responsibility |
| --- | --- |
| `app/__init__.py` | Flask factory, home route and API blueprint registration |
| `app/json_provider.py` | Reject nonstandard JSON constants and prevent NaN/Infinity serialization |
| `app/math_engine/expressions.py` | Public compiler entry point and shared callable/parser protocols |
| `app/math_engine/expression_normalization.py` | Supported notation conversions and original source positions |
| `app/math_engine/expression_tokens.py` | Full-coverage lexer and implicit multiplication by token adjacency |
| `app/math_engine/expression_symbols.py` | Exact shared constant/function allowlist |
| `app/math_engine/expression_ast.py` | Immutable nodes, recursive validation and canonical rendering |
| `app/math_engine/expression_parser.py` | Bounded parser with mathematical operator precedence |
| `app/math_engine/expression_evaluation.py` | Reusable compiled function and finite real domain checks |
| `app/math_engine/differentiation.py` | Derivative preparation protocol |
| `app/math_engine/derivative.py` | Symbolic d/dx rules and original power-branch analysis |
| `app/math_engine/derivative_ast.py` | Bounded derivative AST construction and controlled reductions |
| `app/math_engine/derivative_evaluation.py` | Compiled derivative, original-domain checks and rule restrictions |
| `app/math_engine/contracts.py` | Pure solver interfaces, typed unrounded traces, results and stop codes |
| `app/math_engine/errors.py` | Structured expression, syntax, domain and workload errors |
| `app/math_engine/numerical_guards.py` | Internal workload policy, strict step checks and residual diagnostics |
| `app/math_engine/secant_arithmetic.py` | Scale-aware denominator checks and stable secant intercept arithmetic |
| `app/services/solver_service.py` | Method-specific request validation, compile-once solves, lazy Newton derivative preparation and evaluated initial points |
| `app/services/solver_serialization.py` | Shared finite response validation, method columns, unrounded rows and terminal/residual diagnostics |
| `app/services/expression_service.py` | Expression/derivative preparation, evaluation and bounded point sampling |
| `app/services/sampling_service.py` | Validated viewport sampling, bounded midpoint refinement and discontinuity gaps |
| `app/services/calculation_service.py` | Orchestrate validation, one solve and shared snapshot serialization |
| `app/routes/` | Thin sampling/solver HTTP adapters and shared JSON error translation |
| `methods/newton_raphson.py` | Guarded pure recurrence over prepared function/derivative callables |
| `methods/secant.py` | Guarded pure Secant recurrence with cached function values and completed-update traces |
| `templates/index.html` | Metadata, Flask static URLs, application mount and module entry |
| `static/js/main.js` | Mount and page lifecycle cleanup |
| `static/js/api.js` | Optional solver/sampling HTTP adapters, structured request errors and explicit unavailable errors |
| `static/js/api-contracts.js` | Finite JSON, nullable estimates, method trace and sampling response checks |
| `static/js/format-value.js` | Shared nine-decimal/scientific display formatting, booleans and absent values |
| `static/js/icons.js` | Shared static SVG icons, no remote icon dependency |
| `static/appearance/appearance-config.js` | Supported values, labels, versioned schema, defaults and shared validation |
| `static/appearance/appearance-service.js` | Immutable preferences, root theme attributes, persistence and storage events |
| `static/appearance/appearance.css` | All eight palettes and semantic color/shadow tokens |
| `features/workspace/workspace.js` | Create shell regions, mount components and handle panel resizing |
| `features/workspace/workspace.css` | Workspace grid, sizing and responsive positioning |
| `features/workspace/workspace-controller.js` | Connect callbacks, validate calculation requests, render state, cancel requests and guard against stale responses |
| `features/workspace/workspace-plot.js` | Debounced sampling, plot request cancellation and independent curve/marker lifetimes |
| `features/workspace/calculation-markers.js` | Calculation snapshot to initial/root/last-estimate marker mapping |
| `features/workspace/workspace-state.js` | Instance-local state: active panel, input values, method, parameters, graph bounds, keyboard, calculation status/results |
| `features/calculator/method-config.js` | Method metadata, visible fields and defaults, reusing the prepared configuration file |
| `features/calculator/calculation-presentation.js` | Bind results to method schemas using the submitted numeric tolerance; calculation-specific empty-table states |
| `features/calculator/residual-diagnostics.js` | Bind server residual assessments to warning text and marker decisions |
| `features/calculator/solve-request.js` | Validate and copy only supported public solver parameters before HTTP requests |
| `features/calculator/parameter-validation.js` | Whole signed decimal/scientific text validation and positive finite tolerance |
| `components/app-header/` | Branding and persistent panel/keyboard controls |
| `components/navigation-rail/` | Panel destinations and active state |
| `components/function-editor/` | Raw expression text, selection, insertion, examples and inline errors |
| `components/solver-controls/` | Method selection, numeric inputs, validation, Calculate and Reset callbacks |
| `components/function-graph/` | Canvas grid, ticks, equal axis scale, pan/zoom, resize observer, series and markers |
| `components/function-graph/graph-markers.js` | Semantic marker shapes, Canvas labels and accessible legend |
| `components/math-keyboard/` | Keyboard groups and emitted editing actions |
| `components/result-summary/` | Empty/error states and root, function value, convergence, count and stopping reason |
| `components/iteration-table/` | Method-independent column/row rendering and empty state |
| `components/appearance-settings/` | Reusable native modal for presets, panel position, density and appearance reset |

Each component owns its CSS and instance-local DOM references. Components do not import siblings. Factories return an `element` and `destroy()`; the workspace's returned cleanup function releases listeners, observers, animation frames, timers and requests.

## Sample calculation preview

In **Solver**, choose Secant or Newton–Raphson and click **Load sample calculation**. This replaces the expression and relevant parameters with a recorded example for `x^3 - 2*x - 5`, using `x0 = 2`, `x1 = 3` for Secant and tolerance `0.000001`. The result summary is brought into view; select **Iterations** in the navigation rail to inspect its table.

Both displays label the output **Sample data**. The Secant example has six iterations and Newton–Raphson has four, approaching `2.094551481542327`. Fixtures live in `app/static/features/calculator/sample-calculations.js`; table values are rounded for readability. Loading them performs no solver request; its expression is plotted through the ordinary sampling API. Recorded previews do not create calculation markers. Calculate runs the real solver and replaces the preview. Editing inputs invalidates the preview; Reset clears it. Samples are optional and are not saved between reloads.

The iteration table follows the spreadsheet column order, with method-specific column definitions in `features/calculator/method-config.js`:

| Method | Columns in order |
| --- | --- |
| Secant | Iteration, xᵢ, xᵢ₊₁, f(xᵢ), f(xᵢ₊₁), xᵢ₊₂, absolute step, tolerance check |
| Newton–Raphson | Iteration, xᵢ, f(xᵢ), f′(xᵢ), xᵢ₊₁, absolute step, tolerance check |

Sample row indices begin at 0; the result summary still reports the number of completed iterations. The final header shows the calculation's tolerance (the sample uses `0.000001`), and the cells show **TRUE** when the supplied step is below that tolerance, otherwise **FALSE**. These boolean values are recorded in the sample or supplied by the backend. The table does not calculate convergence. Secant's absolute step heading is `|xᵢ₊₂ − xᵢ₊₁|`, matching the new-versus-previous estimate difference used by the reference sheet's error values; Newton uses `|xᵢ₊₁ − xᵢ|`.

Numbers display up to nine decimal places, with scientific notation for very small or large nonzero values. Stored fixture values retain their precision. On desktop, the Iterations panel uses a content-sized Grid track so both method tables fit without horizontal scrolling when the viewport has sufficient room. Its width is independent of Function/Solver, and its divider can widen it further while respecting the table's minimum width. Left/right placement and both densities are supported. On narrow screens, the panel keeps the stacked layout, and tables scroll internally with the iteration column pinned rather than shrinking the numbers. `createIterationColumns(method, tolerance)` returns independent column definitions with the tolerance header and descriptive tooltips. For the spreadsheet format, Secant rows use `iteration`, `xi`, `xi1`, `fxi`, `fxi1`, `xi2`, `error`, `withinTolerance`; Newton rows use `iteration`, `xi`, `fxi`, `dfxi`, `xi1`, `error`, `withinTolerance`. The backend supplies these values, including the derivative and tolerance boolean. The controller uses the existing method column definitions, while injected adapters may still supply generic `columns`/`rows`.

## Iteration table and result binding

Phase 07 binds one calculation snapshot to the table, summary and graph markers. `solver_serialization.serialize_iteration_rows()` preserves every completed raw record, including terminal and partial failure rows; the original import from `solver_service` remains available. The API supplies matching method columns. `method-config.js` remains the frontend presentation schema; `calculation-presentation.js` fills in those columns when an injected adapter omits its schema. Live tolerance headings use the numeric tolerance submitted to the solver, so an input such as `0.00000100` displays `0.000001`. No UI component recalculates the recurrence, tolerance boolean or residual quality.

Exact initial roots show **No updates required**, zero iterations and no dummy row. Failures before any completed update show **No completed updates** with the solver's reason. Loading, invalid, stale and unavailable states have their own table messages. Every update remains available, including runs beyond 50; rows are assembled off-document and inserted together. The table fits the available panel height so its final row stays visible without a second vertical panel scroll. The focusable scroll region supports keyboard navigation to the final row and horizontal scrolling on mobile.

The result summary uses the same number formatter as the table, retains the signed function value, reports the completed count and stopping reason, and displays an em dash for absent values. Hovering a numeric summary value shows its full stored precision. A separate residual warning reflects the solver's diagnostic without adding table columns or changing convergence. Approximate-root markers require both solver convergence and a positive residual-quality diagnostic. Nonconverged results, large residuals and generic adapters without that diagnostic use the available last estimate instead. Sample previews retain **Sample data** provenance, create no calculation markers, and are replaced by a live request when Calculate is pressed.

## Appearance and layout preferences

The header's **Appearance** button opens eight original elemental presets: Fire, Water, Air and Earth, each in Light and Dark. Light uses a white page/graph background; Dark uses black with distinct tinted surfaces. These original palettes use no official franchise assets. Preset tiles show the actual palette strip and a checkmark, and expose `aria-pressed`. Changes apply immediately. The native dialog contains keyboard focus, supports Escape, restores focus to its opener and scrolls on small screens.

All color values are centrally editable in `app/static/appearance/appearance.css`. Both the document root and tile previews consume these declarations. Shared semantic tokens cover backgrounds, text/muted text, surfaces, control borders, decorative dividers, accents/on-accent text, focus rings, graph grid/axes/curve/markers, status colors and shadows. Components use `var(--color-...)` in their own stylesheets. Success, warning and error retain semantic colors independent of the element; result and error messages also contain descriptive text. No theme/layout animations are introduced.

`appearance-config.js` defines labels, supported element/mode/position/density values, schema version 1, the storage key and defaults. `validatePreferences()` is shared by startup, updates and storage events. To add an elemental palette, add its value/label to `ELEMENTS`, then add Light and Dark selectors in `appearance.css` for both `:root` and `[data-appearance-preview]`, following an existing element. Supply surface, accent, hover, accent-soft, secondary, border, divider and graph colors; shared foreground/status tokens may be inherited if they maintain contrast. The settings UI derives its tiles from the configuration. Extend the contrast/preset checks when adding a palette.

Preferences are independent values:

```json
{
  "version": 1,
  "element": "fire",
  "mode": "light",
  "panelPosition": "left",
  "density": "comfortable"
}
```

On first visit, Fire uses the system's light/dark preference, resolved into one supported preset. Saved preferences restore on later visits; no ninth system preset is stored. Reset removes only this application's key and restores Fire, the current system mode, Left and Comfortable. Palette selection leaves layout unchanged, and layout selection leaves element/mode unchanged. Appearance reset preserves calculator inputs/results; the solver's Reset action preserves appearance.

`appearance-service.js` owns all localStorage access under `secantadia.appearance.v1`. It validates stored JSON and each supported field, ignores unknown fields, resets unsupported versions, and falls back safely on corrupt or unavailable storage. Storage errors leave the session usable in memory. `getPreferences()` returns a frozen copy; `updatePreferences(partial)`, `resetPreferences()` and `subscribe(listener)` form the public interface. Subscriptions return an unsubscribe function, and `destroy()` releases the storage listener. Other tabs receive changes via `storage` events without writing them back, preventing feedback loops.

The module entry point loads in the document head with preload hints and progressive render blocking. It creates the service and applies `data-element`/`data-mode` to `<html>` before mounting visible components, using the same validation/default logic as later updates. This reduces the initial theme flash without a separate inline bootstrap. Native controls inherit the appropriate `color-scheme`.

The workspace controller connects settings callbacks to the service and applies `data-panel-position` and `data-density` through the workspace interface. `workspace.css` controls Grid areas: the navigation rail and panel move together to the opposite side. DOM focus order remains stable: header, navigation, panel, graph, keyboard. Components, active panel, expression, guesses, results and editor selection are retained. The resize divider reverses its drag/arrow direction on the right. Narrow screens stack the panel above the graph and retain the saved desktop side for the next wider viewport.

Comfortable spacing tokens are defined in `css/tokens.css` and Compact overrides them on the workspace in `workspace.css`. Compact reduces panel padding, field gaps, header/navigation sizing and keyboard key height while retaining readable font sizes. Layout changes preserve graph center and zoom; responsive bounds adapt to the available aspect ratio.

The canvas graph reads resolved CSS tokens through `components/function-graph/graph-theme.js`. The controller calls `refreshAppearance()` after a preference change; redraws retain viewport, series and markers. Visual changes do not issue solver or sampling requests; samples already loaded remain available. Expression changes and user-driven graph pan/zoom still request samples when a sampling backend is connected. Optional explicit series/marker colors are preserved; callers supplying them must choose colors with suitable contrast in both modes.

## Move the function editor

The editor has no knowledge of the workspace or parent positioning. Append its element to any container:

```js
import { createFunctionEditor } from "./components/function-editor/function-editor.js";

const editor = createFunctionEditor({
  value: "sin(x)",
  onChange: expression => console.log(expression),
});
document.querySelector("#another-container").append(editor.element);
editor.insertText(" + x");
editor.setError("A message from the mathematical parser");
// Later: anotherContainer.append(editor.element), or editor.destroy().
```

Load its stylesheet (or `css/main.css`) and the shared tokens/appearance/base styles. Its interface includes `getValue()`, `setValue(value)`, `insertText(text)`, `setConnected(connected)`, `setError(message, source?)`, `focus()`, `backspace()`, `moveCursor(direction)` and `destroy()`. Error sources keep sampling from clearing a solver error; `setError("")` clears all sources. `setValue` synchronizes state without emitting an event; insertion emits the normal input event. The raw expression is stored separately from labels and examples; no expression evaluation or formatted preview is performed.

## Add another panel

1. Create its component JS/CSS and import the CSS in `css/main.css`.
2. Add a destination to `PANEL_ITEMS` in the navigation component.
3. Add a `data-panel` section and a title in `workspace.js`, mount the component once, and include its cleanup.
4. Pass callbacks through the controller. Store shared data in `workspace-state.js`, subscribe/render through the controller, and continue using `activePanel` to hide/show panel sections. Keep region placement in `workspace.css`.

## Flask APIs and workspace integration

**Connected:** Flask serves the page, static assets, `POST /api/sample` and `POST /api/solve`. The application entry point explicitly configures both API URLs; standalone workspaces can inject another adapter or keep capabilities disconnected.

**Implemented in Python:** The `app/math_engine/` package provides a restricted expression compiler, real evaluator and symbolic derivative compiler, exposed through `app/services/expression_service.py`. The solver service prepares the expression once per solve and calls the pure recurrence in `methods/secant.py` or `methods/newton_raphson.py`. Only Newton prepares a derivative, lazily once per solve. Thin HTTP routes delegate to the sampling/calculation services and translate invalid requests or expressions into structured JSON errors with HTTP 400. See the grammar and usage below.

Both endpoints require JSON and cap request bodies at 16 KiB. Malformed JSON, nonstandard NaN/Infinity constants, invalid fields and invalid expressions return HTTP 400 with `{ "error": "message", "code": "...", "field": "...", "position": 0 }`; field and position are included when available. Oversized bodies return JSON with HTTP 413. Expression length, token count, tree size and depth remain bounded by the shared compiler policy. Finite output validation and the JSON provider prevent nonfinite numbers from reaching the browser. Algorithmic nonconvergence returns HTTP 200 with its completed trace and stopping reason.

**Shared contracts:** Differentiation and solver protocols, structured expression/derivative errors, typed unrounded method traces, a shared result contract and bounded safeguards. The result holds the last finite approximation and signed function value (both nullable), completed update count, convergence flag, machine-readable stop code, reason, trace, nullable terminal absolute step and a residual-quality diagnostic. Trace keys match the existing method tables exactly.

Tolerance is the only user-configurable stopping criterion. Secant shows `x0`, `x1` and tolerance; Newton shows `x0` and tolerance. Defaults remain Secant, `x0 = 2`, `x1 = 3`, tolerance `0.000001`. Hidden `x1` survives method changes and Newton sample loading. Both client request validation and `parse_solve_request()` accept only the method's guesses and a positive finite tolerance, alongside expression/method metadata. Unknown or legacy workload fields are rejected, including fields supplied outside `parameters`. The solver route translates `SolverRequestError` into a JSON HTTP 400.

Numeric controls accept complete signed decimal/scientific strings, including `.5`, `2.` and `-2e+3`, with optional surrounding whitespace. Hexadecimal/binary/octal notation, blanks, trailing text and nonfinite conversions are rejected. API parameters must be JSON numbers, excluding booleans and strings. Equal Secant guesses produce an `x1` field error unless they evaluate to an exact initial root; that shortcut still returns zero updates.

`numerical_guards.py` centralizes the internal emergency ceiling of 10,000 completed updates, the function-evaluation budget, bounded cycle history and expression/sampling size caps. These are protective aborts, never user settings or normal convergence criteria. `SolveGuard` supports a smaller private ceiling for isolated tests only; request validation cannot inject it. Expression and derivative compilation enforce tree limits; both solvers charge callable evaluations and completed updates. Strict absolute step `error < tolerance` and exact evaluated zero are the only successful stop codes; stagnation, cycles, domain failures, invalid updates and resource exhaustion cannot claim convergence. A small residual is diagnostic only.

The shared calculation serializer supplies nullable `root`/`functionValue`, `iterations`, `converged`, `stopCode`, `stoppingReason`, nullable `absoluteStep`, boolean `residualWarning`, `residualQuality`, `columns`, unrounded `rows` and backend-evaluated `initialPoints`. Null estimates remain unavailable, rather than becoming zero. Server and browser checks enforce `iterations === rows.length`, complete finite method rows and agreement between the final row, root estimate and absolute step. Converged calculations always have evaluated finite estimates. The controller attaches the committed expression/method/parameter snapshot; injected adapters can still supply their own table schemas.

The adapter is configured at the mount point in `static/js/main.js`:

```js
import { createApi } from "./api.js";
const unmount = mountWorkspace(document.querySelector("#app"), {
  api: createApi({ solverUrl: "/api/solve", samplingUrl: "/api/sample" }),
});
```

These are the live Flask routes. Configure either capability independently. The adapter POSTs JSON and preserves error status, code, field and source position on `ApiRequestError`. Its expected contracts are:

- Solver request: `{ expression, method: "secant" | "newton", parameters: { x0, x1?, tolerance } }`, with numeric parameter values; `x1` is required for Secant and excluded for Newton. Response: `{ root, functionValue, iterations, converged, stopCode, stoppingReason, absoluteStep, residualWarning, residualQuality, columns: [{ key, label, title? }], initialPoints: [{ x, y, role }], rows: [{ ...columnValues }] }`. Failed calculations may have null estimates; converged calculations require finite estimates.
- Sampling request: `{ expression, viewport: { xMin, xMax, yMin, yMax } }`. Response: `{ series: [{ points: [{ x, y }, null, ...], color? }], markers?: [{ x, y, label?, color? }] }`. Insert `null` between continuous segments at discontinuities. Do not return points connected across an asymptote.

`graph.setSeries(series)` and `graph.setMarkers(markers)` accept the same arrays directly. `getViewport()`/`setViewport(bounds)` expose graph bounds, and `setStatus(message)` manages its connection/error message. Sampling is debounced after expression/view changes; solving happens only on Calculate. Both request paths abort superseded work and reject late responses. The browser suites exercise real APIs as well as deferred fixtures for request lifecycle checks.

The workspace maps expression errors to the Function editor and numeric field errors to Solver. Completed algorithmic failures still render their partial table, last estimate and stopping reason. Editing any input clears the previous result; Reset restores default inputs while preserving appearance, navigation and graph view. Sampling and solving retain separate cancellation/version guards, including invalid submissions and teardown. Sampling success cannot clear an outstanding solver error. Explicit sample previews never invoke the solver, and appearance/view changes or Enter navigation do not calculate.

## Live Cartesian plotting and calculation markers (phase 06)

`POST /api/sample` accepts only `expression` and a `viewport` object with finite numeric `xMin`, `xMax`, `yMin` and `yMax`. Both spans must be positive and finite. Invalid syntax or viewport input returns JSON HTTP 400. A valid expression with no real values in the viewport returns a gapped series with HTTP 200.

`sampling_service.py` compiles once through the expression service, then uses 400 base intervals (401 points, plus zero when needed), one midpoint check per interval and up to four levels of local refinement. Every evaluation, including refinement and domain failures, counts toward the shared 1,001-point ceiling. Returned coordinates are actual evaluations. Undefined values and unresolved suspected poles become `null` separators. Midpoint curvature checks also conservatively break unresolved offscreen spikes. **Finite sampling cannot guarantee detection of every discontinuity or arbitrarily narrow feature**; an offscreen gap can also conservatively hide part of a continuous steep curve.

The frontend debounces sampling by 250 ms and requests a horizontal margin around the visible range so ordinary panel/layout resizes can reuse the curve. Pan, zoom, graph reset, Fit and window resize sample the view without solving. Appearance changes redraw cached data without sampling or solving. Resize preserves the graph center and equal axis scale; user navigation is retained when guesses change or a solve completes. **Fit calculation markers** is an explicit graph action.

Calculation markers are derived exclusively from a committed solver snapshot:

| Role | Position | Appearance |
| --- | --- | --- |
| Initial x₀ | Backend-evaluated `(x0, f(x0))` | Circle, initial marker token |
| Initial x₁ (Secant only) | Backend-evaluated `(x1, f(x1))` | Square, second initial marker token |
| Approximate root | Accepted estimate `(root, 0)` using the exact result x | Diamond, success token |
| Last estimate | Last finite `(root, f(root))` after failure or suspicious residual | Cross, warning token and explanatory label |

Initial values reuse checked solver evaluations. When an exact initial root short-circuits Secant before x₁ is visited, the remaining point is evaluated once with the same compiled expression for display. Undefined initial points have no marker. Exact initial roots need no iteration rows or derivative. An approximate-root marker requires convergence and a satisfactory scale-aware residual assessment; step convergence with a suspicious residual retains a last-estimate label. This presentation rule does not alter the solver's step-based convergence contract.

`workspace-plot.js` owns curve samples and optional sampling markers separately from calculation markers. It merges markers for rendering, so late sampling responses cannot erase a current calculation. Expression/method/guess/tolerance edits and Reset invalidate calculation markers. Solver-only parameter edits retain the valid curve and issue no sampling request. Both request paths use AbortController plus independent version guards; edits, repeated solves, reset and teardown reject late responses. The graph legend exposes labels and stopping explanations, and marker shapes distinguish roles independently of color. Colors resolve through `graph-theme.js` and centralized semantic tokens in all eight presets.

Optional selected-iteration secant/tangent geometry is deferred; the core graph does not add table columns or recompute a solve.

Recorded reference run for `x^2-2` at tolerance `0.000001`: Secant from 1 and 2 completed 6 updates with root `1.4142135623730954` and signed residual `8.881784197001252e-16`. Newton from 1 completed 5 updates with root `1.4142135623730951` and signed residual `4.440892098500626e-16`. The marker x coordinates retain these full values; labels are rounded for readability.

Verified on 2026-12-08: **122 Python tests passed** and all five Chromium browser suites passed: workspace smoke, appearance, graph lifecycle, iteration binding and Phase 08 integration. Coverage includes both live solvers, finite response contracts, request size/JSON/numeric rejection, field/syntax errors, nullable failures, exact initial roots, partial traces, all 76 Secant/67 Newton updates, curve discontinuities, stale request/teardown guards, explicit previews, hidden guess retention, reset/view/appearance isolation and 390px/320px layouts. No browser exceptions or unexpected asset/API failures were observed. Screenshots are written to ignored `.artifacts/`.

## Function validation, normalization and evaluation

The compiler accepts a single real function of lowercase `x`. Names are case-sensitive. It reads every input character and constructs its own mathematical AST; it uses no dynamic code execution, variable replacement, symbolic simplification or third-party parser dependency.

| Syntax | Convention |
| --- | --- |
| Numbers | ASCII decimal and scientific notation, such as `2`, `.5`, `1.`, `1e-3`, `1E+2`; literals must be finite |
| Names | `x`, `pi` or `π`, and `e`; no other variables |
| Functions | Exactly one parenthesized argument for `sin`, `cos`, `tan`, `exp`, `ln`, `log`, `sqrt`, `abs` |
| Logs and trig | `ln` is natural log, `log` is base 10, trig uses radians |
| Operators | `+ - * / ^`, parentheses and unary `+`/`-`; signed operands such as `x+-2` and `--x` are allowed; `**` is rejected |
| Precedence | Powers associate right: `2^3^2 = 2^(3^2)`; power precedes leading signs: `-x^2 = -(x^2)`; signed exponents such as `2^-3` are allowed |
| Products | Explicit multiplication and token adjacency: `2x`, `3(x+1)`, `(x+1)(x-1)`, `x(x+1)`, `2sin(x)`, `2exp(x)`, `2π`; multiplication/division associate left, so `2/3x = (2/3)*x`; use `2/(3x)` for the alternative |
| Normalization | Trim outer whitespace; map `−` to `-`, `×`/`·` to `*`, `÷` to `/`; a contiguous superscript integer run has an optional leading `⁺`/`⁻`, so `x²³` means `x^23` and `x⁻²` means `x^(-2)` |
| Optional label | Strip one anchored lowercase `f(x)=` or `y=` (with optional whitespace); other equations or equals signs are rejected |

Whitespace separates tokens rather than joining them. Complete adjacent identifiers such as `sinx`, `xy`, `xsin(x)` and `pi2` are rejected; use an explicit operator or separate unambiguous tokens. Adjacent number literals (`2 3`, `1.2.3`) are rejected. A number immediately followed by `e`/`E` must have a complete scientific exponent, except the exact function name `exp`; write `2*e` for multiplication by Euler's constant. Accessors, assignments, indexing, arrays, strings, object syntax and unexpected punctuation are unsupported. `sqrt(x)` uses the function spelling; a standalone `√` is unsupported.

Syntax validation does not evaluate the function: `sqrt(x)`, `ln(x)` and even `1/0` compile, and domain checks run for each x. Division by zero, negative square roots, nonpositive logarithm arguments and `0^0` raise `ExpressionDomainError`. Zero to a negative power is undefined. Negative bases require an integer-valued exponent; fractional exponents, including `(-8)^(1/3)`, are rejected rather than inferred as real roots. Every intermediate result must be finite; floating-point underflow to zero is accepted. No cancellation removes holes: `(x^2-1)/(x-1)` still fails at x=1, and `0*(1/x)` still fails at x=0. Constant functions, including zero, are valid.

For `tan(t)`, the evaluator rejects `abs(cos(t)) <= 1e-12` as at or too close to a pole at an odd multiple of `pi/2`; other finite arguments use Python's floating-point math functions. Inputs must be finite Python `int`/`float` values, excluding booleans; numeric strings, complex values and integers too large for a finite float are rejected even for constant functions.

```python
from app.services.expression_service import (
    prepare_expression, evaluate_expression, sample_expression,
)

function = prepare_expression("f(x)=2x²−3x+1")  # Compile once per solve/request.
assert function.source == "f(x)=2x²−3x+1"       # Original raw text is preserved.
assert function.canonical == "(((2*(x^2))-(3*x))+1)"
assert evaluate_expression(function, 2) == 3
assert function(2) == 3                        # Same callable for future methods.
points = sample_expression(function, [0, 1, 2])
assert [point.value for point in points] == [1, 0, 3]
```

`CompiledExpression` exposes read-only `source`, `canonical`, and the recursively validated immutable `ast`. Canonical text uses explicit products and parentheses. `prepare_expression()` and `math_engine.expressions.compile_expression()` use the same restricted compiler; `evaluate_expression()`, `sample_expression()` and `prepare_derivative()` consume the prepared expression without reparsing. Differentiation uses its AST directly.

`sample_expression()` returns ordered `ExpressionSample` records (`x`, nullable `value`, nullable `error_code` and `reason`). A finite x outside the function domain produces a failed sample; an invalid x fails the request. These records are point evaluations, not graph polylines. The separate viewport sampling service performs bounded midpoint checks and inserts discontinuity gaps before sending graph series.

Failures share `ExpressionError` with `code`, `reason` and nullable `position`. Syntax errors use `expression_syntax` and zero-based offsets into the original raw source, including after label removal and Unicode conversion. Per-point domain failures use `expression_domain`; workload failures use `expression_resource`. Services propagate these structured errors for the HTTP routes to translate.

Compiler limits are fixed in `app/math_engine/numerical_guards.py`: 512 raw characters **before trimming**, 256 tokens **including inserted multiplication** (excluding the end marker), 256 AST nodes and depth 32. Parsing also bounds grouping, sign and power recursion to 32 levels including the root. Point sampling caps even lazy/infinite iterables at 1,001 evaluations. There are no request-controlled expression budgets. Each evaluation visits at most the validated node count, and each sample request reuses that same tree.

## Symbolic differentiation for Newton–Raphson

`derivative.py` compiles d/dx from the validated expression AST. It supports constants, x, unary signs, sums, differences, products, quotients, constant powers, general powers and every approved function. It uses recursive rules and controlled reductions, with no new dependency, dynamic code execution or numerical differentiation. Newton's recurrence contains no differentiation rules.

| Construct | Rule |
| --- | --- |
| `u*v`, `u/v` | `u'*v+u*v'`, `(u'*v-u*v')/v^2` |
| `u^n` with constant n | `n*u^(n-1)*u'`; exponents 0 and 1 are handled separately |
| `u^v` | `u^v*(v'*ln(u)+v*u'/u)` on the supported positive-base branch |
| `sin(u)`, `cos(u)`, `tan(u)` | `cos(u)*u'`, `-sin(u)*u'`, `u'/cos(u)^2` |
| `exp(u)`, `ln(u)`, `log(u)` | `exp(u)*u'`, `u'/u`, `u'/(u*ln(10))` |
| `sqrt(u)` | `u'/(2*sqrt(u))`, requiring a positive argument for variable u |
| `abs(u)` | `(u/abs(u))*u'` away from zero; structurally nonnegative u reduces to u' |

Constant integer powers work at negative bases and do not introduce artificial singularities at zero: the derivative of `x^2` at zero is zero. Original `0^0` remains invalid. Variable exponents and constant noninteger powers conservatively require positive bases, apart from constant bases 0 and 1, which have zero derivative wherever the original expression is valid. Unsupported power branches are checked even inside discarded factors, so `0*((-2)^x)` does not acquire a misleading derivative at isolated integer points.

`abs(x)` at zero reports `nondifferentiable`. The supported nonnegative proof recognizes nonnegative constants, even nonnegative integer powers, squares written as `u*u`, `abs`, `sqrt`, `exp`, unary plus, and sums/products of proven nonnegative terms. This proves `abs(x^2)` has derivative zero at zero. It is intentionally incomplete: expressions such as `abs(-x^2)`, `abs(x^3)` and `sqrt(x^4)` still report an unestablished derivative at zero. There is no general sign analysis, cancellation or limit proof. Checks can remain conservative even when an outer zero factor makes a composition differentiable.

Every derivative evaluation checks the original function's validity before evaluating rule restrictions and the derivative formula. Thus `(x^2-1)/(x-1)` still fails at x=1, and a zero derivative cannot hide `0*(1/x)` at zero. Compiled output and intermediate derivative trees use the same approved AST nodes, 256-node limit and depth 32. The derivative formula plus all restriction subtrees together must fit 256 nodes; the original domain check separately uses its already bounded input tree. Expressions that exceed derivative limits remain available for ordinary evaluation and Secant solves.

```python
from app.services.expression_service import prepare_expression, prepare_derivative
from app.services.solver_service import parse_solve_request, solve_newton

function = prepare_expression("x^3-x-2")
derivative = prepare_derivative(function)  # No second parse.
assert derivative(2) == 11
print(derivative.canonical)               # Readable symbolic formula.

result = solve_newton(parse_solve_request({
    "expression": "x^3-x-2", "method": "newton",
    "parameters": {"x0": 2, "tolerance": 1e-6},
}))
assert result.converged
```

Use the compiled derivative callable to retain its domain policy; reparsing the canonical formula alone would omit the original function and restriction checks. Its `source` preserves the original input, while `canonical` and `ast` describe the derivative.

The service compiles the derivative only when the first Newton update needs it and reuses it at each current iterate. A valid exact root stops before differentiation, including `abs(x)` or `sqrt(x)` at zero. Newton distinguishes original `domain_error`, `derivative_domain_error`, `nondifferentiable`, `unsupported_derivative` and `zero_derivative` stops. In the expression API their corresponding error codes are `expression_domain`, `derivative_domain`, `nondifferentiable` and `unsupported_derivative`; a valid zero slope is a numeric value. No failure triggers a finite-difference fallback.

Newton reports `zero_derivative` only for an evaluated zero slope. Finite nonzero derivatives are accepted regardless of scale; the quotient, candidate and absolute step must remain finite. Candidate-domain failures retain the last successfully evaluated iterate and count no failed update. See the phase 05 solver details below. The implementation is callable from Python and through the connected browser solver API.

## Secant Method for Root-finding

Phase 04 is implemented by `methods/secant.py`. It consumes a prepared real evaluator, finite `x0`/`x1` and positive finite tolerance. The method is open: guesses need not bracket a root, and no derivative, damping or fallback method is used. Parsing and service orchestration remain in `app/services/`; floating-point intercept arithmetic is isolated in `app/math_engine/secant_arithmetic.py`.

The recurrence and absolute step are:

```text
x2 = x1 - f(x1) * (x1 - x0) / (f(x1) - f(x0))
error = abs(x2 - x1)
withinTolerance = error < tolerance
```

Inputs are validated before evaluation. `f(x0)` is evaluated first and returns immediately if it is zero; otherwise `f(x1)` is evaluated and checked. Either initial root produces zero updates and no rows. Equal guesses are rejected after these shortcuts. Each subsequent candidate is evaluated once, and its signed function value is cached for the next update and terminal residual. A failed evaluation preserves the last successfully evaluated estimate and all completed rows.

`SecantStep` retains exactly the existing eight columns and their order: `iteration`, `xi`, `xi1`, `fxi`, `fxi1`, `xi2`, `error`, `withinTolerance`. Indices begin at zero and count completed updates only. Candidate `f(x2)` remains internal. Values are unrounded. The final completed row is included even on exact zero, stagnation or cycle termination; its boolean always uses the strict step comparison, independently of the stopping reason. A step equal to tolerance is FALSE.

Termination checks follow the reference order: exact evaluated zero, stagnation, strict tolerance, then cycle detection. The shared stop codes include `exact_zero`, `tolerance`, `stagnation`, `cycle`, `invalid_input`, `zero_denominator`, `domain_error`, `invalid_update` and `safety_limit`. A safety abort always has `converged=False`. Only exact evaluated zero and strict step tolerance claim convergence. A suspicious residual is retained in `residual_quality` and called out in the tolerance-stop reason; its scale-aware diagnostic does not control termination.

Denominator reliability is checked relative to the function-value scale with a fixed internal floor of eight machine epsilons. It is independent of the user's tolerance and accepts scaled functions such as `1e-20*(x^2-2)`. Power-of-two scaling avoids overflowing intermediate differences/products when the intercept is representable. The equivalent formula anchored at the smaller residual reduces cancellation. Unrepresentable candidates or absolute steps abort without adding a row.

An evaluated zero is a floating-point observation, not proof of a mathematical root. Secant uses the compiled evaluator's `evaluate_for_solver()` path to reject detectable underflow in nonzero literals, multiplication, division, powers and `exp`. This path reuses the same AST in one evaluation; ordinary expression evaluation and sampling retain their existing floating-point behavior. A custom float-only callable must signal its own underflow, since the origin of a returned zero cannot otherwise be recovered.

```python
from app.services.solver_service import parse_solve_request, solve_secant

result = solve_secant(parse_solve_request({
    "expression": "x^3-2*x-5", "method": "secant",
    "parameters": {"x0": 2, "x1": 3, "tolerance": 1e-6},
}))
assert result.converged
assert result.updates == 6
print(result.approximation)   # 2.094551481542327
print(result.function_value)  # Signed residual: 3.552713678800501e-15
```

`tests/test_secant.py` checks every cubic row against an independent recurrence and verifies its residual with a separate polynomial evaluator. It checks the square-root reference steps, same-sign guesses, scaled functions, exact initial roots, strict equality, invalid inputs, failed candidate traces, cancellation, overflow, underflow, stagnation, cycles and injected safety aborts. An exact-rational oracle derives 76 updates for `x^2` from guesses 1 and 2 at tolerance `1e-16`, demonstrating that normal convergence continues beyond 50 updates. The solver's signature exposes no iteration budget. The calculation service serializes these unrounded traces through the solver HTTP route; frontend column definitions retain the table schema.

## Newton–Raphson Method for Root-finding

Phase 05 is implemented by `methods/newton_raphson.py`. The pure solver consumes a prepared function, a symbolic derivative evaluator, finite `x0` and positive finite tolerance. `app/services/solver_service.py` compiles the expression once and prepares the derivative lazily on its first evaluation. Differentiation rules stay in `app/math_engine/`; the recurrence does not require `x1` or accept a client iteration budget.

```text
dfxi = f'(xi)
xi1 = xi - fxi / dfxi
error = abs(xi1 - xi)
withinTolerance = error < tolerance
```

Inputs are validated before function evaluation. A valid exact initial root returns zero updates without compiling or evaluating the derivative, including `x^2`, `abs(x)` and `sqrt(x)` at zero. Each candidate function value is evaluated once through the checked solver path and cached for the next update and final signed residual. The symbolic derivative wrapper separately retains its original-domain validation at each current iterate.

`NewtonStep` preserves exactly seven columns in order: `iteration`, `xi`, `fxi`, `dfxi`, `xi1`, `error`, `withinTolerance`. The derivative belongs to `xi`; `f(xi1)` stays internal. Rows are unrounded, zero based and count only completed finite updates. A failed candidate retains all completed rows and the last valid estimate/residual. Invalid initial inputs return `invalid_input` with absent estimate/residual; a failed initial evaluation also leaves them absent.

The shared guard checks exact evaluated zero, stagnation, strict absolute step tolerance, then cycles, in that order. An exact root can have a FALSE tolerance cell; stagnation can have a TRUE cell while remaining nonconverged. A step equal to tolerance is FALSE. Residual magnitude never decides convergence: the signed residual and `residual_quality` are reported separately, with an explanatory reason when a tolerance stop still has a large residual. Undefined, nondifferentiable or unsupported derivatives remain distinct from a zero slope; for example, `sqrt(x)-1` at zero returns `nondifferentiable` under the conservative phase 03 policy.

There is no absolute derivative cutoff, finite-difference fallback, damping or backtracking. Scaled equations such as `1e-20*(x^2-2)` follow the ordinary Newton recurrence. Nonfinite quotients, candidates or steps abort with `invalid_update`. Like Secant, Newton uses `CompiledFunction.evaluate_for_solver()` so detectable literal or arithmetic underflow cannot become an exact-root success. Ordinary expression evaluation and sampling keep their existing behavior; custom float-only callables must signal their own underflow.

The reference's `exact_root`, `tolerance_reached` and `safety_limit` outcomes use the shared codes `exact_zero`, `tolerance` and `safety_limit`. The internal emergency ceiling preserves the completed trace and never claims convergence. It does not impose a 50-update default: `x^2` from `x0=1` at tolerance `1e-20` takes exactly 67 binary halvings, with final estimate and step both `2^-67` and a nonzero residual `2^-134`.

`tests/test_newton.py` covers compile-once service integration, lazy differentiation, distinct derivative failures and the public parameter boundary. `tests/test_newton_solver.py` covers independent recurrence and residual oracles, the square-root reference steps, the four-update cubic example, scale invariance, exact binary halving, strict tolerance boundaries, cached evaluations, partial traces, invalid inputs, nonfinite arithmetic, underflow, residual diagnostics and injected safety aborts. Existing derivative and table-schema suites cover symbolic rules and column compatibility. The phase 06 calculation service and HTTP adapter expose these results to the workspace.

## Numerical reliability and abnormal termination

Phase 09 consolidates finite checks, numerical aborts, safety ceilings and actionable stop messages in `app/math_engine/numerical_guards.py`. The public solver parameters remain initial guesses and positive finite absolute step tolerance. Safety aborts now return `safety_limit`; clients using the previous `resource_exhaustion` value should update their handling.

Residual warnings use `|f(last)| / initial_function_scale < sqrt(machine epsilon)`, independently of step tolerance. The initial scale is `|f(x0)|` for Newton and the larger initial function magnitude for Secant. The API adds `reference_scale`, `relative_residual` and `satisfactory` to `residualQuality`; `residualWarning` and graph markers follow `satisfactory`. The legacy `below_tolerance` field remains a raw comparison. Newton on `x^2-2` from 1 with tolerance 1 converges by step after one update, with a residual warning; multiplying the equation by `1e-20` preserves that warning.

Checked derivative evaluation distinguishes underflow from a genuine zero slope, and Newton rejects underflowed nonzero quotients before adding a row. [Numerical reliability documentation](docs/numerical-reliability.md) describes the diagnostic policy, limits, module boundaries, floating-point limitations and acceptance coverage.

## Checks

Run the expression, derivative, Secant, Newton, foundation and exact table-schema regressions without a server:

```powershell
python -m unittest discover -s tests -p "test_*.py" -v
```

These check the reference expression examples, every supported function, Unicode/scientific notation, implicit multiplication, precedence, canonical rendering, malformed/unsafe syntax, original error offsets, domain holes, power/tan/overflow policies, compile-once reuse and workload limits. They also check public request allowlists (including legacy/hidden budgets), invalid numeric inputs, exact trace/table keys and labels, strict tolerance boundaries, residual diagnostics, exact zero, failed updates, stagnation, cycles, emergency exhaustion and bounded bookkeeping. No additional test dependency is needed.

Derivative checks cover every phase 03 reference case, all chain rules, polynomial values at zero, constant bases/exponents, general powers, conservative zero-argument policies, original domain holes, derivative overflow, branch restrictions and bounded expression growth. Central differences appear solely as an independent test oracle away from singularities. Newton integration checks one parse and one derivative compilation across multiple updates, derivative values at each iterate, exact-root short-circuiting and distinct failure stops.

With Flask running, install the requirements and run:

```powershell
python -m pip install -r requirements.txt
python tests/browser_smoke.py
python tests/appearance_browser.py
python tests/graph_browser.py
python tests/iteration_binding_browser.py
python tests/integration_browser.py
python tests/numerical_reliability_browser.py
```

The smoke suite uses an installed Chrome/Edge/Chromium through its debugging protocol. Set `BROWSER_BINARY` to the executable if auto-detection fails and `SECANTADIA_TEST_URL` for a different local server URL. In restricted test environments that cannot start Chromium's sandbox, `SECANTADIA_BROWSER_NO_SANDBOX=1` is an explicit test-only opt-in; the browser uses a temporary profile and loads the local app.

Checks cover tolerance-only fields/defaults, sample/reset state, rejected client workload settings before fetch, served assets/imports, real module startup, panel persistence, method switching, selected-text insertion with pointer clicks, caret/backspace, numeric and empty-expression validation, real backend results, reset, pan/zoom/reset, resizing, narrow layouts, standalone editor reparenting, discontinuity gaps, cleanup, stale response protection and browser errors. Desktop/mobile screenshots are saved under ignored `.artifacts/`. Test fixtures do not add a backend or alter production capabilities.

The iteration-binding suite checks both live API schemas against the exact labels and order, numeric tolerance headings, terminal-row/summary/marker agreement, equality yielding FALSE, zero-update roots, preserved partial failures, null summary values, signed residuals, diagnostic warnings, text safety and generic adapters. It verifies all 76 Secant and 67 Newton updates in long solves, tiny nonzero scientific steps, keyboard access to the final update, desktop table width, 390px/320px horizontal scrolling, sample provenance, method switching and reset.

The integration suite checks strict decimal/scientific numeric input, finite and nullable response shapes, method trace/summary agreement, structured HTTP error metadata, unavailable adapters, Calculate-only requests, expression/field errors, partial failures, equal-guess root shortcuts, preview isolation, reset/view retention and late-response/teardown guards.

The appearance suite checks all eight presets and all 32 preset/position/density combinations, state/selection/component preservation, canvas series/marker recoloring, absence of solver/sampling reruns, modal focus/Escape, actual cross-tab storage events, reloads, system defaults, corrupt/denied storage, reset isolation, and 390px/320px layouts. Semantic text/background pairs (including accents, statuses and button labels) meet 4.5:1, with a lowest measured ratio of approximately 5.26:1; control borders/focus indicators are checked at 3:1. Graph axes, default curves and every semantic marker role are also checked at 3:1 against the graph background. All five browser suites run in headless Chromium/Edge; screen-reader announcements and other browser engines have not been manually verified.
