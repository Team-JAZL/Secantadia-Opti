// Clip method lines to the viewport and draw themed dashed axis projections.
import { markerAppearance } from "./graph-markers.js";

// Clip an infinite parametric line before converting its endpoints to canvas pixels.
export function clipConstructionLine({ anchor, direction }, bounds) {
  let start = -Infinity, end = Infinity;
  for (const [axis, lower, upper] of [["x", bounds.xMin, bounds.xMax], ["y", bounds.yMin, bounds.yMax]]) {
    const origin = anchor[axis], delta = direction[axis];
    if (!Number.isFinite(origin) || !Number.isFinite(delta)) return null;
    if (delta === 0) {
      if (origin < lower || origin > upper) return null;
      continue;
    }
    const first = (lower - origin) / delta, last = (upper - origin) / delta;
    start = Math.max(start, Math.min(first, last));
    end = Math.min(end, Math.max(first, last));
  }
  if (!Number.isFinite(start) || !Number.isFinite(end) || start > end) return null;
  // Map clipped parameters back to finite world coordinates.
  const points = [start, end].map(t => ({ x: anchor.x + t * direction.x, y: anchor.y + t * direction.y }));
  return points.every(point => Number.isFinite(point.x) && Number.isFinite(point.y)) ? points : null;
}

// Draw guides before the curve and markers so the actual function remains prominent.
export function drawConstruction(ctx, markers, construction, { bounds, toX, toY }, theme) {
  ctx.save();
  ctx.lineWidth = 1.5;
  ctx.setLineDash([4, 5]);
  for (const marker of markers) {
    if (!marker.projectToAxis || !Number.isFinite(marker.x) || !Number.isFinite(marker.y) || marker.x < bounds.xMin || marker.x > bounds.xMax) continue;
    const top = Math.min(bounds.yMax, Math.max(0, marker.y));
    const bottom = Math.max(bounds.yMin, Math.min(0, marker.y));
    if (top < bottom) continue;
    const x = toX(marker.x);
    ctx.strokeStyle = markerAppearance(marker, theme).color;
    ctx.beginPath(); ctx.moveTo(x, toY(top)); ctx.lineTo(x, toY(bottom)); ctx.stroke();
    if (bounds.yMin <= 0 && bounds.yMax >= 0) {
      ctx.setLineDash([]);
      ctx.beginPath(); ctx.moveTo(x - 3, toY(0)); ctx.lineTo(x + 3, toY(0)); ctx.stroke();
      ctx.setLineDash([4, 5]);
    }
  }
  const points = construction && clipConstructionLine(construction, bounds);
  if (points) {
    ctx.strokeStyle = theme.methodLine;
    ctx.lineWidth = 2;
    ctx.setLineDash([8, 5]);
    ctx.beginPath();
    ctx.moveTo(toX(points[0].x), toY(points[0].y));
    ctx.lineTo(toX(points[1].x), toY(points[1].y));
    ctx.stroke();
  }
  ctx.restore();
}
