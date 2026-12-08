import { APPEARANCE_STORAGE_KEY, getDefaultPreferences, validatePreferences } from "./appearance-config.js";

export function createAppearanceService({ storage: providedStorage, eventTarget = window, root = document.documentElement, matchMedia = query => window.matchMedia(query) } = {}) {
  let storage = providedStorage;
  if (storage === undefined) {
    try { storage = window.localStorage; }
    catch { storage = null; }
  }
  function defaults() {
    try { return getDefaultPreferences(matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"); }
    catch { return getDefaultPreferences(); }
  }
  function decode(raw) {
    try { return validatePreferences(JSON.parse(raw), defaults()); }
    catch { return defaults(); }
  }
  let preferences;
  try { preferences = decode(storage?.getItem(APPEARANCE_STORAGE_KEY) ?? null); }
  catch { preferences = defaults(); }
  const listeners = new Set();
  let destroyed = false;

  function applyRoot() {
    if (!root) return;
    root.dataset.element = preferences.element;
    root.dataset.mode = preferences.mode;
  }
  function publish(next) {
    if (destroyed || Object.keys(next).every(key => next[key] === preferences[key])) return false;
    preferences = next;
    applyRoot();
    for (const listener of listeners) listener(Object.freeze({ ...preferences }));
    return true;
  }
  function handleStorage(event) {
    if (event.key !== APPEARANCE_STORAGE_KEY && event.key !== null) return;
    if (event.storageArea && event.storageArea !== storage) return;
    // External changes are applied without writing back to storage.
    publish(decode(event.newValue));
  }
  applyRoot();
  eventTarget?.addEventListener("storage", handleStorage);
  return Object.freeze({
    getPreferences: () => Object.freeze({ ...preferences }),
    updatePreferences(partialPreferences) {
      if (destroyed) return;
      const next = validatePreferences(partialPreferences, preferences);
      if (publish(next)) {
        try { storage?.setItem(APPEARANCE_STORAGE_KEY, JSON.stringify(preferences)); }
        catch { /* Storage denial/quota failures leave preferences usable in memory. */ }
      }
    },
    resetPreferences() {
      if (destroyed) return;
      try { storage?.removeItem(APPEARANCE_STORAGE_KEY); }
      catch { /* Only this key is reset; never clear other applications' data. */ }
      publish(defaults());
    },
    subscribe(listener) {
      if (destroyed) return () => {};
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
    destroy() {
      destroyed = true;
      eventTarget?.removeEventListener("storage", handleStorage);
      listeners.clear();
    },
  });
}
