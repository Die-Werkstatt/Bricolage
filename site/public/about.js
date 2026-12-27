// The "Learn more" pop-ups, the project that shows what Asset Organizer does and the clip that shows what
// Video Depth does.
const TYPING = 45; // ms per letter
const calm = matchMedia("(prefers-reduced-motion: reduce)");

for (const button of document.querySelectorAll("[data-opens]")) {
  const dialog = document.getElementById(button.dataset.opens);
  button.addEventListener("click", () => dialog.showModal());
  // The page behind shows that the download has started.
  dialog.querySelector("[download]")?.addEventListener("click", () => dialog.close());
}

const demo = document.querySelector("[data-demo]");
const buttons = [...demo.querySelectorAll("[data-do]")];
const names = [...demo.querySelectorAll("[data-name]")];
const status = demo.querySelector("figcaption");
const asset = { name: "Car", folder: "Props", deleted: false };
let typing = 0;

function type(name) {
  clearTimeout(typing);
  const shown = names[0].textContent;
  if (shown === name) return;
  const next = name.startsWith(shown) ? name.slice(0, shown.length + 1) : shown.slice(0, -1);
  for (const element of names) element.textContent = calm.matches ? name : next;
  typing = setTimeout(type, TYPING, name);
}

function arrange() {
  const rows = ["Props", "Crate", "Vehicles", "Trash"];
  const under = { Props: 1, Vehicles: 3 };
  rows.splice(asset.deleted ? 4 : under[asset.folder], 0, "asset");
  let line = 0;
  for (const row of rows) {
    demo.querySelector(`[data-row="${row}"]`).style.setProperty("--line", line);
    line += row === "asset" ? 2 : 1;
  }
  demo.querySelector("[data-used]").classList.toggle("gone", asset.deleted);
  for (const button of buttons) button.disabled = (button.dataset.do === "restore") !== asset.deleted;
}

const actions = {
  rename() {
    asset.name = asset.name === "Car" ? "Truck" : "Car";
    return `${asset.name} is the new name of the asset, its files and its entry in the shot.`;
  },
  move() {
    asset.folder = asset.folder === "Props" ? "Vehicles" : "Props";
    return `${asset.name} is in ${asset.folder}. The shot still finds it.`;
  },
  remove() {
    asset.deleted = true;
    return `${asset.name} is in the trash of the project, and out of the shot.`;
  },
  restore() {
    asset.deleted = false;
    return `${asset.name} is back in ${asset.folder}, and in the shot.`;
  },
};

for (const button of buttons) {
  button.addEventListener("click", () => {
    status.textContent = actions[button.dataset.do]();
    type(asset.name);
    arrange();
    // The button that was pressed can switch itself off, which would lose the keyboard's place.
    if (button.disabled) buttons.find((other) => !other.disabled).focus();
  });
}
arrange();

const clip = document.querySelector("[data-depth]");
const near = clip.querySelector("[data-near]");
const far = clip.querySelector("[data-far]");

/** The greys of the workflow: white at the near limit, black at the far one, the same steps in between. */
function shade() {
  for (const limit of [near, far]) limit.nextElementSibling.textContent = limit.value;
  for (const part of clip.querySelectorAll("[data-distance]")) {
    const white = Math.max(0, Math.min(1, (far.value - part.dataset.distance) / (far.value - near.value)));
    part.style.fill = `rgb(${Array(3).fill(Math.round(white * 255))})`;
  }
}
clip.addEventListener("input", shade);
shade();
