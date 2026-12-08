// Map a calculation snapshot to initial, root or last-estimate graph markers.
import { residualAssessment } from "../calculator/residual-diagnostics.js";

// Coordinates come only from the committed backend snapshot, never a JS evaluator.
export function createCalculationMarkers(calculation) {
  if (calculation.status !== "success" || calculation.source === "sample" || !calculation.result) return [];
  const { result } = calculation;
  // Format.
  const format = value => Number(value.toPrecision(7)).toString();
  // Map each input to its presentation value.
  const markers = (result.initialPoints || []).map(point => ({
    ...point,
    projectToAxis: true,
    shortLabel: point.role === "x1" ? "x₁" : "x₀",
    label: `${point.role === "x1" ? "x₁" : "x₀"} (${format(point.x)}, ${format(point.y)})`,
  }));
  if (!Number.isFinite(result.root)) return markers;
  const assessment = residualAssessment(result);
  const residualOK = assessment === true;
  const accepted = result.converged && residualOK;
  if (accepted) {
    markers.push({ x: result.root, y: 0, role: "approximate-root", shortLabel: "Approximate root", label: `Approximate root (${format(result.root)}, 0)`, description: result.stoppingReason });
  } else if (Number.isFinite(result.functionValue)) {
    markers.push({
      x: result.root, y: result.functionValue, role: "last-estimate", projectToAxis: true,
      shortLabel: "Last estimate",
      label: !result.converged ? "Last estimate (not converged)" : assessment === false
        ? "Last estimate (residual warning)" : "Last estimate (residual quality unavailable)",
      description: result.stoppingReason,
    });
  }
  return markers;
}
