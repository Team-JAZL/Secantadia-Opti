// Render original elemental crystals and connect their choices to workspace appearance.
import { icon } from "./icons.js";

const crystals = [
  // Original cut-stone silhouettes: sphere, oval, cushion topaz, teardrop.
  { key: "air", label: "Air", tagalog: "Hangin",
    fill: "M35 9 48 12 59 21 65 33 65 46 60 58 49 68 35 73 21 69 10 60 5 47 5 34 11 22 22 13Z",
    edges: "M35 9 27 22 22 13M48 12 48 26 59 21M27 22 48 26 57 40 43 57 23 55 13 37ZM5 34 13 37 5 47M11 22 27 22 13 37M65 33 57 40 65 46M57 40 60 58M49 68 43 57 35 73M23 55 21 69M10 60 23 55M27 22 35 40 48 26M35 40 43 57M35 40 23 55",
    facet: "M35 9 27 22 13 37 5 34 11 22 22 13ZM27 22 48 26 35 40Z",
    shade: "M57 40 65 46 60 58 49 68 43 57ZM23 55 43 57 35 73 21 69Z" },
  { key: "water", label: "Water", tagalog: "Tubig",
    fill: "M35 3 44 9 52 18 57 30 60 43 55 58 46 70 35 79 23 70 14 59 9 44 12 31 18 18 27 9Z",
    edges: "M35 3 24 21 18 18M35 3 46 22 52 18M24 21 46 22 49 44 42 64 35 79 27 64 20 43ZM12 31 20 43 9 44M57 30 49 44 60 43M14 59 27 64 23 70M55 58 42 64 46 70M24 21 35 40 46 22M35 40 42 64M35 40 27 64",
    facet: "M35 3 24 21 20 43 9 44 12 31 18 18 27 9ZM24 21 46 22 35 40Z",
    shade: "M49 44 60 43 55 58 46 70 35 79 42 64Z" },
  { key: "earth", label: "Earth", tagalog: "Lupa",
    fill: "M20 6 32 3 46 4 57 9 63 20 65 33 64 55 60 69 49 77 35 79 21 77 10 69 6 55 5 33 7 19 13 10Z",
    edges: "M20 6 20 17 13 10M46 4 50 18 57 9M20 17 50 18 54 29 53 54 46 65 24 65 16 54 16 28ZM7 19 16 28 5 33M63 20 54 29 65 33M6 55 16 54 10 69M64 55 53 54 60 69M21 77 24 65 35 79 46 65 49 77M20 17 35 30 50 18M16 28 35 30 54 29M35 30 35 53 16 54M35 53 53 54M35 53 24 65M35 53 46 65",
    facet: "M20 6 32 3 46 4 50 18 20 17 13 10ZM20 17 16 28 16 54 6 55 5 33 7 19Z",
    shade: "M54 29 65 33 64 55 60 69 49 77 46 65 53 54Z" },
  { key: "fire", label: "Fire", tagalog: "Apoy",
    fill: "M35 3 C42 12 52 24 58 39 C64 53 60 65 50 74 Q35 84 20 74 C10 67 6 54 12 39 C18 24 28 13 35 3Z",
    edges: "M35 3 29 27 18 26M35 3 43 27 51 26M29 27 43 27 51 47 43 65 35 77 25 64 19 47ZM12 39 19 47 10 56M58 39 51 47 60 56M20 74 25 64M50 74 43 65M29 27 35 45 43 27M35 45 25 64M35 45 43 65",
    facet: "M35 3 29 27 19 47 10 56 12 39 18 26ZM29 27 43 27 35 45Z",
    shade: "M51 47 60 56 50 74 35 77 43 65Z" },
];

