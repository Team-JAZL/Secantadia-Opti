// Schedule graph sampling and keep curve and calculation marker lifetimes separate.
import { ApiRequestError, BackendUnavailableError } from "../../js/api.js";

// Sampling owns curve data; calculation markers have an independent lifetime.
export function createWorkspacePlot({ api, graph, editor }) {
  let request;
  let timer;
  let version = 0;
  let destroyed = false;
  let samplingMarkers = [];
  let calculationMarkers = [];

  // Render markers.
  function renderMarkers() { graph.setMarkers([...samplingMarkers, ...calculationMarkers]); }
  return {
    // Set calculation markers.
    setCalculationMarkers(markers) { calculationMarkers = markers; renderMarkers(); },
    // Schedule.
    schedule({ expression, expressionStatus, viewport }, { clear = false } = {}) {
      clearTimeout(timer);
      request?.abort();
      const currentVersion = ++version;
      if (clear || !expression) {
        graph.setSeries([]);
        samplingMarkers = [];
        renderMarkers();
      }
      if (!expression) { graph.setStatus(expressionStatus === "incomplete" ? "Complete the expression to plot" : expressionStatus === "unsupported" ? "Use supported notation to plot" : "Enter a function to plot"); return; }
      if (!api.capabilities.sampling) { graph.setStatus("Expression plotting is not connected yet"); return; }
      if (!viewport) return;
      graph.setStatus("Sampling function…");
      // Run the callback for this operation.
      timer = setTimeout(async () => {
        request = new AbortController();
        try {
          const span = viewport.xMax - viewport.xMin;
          const padded = { ...viewport, xMin: viewport.xMin - span / 2, xMax: viewport.xMax + span / 2 };
          const sampleViewport = Number.isFinite(padded.xMax - padded.xMin) ? padded : viewport;
          const data = await api.sample({ expression, viewport: sampleViewport }, { signal: request.signal });
          if (destroyed || currentVersion !== version) return;
          graph.setSeries(data.series);
          samplingMarkers = data.markers || [];
          renderMarkers();
          // Check entries against the required condition.
          const hasVisibleSamples = data.series.some(item => item.points.some(point => point && point.x >= viewport.xMin && point.x <= viewport.xMax));
          graph.setStatus(hasVisibleSamples ? "" : "No plottable samples in this view");
          editor.setError("", "sampling");
        } catch (error) {
          if (destroyed || currentVersion !== version || error.name === "AbortError") return;
          graph.setSeries([]);
          samplingMarkers = [];
          renderMarkers();
          graph.setStatus(error.message || "Function plotting failed", { retryable: error instanceof BackendUnavailableError });
          const expressionError = error instanceof ApiRequestError && (error.field === "expression" || error.code?.startsWith("expression_"));
          editor.setError(expressionError ? error.message : "", "sampling");
        }
      }, 250);
    },
    // Release the resources and state owned by this instance.
    destroy() { destroyed = true; version++; clearTimeout(timer); request?.abort(); },
  };
}
