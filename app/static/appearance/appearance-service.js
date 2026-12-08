// Manage appearance state, persistence and cross-tab updates.
import { APPEARANCE_STORAGE_KEY, getDefaultPreferences, validatePreferences } from "./appearance-config.js";

// Create appearance service.
export function createAppearanceService({ storage: providedStorage, eventTarget = window, root = document.documentElement, matchMedia = query => window.matchMedia(query) } = {}) {
  let storage = providedStorage;
  if (storage === undefined) {
    try { storage = window.localStorage; }
    catch { storage = null; }
  }
  // Resolve default preferences from the current system color scheme.
  function defaults() {
    try { return getDefaultPreferences(matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"); }
    catch { return getDefaultPreferences(); }
  }
  // Recover valid preferences from stored JSON or use independent defaults.
  function decode(raw) {
    try { return validatePreferences(JSON.parse(raw), defaults()); }
    catch { return defaults(); }
  }
  let preferences;
  try { preferences = decode(storage?.getItem(APPEARANCE_STORAGE_KEY) ?? null); }
  catch { preferences = defaults(); }
  const listeners = new Set();
  let destroyed = false;

  // Apply the selected palette attributes to the document root.
  function applyRoot() {
    if (!root) return;
    root.dataset.element = preferences.element;
    root.dataset.mode = preferences.mode;
  }
  // Notify subscribers only when validated preferences actually change.
  function publish(next) {
    // Check entries against the required condition.
    if (destroyed || Object.keys(next).every(key => next[key] === preferences[key])) return false;
    preferences = next;
    applyRoot();
    for (const listener of listeners) listener(Object.freeze({ ...preferences }));
    return true;
  }
  // Apply another tab's preference change without writing it back.
  function handleStorage(event) {
    if (event.key !== APPEARANCE_STORAGE_KEY && event.key !== null) return;
    if (event.storageArea && event.storageArea !== storage) return;
    publish(decode(event.newValue));
  }
  applyRoot();
  eventTarget?.addEventListener("storage", handleStorage);
  return Object.freeze({
    // Return an immutable copy of the current appearance preferences.
    getPreferences: () => Object.freeze({ ...preferences }),
    // Validate partial preference changes and persist the resulting selection.
    updatePreferences(partialPreferences) {
      if (destroyed) return;
      const next = validatePreferences(partialPreferences, preferences);
      if (publish(next)) {
        try { storage?.setItem(APPEARANCE_STORAGE_KEY, JSON.stringify(preferences)); }
        catch {  }
      }
    },
    // Remove saved appearance choices and restore current system defaults.
    resetPreferences() {
      if (destroyed) return;
      try { storage?.removeItem(APPEARANCE_STORAGE_KEY); }
      catch {  }
      publish(defaults());
    },
    // Register a change listener and return its unsubscribe callback.
    subscribe(listener) {
      // Run the callback for this operation.
      if (destroyed) return () => {};
      listeners.add(listener);
      // Run the callback for this operation.
      return () => listeners.delete(listener);
    },
    // Release the resources and state owned by this instance.
    destroy() {
      destroyed = true;
      eventTarget?.removeEventListener("storage", handleStorage);
      listeners.clear();
    },
  });
}
