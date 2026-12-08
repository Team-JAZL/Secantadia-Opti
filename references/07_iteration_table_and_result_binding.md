# Phase 07 — Iteration table and result binding

## Implement
Use `app/static/features/calculator/method-config.js` as the presentation schema and `components/iteration-table/iteration-table.js` as the renderer. Keep existing labels, ordering, count, tooltips and dynamic tolerance header. No extra columns.

| Secant key (ordered) | Existing label |
|---|---|
| iteration | Iteration |
| xi | xᵢ |
| xi1 | xᵢ₊₁ |
| fxi | f(xᵢ) |
| fxi1 | f(xᵢ₊₁) |
| xi2 | xᵢ₊₂ |
| error | \|xᵢ₊₂ − xᵢ₊₁\| |
| withinTolerance | entered tolerance |

| Newton key (ordered) | Existing label |
|---|---|
| iteration | Iteration |
| xi | xᵢ |
| fxi | f(xᵢ) |
| dfxi | f′(xᵢ) |
| xi1 | xᵢ₊₁ |
| error | \|xᵢ₊₁ − xᵢ\| |
| withinTolerance | entered tolerance |

- Map raw solver records in `app/services/solver_service.py` to these keys; retain any internal fields outside the visible columns. Keep generic API `columns`/`rows` compatibility, with definitions matching `createIterationColumns(method,tolerance)`; backend or frontend adapter must not drift from the existing schema. Verify both schemas by automated cross-layer checks. Use actual numeric tolerance in dynamic header; boolean check is strict `error < tolerance` on raw values and is computed only by solver.
- One row per completed update, indices 0..n-1. Include terminal row; preserve partial rows on failure. Exact initial root has no computed rows, count 0 and a meaningful empty-table message. Do not insert dummy rows. Preserve all updates, including those beyond 50; use efficient rendering or accessible pagination if needed, not truncation. Display `TRUE`/`FALSE` and retain existing up-to-nine-decimal/scientific formatting and horizontal scroll behavior. Avoid rounding a nonzero tiny value to zero. Never inject expression text as HTML.
- Update `components/result-summary/result-summary.js` with actual approximation, signed f(root), completed iteration count, stop reason and residual warning where relevant. Keep count as output, not input. Handle null approximation/function value using an em dash, not zero. Distinguish success from nonconvergence; no root marker for failure. No new table columns for diagnostics. Table, summary and markers use the same result; no recomputation in the UI.
- Preserve `Sample data` provenance for recorded examples or explicitly replace them with live solves only if the behavior is clearly relabeled. Actual Calculate never consumes fixtures. Keep result source and state consistent.

## Tests
Assert exact labels/order/key count for both methods, dynamic tolerance header, strict equality FALSE, raw numeric recurrence, terminal row, exact initial root, partial failure and nullable summary fields. Verify >50 updates remain accessible, scientific notation for tiny nonzero steps, reset/method switch, table width/mobile scroll, and root/summary/last row agreement.
