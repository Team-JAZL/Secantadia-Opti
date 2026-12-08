// Mount the connected workspace and release it during page teardown.
import { mountWorkspace } from "../features/workspace/workspace.js";
import { createAppearanceService } from "../appearance/appearance-service.js";
import { createApi } from "./api.js";

const appearance = createAppearanceService();
const unmount = mountWorkspace(document.querySelector("#app"), { appearance, api: createApi({ solverUrl: "/api/solve", samplingUrl: "/api/sample" }) });
// Release the workspace when the page leaves without entering the back-forward cache.
function handlePageHide(event) {
  if (event.persisted) return;
  unmount();
  appearance.destroy();
  window.removeEventListener("pagehide", handlePageHide);
}
window.addEventListener("pagehide", handlePageHide);
