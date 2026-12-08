// Display only: raw solver values and tolerance decisions remain untouched.
const decimal = new Intl.NumberFormat("en", { useGrouping: false, maximumFractionDigits: 9 });
const scientific = new Intl.NumberFormat("en", { useGrouping: false, notation: "scientific", maximumFractionDigits: 6 });

// Format display values while retaining unrounded numerical state.
export function formatValue(value) {
  if (value == null) return "—";
  if (typeof value === "boolean") return value ? "TRUE" : "FALSE";
  if (typeof value === "number" && Number.isFinite(value)) {
    const magnitude = Math.abs(value);
    return (magnitude !== 0 && (magnitude < 1e-6 || magnitude >= 1e9) ? scientific : decimal).format(value);
  }
  return String(value);
}
