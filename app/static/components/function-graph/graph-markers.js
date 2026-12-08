// Draw semantic calculation markers and their accessible legend.
import { formatValue } from "../../js/format-value.js";

const ROLES = Object.freeze({
  x0: { token: "initialMarker", shape: "circle" },
  x1: { token: "secondInitialMarker", shape: "square" },
  "approximate-root": { token: "approximateRootMarker", shape: "diamond" },
  "last-estimate": { token: "lastEstimateMarker", shape: "cross" },
  "next-estimate": { token: "nextEstimateMarker", shape: "diamond" },
});

// Marker appearance.
export function markerAppearance(marker, theme) {
  const role = ROLES[marker.role] || { token: "rootMarker", shape: "circle" };
  return { color: marker.color || theme[role.token], shape: role.shape };
}

// Draw markers.
export function drawMarkers(ctx, markers, { toX, toY, width, height, showValues = true }, theme) {
  const labels = [];
  ctx.textBaseline = "alphabetic";
  for (const marker of markers) {
    if (!Number.isFinite(marker.x) || !Number.isFinite(marker.y)) continue;
    const x = toX(marker.x), y = toY(marker.y);
    if (x < -6 || x > width + 6 || y < -6 || y > height + 6) continue;
    const { color, shape } = markerAppearance(marker, theme);
    ctx.fillStyle = color;
    ctx.strokeStyle = theme.background;
    ctx.lineWidth = 1.5;
    ctx.beginPath();
    if (shape === "square") ctx.rect(x - 4.5, y - 4.5, 9, 9);
    else if (shape === "diamond") {
      ctx.moveTo(x, y - 6); ctx.lineTo(x + 6, y); ctx.lineTo(x, y + 6); ctx.lineTo(x - 6, y); ctx.closePath();
    } else if (shape === "cross") {
      ctx.strokeStyle = color;
      ctx.lineWidth = 3;
      ctx.moveTo(x - 5, y - 5); ctx.lineTo(x + 5, y + 5);
      ctx.moveTo(x + 5, y - 5); ctx.lineTo(x - 5, y + 5);
    } else ctx.arc(x, y, 4.5, 0, Math.PI * 2);
    if (shape !== "cross") ctx.fill();
    ctx.stroke();
    if (marker.label || marker.shortLabel || showValues) {
      ctx.font = '12px "Segoe UI", sans-serif';
      ctx.textAlign = "left";
      const name = String(marker.shortLabel || marker.label || "Point");
      const label = showValues ? `${name} = ${formatValue(marker.x)}` : name;
      const labelWidth = ctx.measureText(label).width;
      const labelX = Math.max(6, Math.min(x + 9, width - labelWidth - 6));
      let labelY = Math.max(16, Math.min(y - 12, height - 6));
      for (let attempt = 0; attempt <= labels.length; attempt++) {
        const overlap = labels.find(box => labelX < box.right && labelX + labelWidth > box.left && labelY - 13 < box.bottom && labelY > box.top);
        if (!overlap) break;
        labelY = overlap.bottom + 16;
      }
      if (labelY < height - 5) {
        ctx.fillStyle = theme.background;
        ctx.fillRect(labelX - 3, labelY - 13, labelWidth + 6, 17);
        ctx.fillStyle = color;
        ctx.fillText(label, labelX, labelY);
        labels.push({ left: labelX - 3, right: labelX + labelWidth + 3, top: labelY - 13, bottom: labelY + 4 });
      }
    }
  }
}

// Render marker legend.
export function renderMarkerLegend(legend, markers, theme) {
  legend.replaceChildren();
  legend.hidden = markers.length === 0;
  for (const marker of markers) {
    const item = document.createElement("li");
    const key = document.createElement("span");
    const { color, shape } = markerAppearance(marker, theme);
    key.className = `function-graph__marker-key function-graph__marker-key--${shape}`;
    key.style.setProperty("--marker-color", color);
    key.setAttribute("aria-hidden", "true");
    const label = marker.label || `Point (${marker.x}, ${marker.y})`;
    item.append(key, document.createTextNode(label));
    if (marker.description) {
      item.title = marker.description;
      item.setAttribute("aria-label", `${label}. ${marker.description}`);
    }
    legend.append(item);
  }
}
