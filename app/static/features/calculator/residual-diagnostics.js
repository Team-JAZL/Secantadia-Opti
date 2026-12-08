// Bind the server's assessment; presentation never computes a residual policy.
// Legacy injected adapters may still provide only below_tolerance.
export function residualAssessment(result) {
  const quality = result.residualQuality;
  if (quality?.satisfactory !== undefined) return quality.satisfactory;
  return quality?.below_tolerance ?? null;
}

// Residual warning message.
export function residualWarningMessage(result) {
  const message = result.residualQuality?.satisfactory !== undefined
    ? "Residual warning: |f(root)| remains large compared with the initial function values."
    : "Residual warning: |f(root)| is at or above tolerance.";
  return message + (result.converged ? " A small step does not establish a mathematical root." : "");
}
