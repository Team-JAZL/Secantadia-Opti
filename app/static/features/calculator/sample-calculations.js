// Recorded display fixtures, not solvers. Table values are rounded for reading;
// loading a sample never evaluates an expression or invokes the solver API.
import { createIterationColumns } from "./method-config.js";

const SAMPLES = Object.freeze({
  secant: Object.freeze({
    root: 2.094551481542327,
    functionValue: 3.552714e-15,
    rows: Object.freeze([
      Object.freeze({ iteration: 0, xi: 2, xi1: 3, fxi: -1, fxi1: 16, xi2: 2.0588235294117645, error: 0.9411764705882355, withinTolerance: false }),
      Object.freeze({ iteration: 1, xi: 3, xi1: 2.0588235294117645, fxi: 16, fxi1: -0.39079991858335283, xi2: 2.081263659845023, error: 0.02244013043325843, withinTolerance: false }),
      Object.freeze({ iteration: 2, xi: 2.0588235294117645, xi1: 2.081263659845023, fxi: -0.39079991858335283, fxi1: -0.14720405955375426, xi2: 2.0948241460940524, error: 0.013560486249029502, withinTolerance: false }),
      Object.freeze({ iteration: 3, xi: 2.081263659845023, xi1: 2.0948241460940524, fxi: -0.14720405955375426, fxi1: 0.003043795598889787, xi2: 2.0945494310352473, error: 0.0002747150588051639, withinTolerance: false }),
      Object.freeze({ iteration: 4, xi: 2.0948241460940524, xi1: 2.0945494310352473, fxi: 0.003043795598889787, fxi1: -2.2886580653747046e-5, xi2: 2.094551481227599, error: 2.0501923518878584e-6, withinTolerance: false }),
      Object.freeze({ iteration: 5, xi: 2.0945494310352473, xi1: 2.094551481227599, fxi: -2.2886580653747046e-5, fxi1: -3.512811375117053e-9, xi2: 2.094551481542327, error: 3.147277993775788e-10, withinTolerance: true }),
    ]),
  }),
  newton: Object.freeze({
    root: 2.0945514815423265,
    functionValue: -8.881784e-16,
    rows: Object.freeze([
      Object.freeze({ iteration: 0, xi: 2, fxi: -1, dfxi: 10, xi1: 2.1, error: 0.10000000000000009, withinTolerance: false }),
      Object.freeze({ iteration: 1, xi: 2.1, fxi: 0.06100000000000083, dfxi: 11.230000000000002, xi1: 2.094568121104185, error: 0.005431878895814979, withinTolerance: false }),
      Object.freeze({ iteration: 2, xi: 2.094568121104185, fxi: 0.00018572317327247845, dfxi: 11.161646841837749, xi1: 2.094551481698199, error: 1.6639405985952038e-5, withinTolerance: false }),
      Object.freeze({ iteration: 3, xi: 2.094551481698199, fxi: 1.7397612239733462e-9, dfxi: 11.161437728452366, xi1: 2.0945514815423265, error: 1.5587264812211288e-10, withinTolerance: true }),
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
      columns: createIterationColumns(method, "0.000001"),
      rows: sample.rows.map(row => ({ ...row })),
    },
  };
}
