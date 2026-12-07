# Secantadia

[CCS 239] Final Project. A GeoGebra-inspired root-finding workspace built with Flask, HTML/CSS and vanilla JavaScript ES modules. Secant is the default method; Newton–Raphson is the alternative.

## Install and run

Use Python 3.10 or newer. From `root-finding-tool`:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m flask --app app:create_app run --debug
```

Open <http://127.0.0.1:5000>. On macOS/Linux, activate with `source .venv/bin/activate`. Flask is the only runtime dependency. There is no Node dependency, bundler or frontend framework. Serve through Flask so the template's static URLs and ES modules resolve correctly.

## Workspace

The 66px header, 72px navigation rail, resizable 320px input panel, coordinate plane and 222px math keyboard follow the reference layout. Below 700px, the input panel stacks above the graph. The menu collapses/restores it; the header's keyboard button remains available when the keyboard is closed. The panel divider supports dragging and Left/Right/Home/End keys. The keyboard scrolls internally on narrow screens.

Function, Solver and Iterations panels retain their component instances and input values. Method switching preserves the hidden second Secant guess. Reset clears the expression, restores Secant and its default parameters, and clears results; it preserves navigation and graph view. Editing an expression or parameter clears previous results. Graph bounds are independent of initial guesses. Drag the graph to pan, scroll to zoom, or use its buttons. With the graph focused, arrow keys pan, `+`/`-` zoom and `0` resets the view.

The math keyboard always edits the function expression, including when opened from another panel. It restores the Function panel before inserting, replaces selected text, and preserves the caret. Its return key opens Solver; only Calculate runs the solver. Examples and physical typing use the same input event path. Nonempty expressions are never presented as mathematically validated.

## Responsibilities

| Module | Responsibility |
| --- | --- |
| `app/__init__.py` | Existing Flask factory and home route |
| `templates/index.html` | Metadata, Flask static URLs, application mount and module entry |
| `static/js/main.js` | Mount and page lifecycle cleanup |
| `static/js/api.js` | Optional solver/sampling HTTP adapters, response checks and explicit unavailable errors |
| `static/js/icons.js` | Shared static SVG icons, no remote icon dependency |
| `features/workspace/workspace.js` | Create shell regions, mount components and handle panel resizing |
| `features/workspace/workspace.css` | Workspace grid, sizing and responsive positioning |
| `features/workspace/workspace-controller.js` | Connect callbacks, validate calculation requests, render state, cancel requests and guard against stale responses |
| `features/workspace/workspace-state.js` | Instance-local state: active panel, input values, method, parameters, graph bounds, keyboard, calculation status/results |
| `features/calculator/method-config.js` | Method metadata, visible fields and defaults, reusing the prepared configuration file |
| `components/app-header/` | Branding and persistent panel/keyboard controls |
| `components/navigation-rail/` | Panel destinations and active state |
| `components/function-editor/` | Raw expression text, selection, insertion, examples and inline errors |
| `components/solver-controls/` | Method selection, numeric inputs, validation, Calculate and Reset callbacks |
| `components/function-graph/` | Canvas grid, ticks, equal axis scale, pan/zoom, resize observer, series and markers |
| `components/math-keyboard/` | Keyboard groups and emitted editing actions |
| `components/result-summary/` | Empty/error states and root, function value, convergence, count and stopping reason |
| `components/iteration-table/` | Method-independent column/row rendering and empty state |

Each component owns its CSS and instance-local DOM references. Components do not import siblings. Factories return an `element` and `destroy()`; the workspace's returned cleanup function releases listeners, observers, animation frames, timers and requests. The unused prepared scaffolding remains available for future backend/features work.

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

Load its stylesheet (or `css/main.css`) and the shared tokens/base styles. Its interface includes `getValue()`, `setValue(value)`, `insertText(text)`, `setError(message)`, `focus()`, `backspace()`, `moveCursor(direction)` and `destroy()`. `setValue` synchronizes state without emitting an event; insertion emits the normal input event. The raw expression is stored separately from labels and examples; no expression evaluation or formatted preview is performed.

## Add another panel

1. Create its component JS/CSS and import the CSS in `css/main.css`.
2. Add a destination to `PANEL_ITEMS` in the navigation component.
3. Add a `data-panel` section and a title in `workspace.js`, mount the component once, and include its cleanup.
4. Pass callbacks through the controller. Store shared data in `workspace-state.js`, subscribe/render through the controller, and continue using `activePanel` to hide/show panel sections. Keep region placement in `workspace.css`.

## Backend integration

**Connected:** Flask serves the page and all static assets.

**Pending:** Mathematical expression parsing/validation, function sampling, Secant and Newton–Raphson calculations. The prepared route, service and method files are empty; no solver or expression endpoint is registered. This change implements no numerical algorithms, no expression evaluator and no invented curves/results. Calculate validates required finite numeric fields, a positive tolerance and a positive integer iteration limit, then explicitly displays **Solver backend not connected**. The graph displays **Expression plotting is not connected yet**. Algorithm-specific and expression validation belong in the backend, using a restricted mathematical parser rather than `eval`.

Once actual routes exist, configure the adapter at the mount point in `static/js/main.js`:

```js
import { createApi } from "./api.js";
const unmount = mountWorkspace(document.querySelector("#app"), {
  api: createApi({ solverUrl: "/api/solve", samplingUrl: "/api/sample" }),
});
```

These URLs are examples, not existing routes. Configure either capability independently. The adapter POSTs JSON and accepts `{ "error": "message" }` on non-2xx responses. Its expected contracts are:

- Solver request: `{ expression, method: "secant" | "newton", parameters: { x0, x1?, tolerance, maxIterations } }`, with numeric parameter values. Response: `{ root, functionValue, iterations, converged, stoppingReason, columns: [{ key, label }], rows: [{ ...columnValues }] }`.
- Sampling request: `{ expression, viewport: { xMin, xMax, yMin, yMax } }`. Response: `{ series: [{ points: [{ x, y }, null, ...], color? }], markers?: [{ x, y, label?, color? }] }`. Insert `null` between continuous segments at discontinuities. Do not return points connected across an asymptote.

`graph.setSeries(series)` and `graph.setMarkers(markers)` accept the same arrays directly. `getViewport()`/`setViewport(bounds)` expose graph bounds, and `setStatus(message)` manages its connection/error message. Sampling is debounced after expression/view changes; solving happens only on Calculate. Both request paths abort superseded work and reject late responses. Connect and test the real parser/algorithms separately; the browser suite uses isolated fixtures only to test display and request lifecycle behavior.

## Checks

With Flask running, install optional test dependencies and run:

```powershell
python -m pip install -r requirements-dev.txt
python tests/browser_smoke.py
```

The smoke suite uses an installed Chrome/Edge/Chromium through its debugging protocol. Set `BROWSER_BINARY` to the executable if auto-detection fails and `SECANTADIA_TEST_URL` for a different local server URL. In restricted test environments that cannot start Chromium's sandbox, `SECANTADIA_BROWSER_NO_SANDBOX=1` is an explicit test-only opt-in; the browser uses a temporary profile and loads the local app.

Checks cover the served assets/imports, real module startup, panel persistence, method switching, selected-text insertion with pointer clicks, caret/backspace, numeric and empty-expression validation, explicit unavailable results, reset, pan/zoom/reset, resizing, narrow layouts, standalone editor reparenting, discontinuity gaps, cleanup, stale response protection and browser errors. Desktop/mobile screenshots are saved under ignored `.artifacts/`. Test fixtures do not add a backend or alter production capabilities.
