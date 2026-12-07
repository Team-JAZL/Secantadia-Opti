import { mountWorkspace } from "../features/workspace/workspace.js";

const unmount = mountWorkspace(document.querySelector("#app"));
function handlePageHide(event) {
  if (event.persisted) return;
  unmount();
  window.removeEventListener("pagehide", handlePageHide);
}
window.addEventListener("pagehide", handlePageHide);
