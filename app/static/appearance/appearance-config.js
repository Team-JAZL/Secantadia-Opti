// Define supported appearance values, defaults and preference validation.
export const APPEARANCE_VERSION = 1;
export const APPEARANCE_STORAGE_KEY = "secantadia.appearance.v1";
export const ELEMENTS = Object.freeze([
  Object.freeze({ value: "fire", label: "Fire" }),
  Object.freeze({ value: "water", label: "Water" }),
  Object.freeze({ value: "air", label: "Air" }),
  Object.freeze({ value: "earth", label: "Earth" }),
]);
export const MODES = Object.freeze([
  Object.freeze({ value: "light", label: "Light" }),
  Object.freeze({ value: "dark", label: "Dark" }),
]);
export const PANEL_POSITIONS = Object.freeze([
  Object.freeze({ value: "left", label: "Left" }),
  Object.freeze({ value: "right", label: "Right" }),
]);
export const DENSITIES = Object.freeze([
  Object.freeze({ value: "comfortable", label: "Comfortable" }),
  Object.freeze({ value: "compact", label: "Compact" }),
]);
export const PREFERENCE_SCHEMA = Object.freeze({
  // Map each input to its presentation value.
  element: Object.freeze(ELEMENTS.map(option => option.value)),
  // Map each input to its presentation value.
  mode: Object.freeze(MODES.map(option => option.value)),
  // Map each input to its presentation value.
  panelPosition: Object.freeze(PANEL_POSITIONS.map(option => option.value)),
  // Map each input to its presentation value.
  density: Object.freeze(DENSITIES.map(option => option.value)),
});
export const DEFAULT_PREFERENCES = Object.freeze({
  version: APPEARANCE_VERSION, element: "air", mode: "light",
  panelPosition: "right", density: "comfortable",
});

// Get default preferences.
export function getDefaultPreferences(systemMode = "light") {
  return Object.freeze({ ...DEFAULT_PREFERENCES, mode: systemMode === "dark" ? "dark" : "light" });
}

// Invalid fields recover independently; unknown keys and schema versions do not enter application state. Also used for partial updates and stored JSON.
export function validatePreferences(value, defaults = DEFAULT_PREFERENCES) {
  if (!value || typeof value !== "object" || Array.isArray(value) || (value.version != null && value.version !== APPEARANCE_VERSION)) return Object.freeze({ ...defaults });
  const validated = { version: APPEARANCE_VERSION };
  for (const [key, options] of Object.entries(PREFERENCE_SCHEMA)) validated[key] = options.includes(value[key]) ? value[key] : defaults[key];
  return Object.freeze(validated);
}
