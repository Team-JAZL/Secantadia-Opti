import { mountWorkspace } from "../features/workspace/workspace.js";
import { createAppearanceService } from "../appearance/appearance-service.js";

// Restore and validate root attributes before creating any visible components.
const appearance = createAppearanceService();
const unmount = mountWorkspace(document.querySelector("#app"), { appearance });
function handlePageHide(event) {
  if (event.persisted) return;
  unmount();
  appearance.destroy();
  window.removeEventListener("pagehide", handlePageHide);
}
window.addEventListener("pagehide", handlePageHide);
