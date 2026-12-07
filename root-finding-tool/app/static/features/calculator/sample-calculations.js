// Recorded display fixtures, not solvers. Table values are rounded for reading;
// loading a sample never evaluates an expression or invokes the solver API.
const SAMPLES = Object.freeze({
  secant: Object.freeze({
    root: 2.094551481542327,
    functionValue: 3.552714e-15,
    rows: Object.freeze([
      Object.freeze({ n: 1, estimate: "2.058824", value: "−0.3908", step: "0.9412" }),
      Object.freeze({ n: 2, estimate: "2.081264", value: "−0.1472", step: "0.02244" }),
      Object.freeze({ n: 3, estimate: "2.094824", value: "0.003044", step: "0.01356" }),
      Object.freeze({ n: 4, estimate: "2.094549", value: "−2.29e−5", step: "2.75e−4" }),
      Object.freeze({ n: 5, estimate: "2.094551", value: "−3.51e−9", step: "2.05e−6" }),
      Object.freeze({ n: 6, estimate: "2.094551", value: "3.55e−15", step: "3.15e−10" }),
    ]),
  }),
  newton: Object.freeze({
    root: 2.0945514815423265,
    functionValue: -8.881784e-16,
    rows: Object.freeze([
      Object.freeze({ n: 1, estimate: "2.100000", value: "0.061", step: "0.1" }),
      Object.freeze({ n: 2, estimate: "2.094568", value: "1.86e−4", step: "0.005432" }),
      Object.freeze({ n: 3, estimate: "2.094551", value: "1.74e−9", step: "1.66e−5" }),
      Object.freeze({ n: 4, estimate: "2.094551", value: "−8.88e−16", step: "1.56e−10" }),
    ]),
  }),
});

export function createSampleCalculation(method) {
  const sample = SAMPLES[method];
  if (!sample) throw new Error("No sample is available for this method.");
  return {
    expression: "x^3 - 2*x - 5",
    parameters: { x0: "2", ...(method === "secant" ? { x1: "3" } : {}), tolerance: "0.000001", maxIterations: "50" },
    result: {
      root: sample.root,
      functionValue: sample.functionValue,
      iterations: sample.rows.length,
      converged: true,
      stoppingReason: "Absolute change between consecutive estimates fell below 1e−6. Table values are rounded.",
      columns: [{ key: "n", label: "n" }, { key: "estimate", label: "xₙ" }, { key: "value", label: "f(xₙ)" }, { key: "step", label: "|Δx|" }],
      rows: sample.rows.map(row => ({ ...row })),
    },
  };
}
