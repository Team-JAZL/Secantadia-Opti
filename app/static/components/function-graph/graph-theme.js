const THEME_TOKENS = Object.freeze({
  background: "--color-background", gridMajor: "--color-grid-major",
  gridMinor: "--color-grid-minor", axis: "--color-axis",
  tickLabel: "--color-text-muted", functionCurve: "--color-function-curve",
  rootMarker: "--color-root-marker",
});

// Canvas consumes the same resolved semantic tokens as DOM components. Reading
// and rendering remain local to the graph, with no preference-specific branches.
export function readGraphTheme(element) {
  const style = getComputedStyle(element);
  return Object.freeze(Object.fromEntries(Object.entries(THEME_TOKENS).map(([key, token]) => [key, style.getPropertyValue(token).trim()])));
}
