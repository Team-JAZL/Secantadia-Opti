export function mountWorkspace(container) {
  const element = document.createElement("div");
  element.className = "workspace";

  element.innerHTML = `
    <header class="workspace__header"></header>
    <nav class="workspace__navigation"
         aria-label="Workspace panels"></nav>
    <aside class="workspace__panel"></aside>
    <main class="workspace__graph"></main>
    <section class="workspace__keyboard" hidden></section>
  `;

    element.querySelector(".workspace__header").textContent =
        "Workspace loaded successfully";
  container.append(element);

  // Create components and mount them into the slots here.

  return () => {
    // Destroy mounted components here before removing the workspace.
    element.remove();
  };
}