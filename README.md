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
├── methods/          # Pure numerical recurrence interfaces (implementation pending)
├── tests/            # Foundation/schema regression, browser and appearance checks
├── README.md
└── requirements.txt
```

## Workspace

The 66px header, 72px navigation rail, resizable 320px input panel, coordinate plane and 222px math keyboard follow the reference layout. Below 700px, the input panel stacks above the graph. The menu collapses/restores it; the header's keyboard button remains available when the keyboard is closed. The panel divider supports dragging and Left/Right/Home/End keys. The keyboard scrolls internally on narrow screens. On desktop, Iterations expands to fit the full table, while Function and Solver retain their own panel width.

Function, Solver and Iterations panels retain their component instances and input values. Method switching preserves the hidden second Secant guess. Reset clears the expression, restores Secant and its default parameters, and clears results; it preserves navigation and graph view. Editing an expression or parameter clears previous results. Graph bounds are independent of initial guesses. Drag the graph to pan, scroll to zoom, or use its buttons. With the graph focused, arrow keys pan, `+`/`-` zoom and `0` resets the view.

The math keyboard always edits the function expression, including when opened from another panel. It restores the Function panel before inserting, replaces selected text, and preserves the caret. Its return key opens Solver; only Calculate runs the solver. Examples and physical typing use the same input event path. Nonempty expressions are never presented as mathematically validated.

## Responsibilities

| Module | Responsibility |
| --- | --- |
| `app/__init__.py` | Existing Flask factory and home route |
| `app/math_engine/expressions.py` | Shared parser, compiled expression and real-function protocols |
| `app/math_engine/differentiation.py` | Derivative preparation protocol |
| `app/math_engine/contracts.py` | Pure solver interfaces, typed unrounded traces, results and stop codes |
| `app/math_engine/errors.py` | Structured expression, syntax, domain and workload errors |
| `app/math_engine/numerical_guards.py` | Internal workload policy, strict step checks and residual diagnostics |
| `app/services/solver_service.py` | Method-specific request allowlist and structured validation errors |
| `app/services/expression_service.py` | Reserved for parsing, differentiation and sampling orchestration |
| `app/routes/` | Reserved for HTTP translation and error responses |
| `methods/secant.py`, `methods/newton_raphson.py` | Reserved for pure numerical recurrences |
| `templates/index.html` | Metadata, Flask static URLs, application mount and module entry |
| `static/js/main.js` | Mount and page lifecycle cleanup |
| `static/js/api.js` | Optional solver/sampling HTTP adapters, response checks and explicit unavailable errors |
| `static/js/icons.js` | Shared static SVG icons, no remote icon dependency |
| `static/appearance/appearance-config.js` | Supported values, labels, versioned schema, defaults and shared validation |
| `static/appearance/appearance-service.js` | Immutable preferences, root theme attributes, persistence and storage events |
| `static/appearance/appearance.css` | All eight palettes and semantic color/shadow tokens |
| `features/workspace/workspace.js` | Create shell regions, mount components and handle panel resizing |
| `features/workspace/workspace.css` | Workspace grid, sizing and responsive positioning |
| `features/workspace/workspace-controller.js` | Connect callbacks, validate calculation requests, render state, cancel requests and guard against stale responses |
| `features/workspace/workspace-state.js` | Instance-local state: active panel, input values, method, parameters, graph bounds, keyboard, calculation status/results |
| `features/calculator/method-config.js` | Method metadata, visible fields and defaults, reusing the prepared configuration file |
| `features/calculator/solve-request.js` | Validate and copy only supported public solver parameters before HTTP requests |
| `components/app-header/` | Branding and persistent panel/keyboard controls |
| `components/navigation-rail/` | Panel destinations and active state |
| `components/function-editor/` | Raw expression text, selection, insertion, examples and inline errors |
| `components/solver-controls/` | Method selection, numeric inputs, validation, Calculate and Reset callbacks |
| `components/function-graph/` | Canvas grid, ticks, equal axis scale, pan/zoom, resize observer, series and markers |
| `components/math-keyboard/` | Keyboard groups and emitted editing actions |
| `components/result-summary/` | Empty/error states and root, function value, convergence, count and stopping reason |
| `components/iteration-table/` | Method-independent column/row rendering and empty state |
| `components/appearance-settings/` | Reusable native modal for presets, panel position, density and appearance reset |

Each component owns its CSS and instance-local DOM references. Components do not import siblings. Factories return an `element` and `destroy()`; the workspace's returned cleanup function releases listeners, observers, animation frames, timers and requests.

## Sample calculation preview

In **Solver**, choose Secant or Newton–Raphson and click **Load sample calculation**. This replaces the expression and relevant parameters with a recorded example for `x^3 - 2*x - 5`, using `x0 = 2`, `x1 = 3` for Secant and tolerance `0.000001`. The result summary is brought into view; select **Iterations** in the navigation rail to inspect its table.

Both displays label the output **Sample data**. The Secant example has six iterations and Newton–Raphson has four, approaching `2.094551481542327`. Fixtures live in `app/static/features/calculator/sample-calculations.js`; table values are rounded for readability. Loading them performs no expression evaluation or solver request. Calculate continues to use the real API adapter and reports the disconnected backend. Editing inputs invalidates the preview; Reset clears it. Samples are optional and are not saved between reloads.

The iteration table follows the spreadsheet column order, with method-specific column definitions in `features/calculator/method-config.js`:

| Method | Columns in order |
| --- | --- |
| Secant | Iteration, xᵢ, xᵢ₊₁, f(xᵢ), f(xᵢ₊₁), xᵢ₊₂, absolute step, tolerance check |
| Newton–Raphson | Iteration, xᵢ, f(xᵢ), f′(xᵢ), xᵢ₊₁, absolute step, tolerance check |

Sample row indices begin at 0; the result summary still reports the number of completed iterations. The final header shows the calculation's tolerance (the sample uses `0.000001`), and the cells show **TRUE** when the supplied step is below that tolerance, otherwise **FALSE**. These boolean values are recorded in the sample or supplied by the backend. The table does not calculate convergence. Secant's absolute step heading is `|xᵢ₊₂ − xᵢ₊₁|`, matching the new-versus-previous estimate difference used by the reference sheet's error values; Newton uses `|xᵢ₊₁ − xᵢ|`.

Numbers display up to nine decimal places, with scientific notation for very small or large nonzero values. Stored fixture values retain their precision. On desktop, the Iterations panel uses a content-sized Grid track so both method tables fit without horizontal scrolling when the viewport has sufficient room. Its width is independent of Function/Solver, and its divider can widen it further while respecting the table's minimum width. Left/right placement and both densities are supported. On narrow screens, the panel keeps the stacked layout, and tables scroll internally with the iteration column pinned rather than shrinking the numbers. `createIterationColumns(method, tolerance)` returns independent column definitions with the tolerance header and descriptive tooltips. For the spreadsheet format, Secant rows use `iteration`, `xi`, `xi1`, `fxi`, `fxi1`, `xi2`, `error`, `withinTolerance`; Newton rows use `iteration`, `xi`, `fxi`, `dfxi`, `xi1`, `error`, `withinTolerance`. A future backend should supply these values, including the derivative and tolerance boolean. The generic `columns`/`rows` response format remains unchanged.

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

Load its stylesheet (or `css/main.css`) and the shared tokens/appearance/base styles. Its interface includes `getValue()`, `setValue(value)`, `insertText(text)`, `setError(message)`, `focus()`, `backspace()`, `moveCursor(direction)` and `destroy()`. `setValue` synchronizes state without emitting an event; insertion emits the normal input event. The raw expression is stored separately from labels and examples; no expression evaluation or formatted preview is performed.

## Add another panel

1. Create its component JS/CSS and import the CSS in `css/main.css`.
2. Add a destination to `PANEL_ITEMS` in the navigation component.
3. Add a `data-panel` section and a title in `workspace.js`, mount the component once, and include its cleanup.
4. Pass callbacks through the controller. Store shared data in `workspace-state.js`, subscribe/render through the controller, and continue using `activePanel` to hide/show panel sections. Keep region placement in `workspace.css`.

## Backend integration

**Connected:** Flask serves the page and all static assets.

**Prepared:** The `app/math_engine/` package defines Flask-independent parser/evaluator, differentiation and solver protocols, structured expression/domain errors, typed unrounded method traces, a shared result contract and bounded safeguards. The result holds the last finite approximation and signed function value (both nullable), completed update count, convergence flag, machine-readable stop code, reason, trace, nullable terminal absolute step and a residual-quality diagnostic. Trace keys match the existing method tables exactly.

Tolerance is the only user-configurable stopping criterion. Secant shows `x0`, `x1` and tolerance; Newton shows `x0` and tolerance. Defaults remain Secant, `x0 = 2`, `x1 = 3`, tolerance `0.000001`. Hidden `x1` survives method changes and Newton sample loading. Both client request validation and `parse_solve_request()` accept only the method's guesses and a positive finite tolerance, alongside expression/method metadata. Unknown or legacy workload fields are rejected, including fields supplied outside `parameters`. Future routes must translate `SolverRequestError` into a JSON HTTP 400; no solver route is registered in this phase.

`numerical_guards.py` centralizes the internal emergency ceiling of 10,000 completed updates, the function-evaluation budget, bounded cycle history and expression/sampling size caps. These are protective aborts, never user settings or normal convergence criteria. `SolveGuard` supports a smaller private ceiling for isolated tests only; request validation cannot inject it. Future parsers/differentiators/samplers must enforce the declared size caps, and method loops must charge work before updates/evaluations. Strict absolute step `error < tolerance` and exact evaluated zero are the only successful stop codes; stagnation, cycles, domain failures, invalid updates and resource exhaustion cannot claim convergence. A small residual is diagnostic only.

**Pending:** Restricted mathematical parser/evaluator, differentiation implementation, function sampling, and numerical recurrences in `methods/secant.py` and `methods/newton_raphson.py`. Services will orchestrate these pure modules; routes will translate HTTP requests and results. No solver or expression endpoint is registered, and this foundation does not calculate expressions or roots. Normal Calculate validates required finite guesses and positive tolerance, then explicitly displays **Solver backend not connected**. The graph displays **Expression plotting is not connected yet**. The optional sample preview continues to use labeled recorded fixtures.

Once actual routes exist, configure the adapter at the mount point in `static/js/main.js`:

```js
import { createApi } from "./api.js";
const unmount = mountWorkspace(document.querySelector("#app"), {
  api: createApi({ solverUrl: "/api/solve", samplingUrl: "/api/sample" }),
});
```

These URLs are examples, not existing routes. Configure either capability independently. The adapter POSTs JSON and accepts `{ "error": "message" }` on non-2xx responses. Its expected contracts are:

- Solver request: `{ expression, method: "secant" | "newton", parameters: { x0, x1?, tolerance } }`, with numeric parameter values; `x1` is required for Secant and excluded for Newton. Response: `{ root, functionValue, iterations, converged, stoppingReason, columns: [{ key, label }], rows: [{ ...columnValues }] }`. A future response translator must map the richer internal result and handle nullable failure values before enabling the adapter; the existing adapter currently expects finite result values.
- Sampling request: `{ expression, viewport: { xMin, xMax, yMin, yMax } }`. Response: `{ series: [{ points: [{ x, y }, null, ...], color? }], markers?: [{ x, y, label?, color? }] }`. Insert `null` between continuous segments at discontinuities. Do not return points connected across an asymptote.

`graph.setSeries(series)` and `graph.setMarkers(markers)` accept the same arrays directly. `getViewport()`/`setViewport(bounds)` expose graph bounds, and `setStatus(message)` manages its connection/error message. Sampling is debounced after expression/view changes; solving happens only on Calculate. Both request paths abort superseded work and reject late responses. Connect and test the real parser/algorithms separately; the browser suite uses isolated fixtures only to test display and request lifecycle behavior.

## Checks

Run the foundation and exact table-schema regressions without a server:

```powershell
python -m unittest discover -s tests -p "test_*.py" -v
```

These check public request allowlists (including legacy/hidden budgets), invalid numeric inputs, exact trace/table keys and labels, strict tolerance boundaries, residual diagnostics, exact zero, failed updates, stagnation, cycles, emergency exhaustion and bounded bookkeeping. No additional test dependency is needed.

With Flask running, install the requirements and run:

```powershell
python -m pip install -r requirements.txt
python tests/browser_smoke.py
python tests/appearance_browser.py
```

The smoke suite uses an installed Chrome/Edge/Chromium through its debugging protocol. Set `BROWSER_BINARY` to the executable if auto-detection fails and `SECANTADIA_TEST_URL` for a different local server URL. In restricted test environments that cannot start Chromium's sandbox, `SECANTADIA_BROWSER_NO_SANDBOX=1` is an explicit test-only opt-in; the browser uses a temporary profile and loads the local app.

Checks cover tolerance-only fields/defaults, sample/reset state, rejected client workload settings before fetch, served assets/imports, real module startup, panel persistence, method switching, selected-text insertion with pointer clicks, caret/backspace, numeric and empty-expression validation, explicit unavailable results, reset, pan/zoom/reset, resizing, narrow layouts, standalone editor reparenting, discontinuity gaps, cleanup, stale response protection and browser errors. Desktop/mobile screenshots are saved under ignored `.artifacts/`. Test fixtures do not add a backend or alter production capabilities.

The appearance suite checks all eight presets and all 32 preset/position/density combinations, state/selection/component preservation, canvas series/marker recoloring, absence of solver/sampling reruns, modal focus/Escape, actual cross-tab storage events, reloads, system defaults, corrupt/denied storage, reset isolation, and 390px/320px layouts. Semantic text/background pairs (including accents, statuses and button labels) meet 4.5:1, with a lowest measured ratio of approximately 5.26:1; control borders/focus indicators are checked at 3:1. Graph axes, default curves and root markers are also checked at 3:1 against the graph background. Both suites run in headless Chromium/Edge; screen-reader announcements and other browser engines have not been manually verified.
