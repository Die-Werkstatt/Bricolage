// The shelves, one per software, that scroll between the front of the page and the footer.
const front = document.querySelector(".front");
const footer = document.querySelector("footer");
const tabs = [...document.querySelectorAll(".tabs a")];
const shelves = tabs.map((tab) => document.querySelector(tab.hash));
const calm = matchMedia("(prefers-reduced-motion: reduce)");
let shown = 0;
let next = 0;

function measure() {
  const { style } = document.documentElement;
  style.setProperty("--front", `${front.offsetHeight}px`);
  style.setProperty("--back", `${footer.offsetHeight}px`);
  // Snapping with the heights guessed in the style sheet would leave the page between two shelves.
  style.setProperty("--snap", "y mandatory");
}

function mark() {
  const top = Math.max(0, front.getBoundingClientRect().bottom);
  const away = shelves.map((shelf) => Math.abs(shelf.getBoundingClientRect().top - top));
  shown = away.indexOf(Math.min(...away));
  tabs.forEach((tab, index) => tab.setAttribute("aria-current", index === shown));
}

// Not `scroll-behavior` in the style sheet: a browser that lines the shelves up again after the window
// changed would glide there too, towards heights that are out of date.
function show(index) {
  next = Math.max(0, Math.min(shelves.length - 1, index));
  shelves[next].scrollIntoView({ behavior: calm.matches ? "instant" : "smooth" });
}

/** One notch of a mouse wheel is one shelf, and quick notches add up. On its own, snapping swallows a single notch. */
function turn(event) {
  const notched = event.deltaMode !== WheelEvent.DOM_DELTA_PIXEL || (event.wheelDeltaY && event.wheelDeltaY % 120 === 0);
  const snaps = getComputedStyle(document.documentElement).scrollSnapType !== "none";
  if (!snaps || !notched || event.ctrlKey || event.shiftKey || !event.deltaY || document.querySelector("dialog[open]")) return;
  event.preventDefault();
  show(next + Math.sign(event.deltaY));
}

const sizes = new ResizeObserver(measure);
sizes.observe(front);
sizes.observe(footer);
mark();
measure();
tabs.forEach((tab, index) => tab.addEventListener("click", (event) => {
  event.preventDefault();
  show(index);
}));
addEventListener("scroll", mark);
addEventListener("scrollend", () => (next = shown));
addEventListener("wheel", turn, { passive: false });
