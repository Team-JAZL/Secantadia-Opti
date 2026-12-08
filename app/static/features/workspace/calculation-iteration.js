// Build a single method construction from the committed, unrounded solver trace.
import { createCalculationMarkers } from "./calculation-markers.js";

// Format labels only; geometry always retains the original solver numbers.
const format = value => Number(value.toPrecision(10)).toString();
// Convert an actual trace index into the matching mathematical subscript.
const subscript = value => String(value).replace(/\d/g, digit => "₀₁₂₃₄₅₆₇₈₉"[digit]);

// Normalize differences without overflowing when finite endpoints have opposite signs.
function secantDirection(first, second) {
  let x = second.x - first.x, y = second.y - first.y;
  if (!Number.isFinite(x) || !Number.isFinite(y)) {
    x = second.x / 2 - first.x / 2;
    y = second.y / 2 - first.y / 2;
  }
  const scale = Math.max(Math.abs(x), Math.abs(y));
  return scale && Number.isFinite(scale) ? { x: x / scale, y: y / scale } : null;
}

// Exclude samples and incomplete or generic traces that cannot describe a method step.
export function calculationIterationRows(calculation) {
  const method = calculation.snapshot?.method;
  if (calculation.status !== "success" || calculation.source === "sample" || !["newton", "secant"].includes(method)) return [];
  const rows = calculation.result?.rows || [];
  const keys = method === "newton" ? ["xi", "fxi", "dfxi", "xi1"] : ["xi", "fxi", "xi1", "fxi1", "xi2"];
  return rows.every(row => Number.isSafeInteger(row.iteration) && keys.every(key => Number.isFinite(row[key]))) ? rows : [];
}

// Explain why the opt-in control has no live update to display.
function unavailableMessage(calculation) {
  if (calculation.source === "sample") return "Sample preview. Calculate to explore live iterations.";
  if (calculation.result?.stopCode === "exact_zero" && calculation.result.iterations === 0) return "An initial guess is already a root. No steps required.";
  if (calculation.status === "success") return "No completed method steps to display.";
  if (calculation.status === "loading") return "Calculating method steps…";
  return "Calculate to explore completed method steps.";
}

// Select only the current method points and the computed next x-axis intercept.
export function createCalculationIteration(calculation, { enabled = false, index = 0 } = {}) {
  const rows = calculationIterationRows(calculation);
  const selectedIndex = Math.max(0, Math.min(rows.length - 1, Number.isSafeInteger(index) ? index : 0));
  const controls = { enabled, index: selectedIndex, rows, method: calculation.snapshot?.method, message: rows.length ? "" : unavailableMessage(calculation) };
  if (!enabled || !rows.length) return { markers: createCalculationMarkers(calculation), construction: null, controls };
  const row = rows[selectedIndex];
  const secant = controls.method === "secant";
  const n = row.iteration;
  // Create one point on f(x), with an axis projection in the same semantic color.
  const point = (x, y, offset, role) => ({
    x, y, role, projectToAxis: true, shortLabel: `x${subscript(n + offset)}`,
    label: `x${subscript(n + offset)} (${format(x)}, ${format(y)})`,
    description: `Unrounded point: (${x}, ${y}). Dashed guide to (x${subscript(n + offset)}, 0).`,
  });
  const markers = [point(row.xi, row.fxi, 0, "x0")];
  if (secant) markers.push(point(row.xi1, row.fxi1, 1, "x1"));
  const nextX = secant ? row.xi2 : row.xi1;
  const terminal = selectedIndex === rows.length - 1;
  const finalMarker = terminal ? createCalculationMarkers(calculation).find(marker => marker.role === "approximate-root") : null;
  const nextName = `x${subscript(n + (secant ? 2 : 1))}`;
  markers.push({
    x: nextX, y: 0, role: finalMarker ? "approximate-root" : "next-estimate",
    shortLabel: finalMarker ? `Approximate root · ${nextName}` : `Next ${nextName}`,
    label: `${finalMarker ? "Approximate root" : "Next"} ${nextName} (${format(nextX)}, 0)`,
    description: `Unrounded x: ${nextX}. ${finalMarker?.description || "Computed next estimate at the method line's x-axis intercept; not yet an accepted root."}`,
  });
  const anchor = markers[secant ? 1 : 0];
  const slopeScale = secant ? 1 : Math.max(1, Math.abs(row.dfxi));
  const direction = secant ? secantDirection(markers[0], markers[1]) : { x: 1 / slopeScale, y: row.dfxi / slopeScale };
  const lineName = secant ? "Secant line" : "Tangent line";
  const outcome = terminal ? finalMarker ? "Converged step." : calculation.result.stoppingReason : "Next estimate.";
  controls.message = `${lineName} · ${outcome}`;
  return { markers, construction: direction ? { anchor: { x: anchor.x, y: anchor.y }, direction, label: lineName } : null, controls };
}