// Render the same facets in the chooser and the home mark with scoped gradient IDs.
export function stoneMarkup(element, scope) {
  const { key, fill, edges, facet, shade } = crystals.find(stone => stone.key === element) || crystals[0];
  const gradient = `${scope}-${key}`;
  return `<svg class="brilyante__stone" viewBox="0 0 70 82" aria-hidden="true" focusable="false">
    <defs><linearGradient id="${gradient}" x2="80%" y2="100%"><stop stop-color="var(--gem-tip)"/><stop offset=".47" stop-color="var(--gem-body)"/><stop offset="1" stop-color="var(--gem-base)"/></linearGradient></defs>
    <path d="${fill}" fill="url(#${gradient})" stroke="var(--gem-tip)" stroke-width="1.2"/>
    <path d="${shade}" fill="var(--gem-base)" fill-opacity=".46"/>
    <path d="${facet}" fill="white" fill-opacity=".32"/>
    <path d="${edges}" fill="none" stroke="white" stroke-opacity=".58" stroke-width=".74" stroke-linejoin="round"/>
  </svg>`;
}

// Expose all four crystals as theme controls bound to the saved appearance state.
export function mountBrilyantes(section, scope, onSelect, signal) {
  section.innerHTML = crystals.map(({ key, label, tagalog }) => `<button class="brilyante" type="button" data-stone="${key}" aria-pressed="false">
    <span class="brilyante__mount">${stoneMarkup(key, scope)}</span><span class="brilyante__name">${label}<small class="brilyante__tagalog">(${tagalog})</small></span><span class="brilyante__indicator" aria-hidden="true"></span>
  </button>`).join("");
  const buttons = [...section.querySelectorAll(".brilyante")];
  for (const button of buttons) {
    button.addEventListener("click", () => onSelect?.({ element: button.dataset.stone }), { signal });
  }
  return {
    // Keep the selected crystal synchronized with Appearance and restored preferences.
    update(element) {
      for (const button of buttons) button.setAttribute("aria-pressed", String(button.dataset.stone === element));
    },
  };
}

// Put decorative element layers behind the workspace and outside the plot.
export const atmosphereMarkup = `<div class="workspace__atmosphere" aria-hidden="true">
  <div class="atmosphere__scene" data-scene="air"><i></i><i></i><i></i></div>
  <div class="atmosphere__scene" data-scene="water"><i></i><i></i><i></i></div>
  <div class="atmosphere__scene" data-scene="earth"><i></i><i></i><i></i></div>
  <div class="atmosphere__scene" data-scene="fire"><i></i><i></i><i></i></div>
</div>`;

// Add the guided entry point and bring a finished answer into the workbench viewport.
export function mountQuickGuide(workspace, result, signal) {
  workspace.querySelector(".app-header__actions").insertAdjacentHTML("afterbegin", `
    <button class="review-guide-button" type="button" aria-haspopup="dialog" aria-controls="review-guide" title="Quick guide">${icon("info")}<span>Quick guide</span></button>`);
  workspace.insertAdjacentHTML("beforeend", `
    <dialog class="review-guide" id="review-guide" aria-labelledby="review-guide-title">
      <div class="review-guide__head"><h2 id="review-guide-title">Quick guide</h2>
        <form method="dialog"><button class="review-guide__close" type="submit" autofocus>Close</button></form>
      </div>
      <ol>
        <li><strong>Enter a function.</strong> Type an expression in Function or select an example. Open the math keyboard for fractions, powers, and symbols.</li>
        <li><strong>Choose a method.</strong> In Solver, Secant takes two starting guesses and Newton–Raphson takes one. Use the graph to choose guesses near the x-axis.</li>
        <li><strong>Calculate and explore.</strong> Read the result and its stopping reason. Enable <b>Show iterations</b> beneath the graph or inspect the steps in Iterations.</li>
      </ol>
      <p>To see a recorded result for the current method, choose <b>Load sample calculation</b> in Solver.</p>
    </dialog>`);
  const guide = workspace.querySelector(".review-guide");
  const guideButton = workspace.querySelector(".review-guide-button");
  guideButton.addEventListener("click", () => guide.showModal(), { signal });
  guide.addEventListener("close", () => guideButton.focus(), { signal });

  const resultObserver = new MutationObserver(() => {
    if (result.dataset.status === "success" && result.getClientRects().length) {
      result.scrollIntoView({ block: "nearest" });
    }
  });
  resultObserver.observe(result, { attributeFilter: ["data-status"] });
  signal.addEventListener("abort", () => resultObserver.disconnect(), { once: true });
}
