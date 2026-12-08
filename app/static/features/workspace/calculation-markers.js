// Coordinates come only from the committed backend snapshot, never a JS evaluator.
export function createCalculationMarkers(calculation) {
  if (calculation.status !== "success" || calculation.source === "sample" || !calculation.result) return [];
  const { result, snapshot } = calculation;
  const format = value => Number(value.toPrecision(7)).toString();
  const markers = (result.initialPoints || []).map(point => ({
    ...point,
    label: `${point.role === "x1" ? "x₁" : "x₀"} (${format(point.x)}, ${format(point.y)})`,
  }));
  if (!Number.isFinite(result.root)) return markers;
  const residualOK = result.residualQuality?.below_tolerance ??
    (Number.isFinite(result.functionValue) && Math.abs(result.functionValue) < Number(snapshot?.parameters.tolerance));
  const accepted = result.converged && residualOK;
  if (accepted) {
    markers.push({ x: result.root, y: 0, role: "approximate-root", label: `Approximate root (${format(result.root)}, 0)`, description: result.stoppingReason });
  } else if (Number.isFinite(result.functionValue)) {
    markers.push({
      x: result.root, y: result.functionValue, role: "last-estimate",
      label: result.converged ? "Last estimate (residual ≥ tolerance)" : "Last estimate (not converged)",
      description: result.stoppingReason,
    });
  }
  return markers;
}
