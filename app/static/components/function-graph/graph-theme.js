// Read semantic CSS tokens for canvas drawing and marker presentation.
const THEME_TOKENS = Object.freeze({
  background: "--color-background", gridMajor: "--color-grid-major",
  gridMinor: "--color-grid-minor", axis: "--color-axis",
  tickLabel: "--color-text-muted", functionCurve: "--color-function-curve",
  rootMarker: "--color-root-marker",
  initialMarker: "--color-initial-marker", secondInitialMarker: "--color-second-initial-marker",
  approximateRootMarker: "--color-approximate-root-marker", lastEstimateMarker: "--color-last-estimate-marker",
  methodLine: "--color-method-line", nextEstimateMarker: "--color-next-estimate-marker",
});

// Canvas consumes the same resolved semantic tokens as DOM components. Reading and rendering remain local to the graph, with no preference-specific branches.
export function readGraphTheme(element) {
  const style = getComputedStyle(element);
  // Map each input to its presentation value.
  return Object.freeze(Object.fromEntries(Object.entries(THEME_TOKENS).map(([key, token]) => [key, style.getPropertyValue(token).trim()])));
}
