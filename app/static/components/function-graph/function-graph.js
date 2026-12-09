// Render the Cartesian plane, sampled curves and interactive graph navigation.
import { icon } from "../../js/icons.js";
import { readGraphTheme } from "./graph-theme.js";
import { drawMarkers, renderMarkerLegend } from "./graph-markers.js";
import { drawConstruction } from "./graph-construction.js";
import { createGraphIterations } from "./graph-iterations.js";

const INITIAL_SCALE = 50;
const MIN_SCALE = 1e-6;
const MAX_SCALE = 800;

// Create function graph.
export function createFunctionGraph({ onViewportChange, onIterationToggle, onIterationSelect, onRetry } = {}) {
  const events = new AbortController();
  const element = document.createElement("section");
  element.className = "function-graph";
  element.setAttribute("aria-label", "Function graph");
  element.innerHTML = `
    <canvas class="function-graph__canvas" tabindex="0" role="img" aria-label="Coordinate plane. Drag to pan, scroll to zoom. With this plane focused, use arrow keys to pan, plus or minus to zoom, and zero to reset.">Interactive coordinate plane</canvas>
    <div class="function-graph__details">
      <div class="function-graph__label">Coordinate plane · f(x)</div>
      <div class="function-graph__settings" role="group" aria-label="Graph display settings">
        <label class="function-graph__values-toggle"><input type="checkbox" checked><span>Show x values</span></label>
        <div class="function-graph__iteration-slot"></div>
      </div>
      <details class="function-graph__annotations" open hidden>
        <summary>Points and guides</summary>
        <ul class="function-graph__legend" aria-label="Graph markers" hidden></ul>
        <p class="function-graph__construction-key" hidden><span aria-hidden="true"></span><span></span></p>
      </details>
    </div>
    <div class="function-graph__controls" role="group" aria-label="Graph view">
      <button type="button" data-action="reset" aria-label="Reset graph view" title="Reset view (0)">${icon("expand")}</button>
      <button type="button" data-action="fit" aria-label="Fit calculation markers" title="Fit calculation markers" hidden>Fit</button>
      <button type="button" data-action="in" aria-label="Zoom in" title="Zoom in (+)">${icon("plus")}</button>
      <button type="button" data-action="out" aria-label="Zoom out" title="Zoom out (−)">${icon("minus")}</button>
    </div>
    <div class="function-graph__message">
      <p class="function-graph__status" role="status">Expression plotting is not connected yet</p>
      <button class="function-graph__retry" type="button" hidden>Retry plot</button>
    </div>
    <span class="function-graph__hint" aria-hidden="true">Drag to pan · Scroll to zoom</span>`;
  const canvas = element.querySelector("canvas");
  const context = canvas.getContext("2d");
  const status = element.querySelector(".function-graph__status");
  const messageBox = status.parentElement;
  const retry = messageBox.querySelector(".function-graph__retry");
  retry.addEventListener("click", () => {
    canvas.focus({ preventScroll: true });
    onRetry?.();
  }, { signal: events.signal });
  const legend = element.querySelector(".function-graph__legend");
  const fitButton = element.querySelector("[data-action='fit']");
  const annotations = element.querySelector(".function-graph__annotations");
  const constructionKey = element.querySelector(".function-graph__construction-key");
  const pointValues = element.querySelector(".function-graph__values-toggle input");
  const iterations = createGraphIterations({ onToggle: onIterationToggle, onSelect: onIterationSelect });
  element.querySelector(".function-graph__iteration-slot").append(iterations.element);
  let width = 0;
  let height = 0;
  let pixelRatio = 1;
  let bounds = null;
  let series = [];
  let markers = [];
  let construction = null;
  let frame = 0;
  let drag = null;
  let destroyed = false;
  let theme = null;
  let compactDetails = null;

  // Derive equal-scale graph bounds from a center and pixel scale.
  function viewportAt(centerX, centerY, scale) {
    return { xMin: centerX - width / (2 * scale), xMax: centerX + width / (2 * scale), yMin: centerY - height / (2 * scale), yMax: centerY + height / (2 * scale) };
  }

  // Read the horizontal pixel scale or use the initial graph scale.
  const scaleOf = () => bounds && width ? width / (bounds.xMax - bounds.xMin) : INITIAL_SCALE;
  // Read the current graph center or the origin before initialization.
  const centerOf = () => bounds ? { x: (bounds.xMin + bounds.xMax) / 2, y: (bounds.yMin + bounds.yMax) / 2 } : { x: 0, y: 0 };

  // Coalesce graph redraws into one pending animation frame.
  function scheduleDraw() {
    // Run the callback for this operation.
    if (!frame && !destroyed) frame = requestAnimationFrame(() => { frame = 0; draw(); });
  }

  // Publish graph bounds and schedule their rendering.
  function commit(nextBounds, source = "interaction") {
    bounds = nextBounds;
    onViewportChange?.({ ...bounds }, { source });
    scheduleDraw();
  }

  // Resize the canvas while preserving graph center and axis scale.
  function resize(source = "resize") {
    const rect = element.getBoundingClientRect();
    if (!rect.width || !rect.height) return;
    const nextPixelRatio = Math.min(window.devicePixelRatio || 1, 3);
    if (width === rect.width && height === rect.height && pixelRatio === nextPixelRatio) return;
    const scale = scaleOf();
    const center = centerOf();
    width = rect.width;
    height = rect.height;
    const compact = width <= 540;
    if (compact !== compactDetails) { annotations.open = !compact; compactDetails = compact; }
    pixelRatio = nextPixelRatio;
    canvas.width = Math.round(width * pixelRatio);
    canvas.height = Math.round(height * pixelRatio);
    commit(viewportAt(center.x, center.y, scale), source);
  }

  // Change graph scale around the supplied screen anchor.
  function zoom(factor, anchorX = width / 2, anchorY = height / 2) {
    if (!bounds) return;
    const oldScale = scaleOf();
    const nextScale = Math.min(MAX_SCALE, Math.max(MIN_SCALE, oldScale * factor));
    const center = centerOf();
    const worldX = bounds.xMin + anchorX / oldScale;
    const worldY = bounds.yMax - anchorY / oldScale;
    const nextX = worldX - (anchorX - width / 2) / nextScale;
    const nextY = worldY + (anchorY - height / 2) / nextScale;
    if (Number.isFinite(center.x + center.y)) commit(viewportAt(nextX, nextY, nextScale));
  }

  // Restore the original graph center and pixel scale.
  function resetView() { if (width && height) commit(viewportAt(0, 0, INITIAL_SCALE)); }

  // Fit finite calculation markers into the visible graph bounds.
  function fitMarkers() {
    // Keep entries that satisfy the required condition.
    const points = markers.filter(point => Number.isFinite(point.x) && Number.isFinite(point.y));
    if (!points.length || width <= 80 || height <= 80) return;
    // Map each input to its presentation value.
    const xs = points.map(point => point.x), ys = points.flatMap(point => point.projectToAxis ? [point.y, 0] : [point.y]);
    const xMin = Math.min(...xs), xMax = Math.max(...xs), yMin = Math.min(...ys), yMax = Math.max(...ys);
    const scale = Math.max(MIN_SCALE, Math.min(INITIAL_SCALE, (width - 80) / Math.max(1, xMax - xMin), (height - 80) / Math.max(1, yMax - yMin)));
    const next = viewportAt(xMin / 2 + xMax / 2, yMin / 2 + yMax / 2, scale);
    if (Object.values(next).every(Number.isFinite) && next.xMin < next.xMax && next.yMin < next.yMax) commit(next);
  }

  // Choose readable grid spacing while tolerating inverse-zoom rounding.
  function majorStep(scale) {
    const target = 50 / scale;
    const power = 10 ** Math.floor(Math.log10(target));
    // Inverse zoom operations can leave scale a few ulps below a threshold.
    return [1, 2, 5, 10].map(value => value * power).find(value => value >= target * (1 - 1e-10));
  }
  
  // Paint the grid, axes, sampled curves and markers in graph coordinates.
  function draw() {
    if (!context || !bounds || !width || !height) return;
    theme ||= readGraphTheme(element);
    const ctx = context;
    ctx.setTransform(pixelRatio, 0, 0, pixelRatio, 0, 0);
    ctx.clearRect(0, 0, width, height);
    ctx.fillStyle = theme.background;
    ctx.fillRect(0, 0, width, height);
    const scale = scaleOf();
    // To x.
    const toX = x => (x - bounds.xMin) * scale;
    // To y.
    const toY = y => (bounds.yMax - y) * scale;
    const major = majorStep(scale);
    const minor = major / 5;

    // Draw one grid level with the supplied spacing and semantic color.
    function grid(step, color) {
      ctx.beginPath();
      ctx.strokeStyle = color;
      ctx.lineWidth = 1;
      for (let index = Math.ceil(bounds.xMin / step); index <= Math.floor(bounds.xMax / step); index++) {
        const x = Math.round(toX(index * step)) + .5;
        ctx.moveTo(x, 0); ctx.lineTo(x, height);
      }
      for (let index = Math.ceil(bounds.yMin / step); index <= Math.floor(bounds.yMax / step); index++) {
        const y = Math.round(toY(index * step)) + .5;
        ctx.moveTo(0, y); ctx.lineTo(width, y);
      }
      ctx.stroke();
    }
    grid(minor, theme.gridMinor);
    grid(major, theme.gridMajor);
    const axisX = toX(0);
    const axisY = toY(0);
    ctx.strokeStyle = theme.axis;
    ctx.lineWidth = 1;
    ctx.beginPath();
    if (axisY >= 0 && axisY <= height) {
      ctx.moveTo(0, Math.round(axisY) + .5); ctx.lineTo(width, Math.round(axisY) + .5);
      ctx.moveTo(width - 5, axisY - 4); ctx.lineTo(width - 1, axisY); ctx.lineTo(width - 5, axisY + 4);
    }
    if (axisX >= 0 && axisX <= width) {
      ctx.moveTo(Math.round(axisX) + .5, 0); ctx.lineTo(Math.round(axisX) + .5, height);
      ctx.moveTo(axisX - 4, 5); ctx.lineTo(axisX, 1); ctx.lineTo(axisX + 4, 5);
    }
    ctx.stroke();
    ctx.fillStyle = theme.tickLabel;
    ctx.font = '11px "Segoe UI", Arial, sans-serif';
    const tickY = Math.min(height - 10, Math.max(15, axisY + 16));
    const tickX = Math.min(width - 13, Math.max(28, axisX - 8));
    // Format.
    const format = value => {
      const number = Number(value.toPrecision(8));
      return String(number).replace("-", "−");
    };
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    for (let index = Math.ceil(bounds.xMin / major); index <= Math.floor(bounds.xMax / major); index++) {
      if (index !== 0 && toX(index * major) > 12 && toX(index * major) < width - 14) ctx.fillText(format(index * major), toX(index * major), tickY);
    }
    ctx.textAlign = "right";
    for (let index = Math.ceil(bounds.yMin / major); index <= Math.floor(bounds.yMax / major); index++) {
      if (index !== 0 && toY(index * major) > 13 && toY(index * major) < height - 13) ctx.fillText(format(index * major), tickX, toY(index * major));
    }
    if (axisX > 0 && axisX < width && axisY > 0 && axisY < height) ctx.fillText("0", axisX - 8, axisY + 16);
    ctx.font = "italic 13px Georgia, serif";
    if (axisY > 0 && axisY < height) ctx.fillText("x", width - 10, axisY - 13);
    if (axisX > 0 && axisX < width) ctx.fillText("y", axisX + 17, 15);

    ctx.save();
    ctx.beginPath(); ctx.rect(0, 0, width, height); ctx.clip();
    drawConstruction(ctx, markers, construction, { bounds, toX, toY }, theme);
    for (const item of series) {
      ctx.beginPath();
      ctx.strokeStyle = item.color || theme.functionCurve;
      ctx.lineWidth = 2;
      let previous = null;
      for (const point of item.points || []) {
        if (!point || !Number.isFinite(point.x) || !Number.isFinite(point.y)) { previous = null; continue; }
        const x = toX(point.x);
        const y = toY(point.y);
        if (!previous || Math.abs(y - previous.y) > height * 2) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
        previous = { x, y };
      }
      ctx.stroke();
    }
    drawMarkers(ctx, markers, { toX, toY, width, height, showValues: pointValues.checked }, theme);
    ctx.restore();
  }
  // Handle the click event and update local component state.
  element.querySelector("[data-action='in']").addEventListener("click", () => zoom(1.25), { signal: events.signal });
  // Handle the click event and update local component state.
  element.querySelector("[data-action='out']").addEventListener("click", () => zoom(.8), { signal: events.signal });
  element.querySelector("[data-action='reset']").addEventListener("click", resetView, { signal: events.signal });
  fitButton.addEventListener("click", fitMarkers, { signal: events.signal });
  pointValues.addEventListener("change", scheduleDraw, { signal: events.signal });
  // Handle the wheel event and update local component state.
  canvas.addEventListener("wheel", event => {
    event.preventDefault();
    const rect = canvas.getBoundingClientRect();
    zoom(Math.exp(-Math.max(-100, Math.min(100, event.deltaY)) * .003), event.clientX - rect.left, event.clientY - rect.top);
  }, { passive: false, signal: events.signal });
  // Handle the pointerdown event and update local component state.
  canvas.addEventListener("pointerdown", event => {
    if (event.button !== 0 || !bounds) return;
    canvas.focus({ preventScroll: true });
    drag = { id: event.pointerId, x: event.clientX, y: event.clientY, center: centerOf(), scale: scaleOf() };
    canvas.setPointerCapture(event.pointerId);
    canvas.classList.add("function-graph__canvas--dragging");
  }, { signal: events.signal });
  // Handle the pointermove event and update local component state.
  canvas.addEventListener("pointermove", event => {
    if (!drag || drag.id !== event.pointerId) return;
    commit(viewportAt(drag.center.x - (event.clientX - drag.x) / drag.scale, drag.center.y + (event.clientY - drag.y) / drag.scale, drag.scale));
  }, { signal: events.signal });
  // Stop drag.
  const stopDrag = () => { drag = null; canvas.classList.remove("function-graph__canvas--dragging"); };
  for (const event of ["pointerup", "pointercancel", "lostpointercapture"]) canvas.addEventListener(event, stopDrag, { signal: events.signal });
  // Handle the keydown event and update local component state.
  canvas.addEventListener("keydown", event => {
    if (!bounds) return;
    if (["+", "="].includes(event.key)) zoom(1.25);
    else if (event.key === "-") zoom(.8);
    else if (event.key === "0") resetView();
    else if (["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"].includes(event.key)) {
      const center = centerOf();
      const distance = 35 / scaleOf();
      commit(viewportAt(center.x + (event.key === "ArrowLeft" ? -distance : event.key === "ArrowRight" ? distance : 0), center.y + (event.key === "ArrowUp" ? distance : event.key === "ArrowDown" ? -distance : 0), scaleOf()));
    } else return;
    event.preventDefault();
  }, { signal: events.signal });
  // Run the callback for this operation.
  const observer = new ResizeObserver(() => resize());
  observer.observe(element);
  // Handle the resize event and update local component state.
  window.addEventListener("resize", () => resize("window-resize"), { signal: events.signal });
  return {
    element,
    // Reload canvas palette tokens and redraw cached curves and markers.
    refreshAppearance() { theme = readGraphTheme(element); renderMarkerLegend(legend, markers, theme); scheduleDraw(); },
    // Get viewport.
    getViewport: () => bounds ? { ...bounds } : null,
    // Accept finite ordered bounds while retaining equal axis scale.
    setViewport(nextBounds) {
      // Check entries against the required condition.
      if (!nextBounds || !["xMin", "xMax", "yMin", "yMax"].every(key => Number.isFinite(nextBounds[key])) || nextBounds.xMax <= nextBounds.xMin || nextBounds.yMax <= nextBounds.yMin) return;
      // Check entries against the required condition.
      if (bounds && Object.keys(nextBounds).every(key => nextBounds[key] === bounds[key])) return;
      const centerX = (nextBounds.xMin + nextBounds.xMax) / 2;
      const centerY = (nextBounds.yMin + nextBounds.yMax) / 2;
      const scale = Math.min(MAX_SCALE, Math.max(MIN_SCALE, width / (nextBounds.xMax - nextBounds.xMin)));
      bounds = viewportAt(centerX, centerY, scale);
      scheduleDraw();
    },
    // Replace sampled curve data and schedule a redraw.
    setSeries(nextSeries = []) { series = nextSeries; scheduleDraw(); },
    // Replace the selected tangent or secant independently of sampled function data.
    setConstruction(nextConstruction = null) {
      construction = nextConstruction;
      constructionKey.hidden = !construction;
      constructionKey.lastElementChild.textContent = construction ? `${construction.label} · dashed guides to y = 0` : "";
      scheduleDraw();
    },
    // Bind the iteration control without changing the graph viewport.
    setIterationState(next) { iterations.update(next); },
    // Replace semantic graph markers and refresh their legend.
    setMarkers(nextMarkers = []) {
      markers = nextMarkers;
      theme ||= readGraphTheme(element);
      renderMarkerLegend(legend, markers, theme);
      annotations.hidden = markers.length === 0;
      fitButton.hidden = markers.length === 0;
      scheduleDraw();
    },
    // Update the graph status message and its visibility.
    setStatus(message = "", { retryable = false } = {}) {
      status.textContent = message;
      status.hidden = !message;
      messageBox.hidden = !message;
      retry.hidden = !retryable || !onRetry;
    },
    resetView,
    fitMarkers,
    // Release the resources and state owned by this instance.
    destroy() { destroyed = true; events.abort(); observer.disconnect(); iterations.destroy(); cancelAnimationFrame(frame); element.remove(); },
  };
}
