import { STEP, brush, hold, letGo, makeTool, place, reach, step } from "/swing.js";

// Where each drawing hangs, and its outline, in the units of its viewBox.
const DRAWINGS = {
  "comfyui/previs": {
    hook: [189, 19],
    outline: [[12, 88], [170, 9], [208, 9], [362, 34], [362, 202], [108, 300], [54, 300], [12, 148]],
  },
  "comfyui/video-depth": {
    hook: [189, 19],
    outline: [[14, 62], [28, 28], [170, 9], [208, 9], [294, 18], [402, 77], [378, 104], [240, 286], [78, 286], [14, 128]],
  },
  "prism/asset-organizer": {
    hook: [190, -25],
    outline: [[0, 134], [171, -35], [209, -35], [292, 98], [402, 270], [364, 297], [306, 318], [0, 168]],
  },
};
const IN_HAND = 40; // how fast a tool follows: the pointer, its hook
const TO_HOOK = 9;

const scroller = document.body;
const page = document.querySelector(".page");
const footer = document.querySelector("footer");
const legend = document.querySelector("legend");
const question = legend.textContent;
const ways = [...document.querySelectorAll(".way")].filter((way) => way.querySelector(":enabled"));

let tools = [];
let hand = null;
let passing = { x: 0, time: 0 };
let frame = 0;
let last = 0;
let owed = 0;
let size = "";
let room = { left: 0, right: 0, top: 0, floor: 0 };
let said = 0;

function say(text) {
  clearTimeout(said);
  legend.textContent = text;
}

function announce(name) {
  say(`${name} is downloading`);
  said = setTimeout(() => say(question), 3500);
}

/** Reads where the tools hang on the page and puts every one on its hook, except those taken.
    A hung tool is measured from the top of the page, every other one from the top of the window. */
function hang() {
  size = `${page.offsetWidth} ${page.offsetHeight}`;
  room = { left: 0, right: page.offsetWidth, top: 0, floor: footer.getBoundingClientRect().top };
  const missing = tools.filter(({ state }) => state === "leaving" || state === "taken").map(({ hanger }) => hanger);
  tools = [...document.querySelectorAll("[data-tool]")].map((article) => {
    const hanger = article.querySelector(".hanger");
    const svg = hanger.querySelector("svg");
    const box = svg.getBoundingClientRect();
    const view = svg.viewBox.baseVal;
    const scale = box.width / view.width;
    const at = ([x, y]) => ({ x: box.left + x * scale, y: box.top + scroller.scrollTop + (y - view.y) * scale });
    const { hook, outline } = DRAWINGS[article.dataset.tool];
    const body = makeTool(at(hook), outline.map(at));
    const pivot = `${hook[0]} ${view.y + (body.home.y - box.top - scroller.scrollTop) / scale}`;
    const state = missing.includes(hanger) ? "taken" : "hung";
    show(hanger, state);
    hanger.style.setProperty("--left", `${box.left}px`);
    hanger.style.setProperty("--top", `${box.top + scroller.scrollTop}px`);
    hanger.style.setProperty("--width", `${box.width}px`);
    return {
      hanger, body, scale, pivot,
      hook: at(hook),
      drawing: hanger.querySelector(".tool"),
      name: article.querySelector("h2").textContent,
      link: article.querySelector(".button"),
      state, time: 0, landed: 0,
    };
  });
  hand = null;
}

function show(hanger, state) {
  hanger.classList.toggle("off", state !== "hung");
  hanger.classList.toggle("loose", ["held", "falling", "leaving"].includes(state));
  hanger.classList.toggle("held", state === "held");
  hanger.classList.toggle("taken", state === "taken");
}

/** Off its hook, a tool is fixed to the window. Moving it along with the scrolling in here would come
    a frame late, because the browser scrolls without waiting for scripts. */
function become(tool, state) {
  const way = ((state === "hung") - (tool.state === "hung")) * scroller.scrollTop;
  const { body } = tool;
  for (const point of [body, body.grip, body.grip?.target]) if (point) point.y += way;
  Object.assign(tool, { state, time: 0, landed: 0 });
  show(tool.hanger, state);
  wake();
}

function drop(tool) {
  letGo(tool.body);
  become(tool, "falling");
}

function goHome(tool) {
  const { body, hook } = tool;
  hold(body, place(body, { x: hook.x - body.home.x, y: hook.y - body.home.y }), TO_HOOK);
  body.grip.target = { x: hook.x, y: hook.y - scroller.scrollTop };
  become(tool, "returning");
}

/** The hook moves with its shelf, the hand on the window. */
function aim(tool) {
  const { grip } = tool.body;
  if (tool.state === "returning") grip.target.y = tool.hook.y - scroller.scrollTop;
  if (tool.state !== "held") return;
  // A tool in the hand stops at the edges of the window and above the footer.
  const { left, right, top, floor } = reach(tool.body);
  grip.target = {
    x: Math.max(room.left + grip.x - left, Math.min(hand.x, room.right + grip.x - right)),
    y: Math.max(room.top + grip.y - top, Math.min(hand.y, room.floor + grip.y - floor)),
  };
}

function advance(tool) {
  const { body } = tool;
  tool.time += STEP;
  const touching = step(body, tool.state === "leaving" ? { ...room, floor: Infinity } : room, tool.state === "held" ? 5 : 1.4);
  if (touching) tool.landed += STEP;
  if (tool.state === "falling" && (tool.landed > 0.8 || tool.time > 2.4)) goHome(tool);
  if (tool.state === "leaving" && body.y > innerHeight + tool.hanger.offsetWidth) become(tool, "taken");
  if (tool.state !== "returning") return;
  const { grip } = body;
  grip.pull = Math.min(IN_HAND, TO_HOOK + tool.time * 12);
  if (Math.hypot(grip.target.x - grip.x, grip.target.y - grip.y) < 0.5) {
    grip.pull = IN_HAND;
    // Whole turns look the same, so the tool swings to rest the short way.
    body.angle = Math.atan2(Math.sin(body.angle), Math.cos(body.angle));
    become(tool, "hung");
  }
}

function draw({ body, drawing, scale, pivot }) {
  const x = (body.x - body.home.x) / scale;
  const y = (body.y - body.home.y) / scale;
  drawing.setAttribute("transform", `translate(${x} ${y}) rotate(${(body.angle * 180) / Math.PI} ${pivot})`);
}

function resting({ state, body }) {
  return state === "taken" || state === "hung" && Math.abs(body.angle) < 0.002 && Math.abs(body.spin) < 0.01;
}

function tick(now) {
  owed += Math.min(0.05, (now - (last || now)) / 1000);
  last = now;
  room.floor = footer.getBoundingClientRect().top;
  tools.forEach(aim);
  for (; owed >= STEP; owed -= STEP) tools.forEach(advance);
  tools.forEach(draw);
  frame = tools.every(resting) ? 0 : requestAnimationFrame(tick);
}

function wake() {
  if (frame) return;
  last = 0;
  frame = requestAnimationFrame(tick);
}

function wayUnder(x, y) {
  return ways.find((way) => {
    const box = way.getBoundingClientRect();
    return x > box.left && x < box.right && y > box.top && y < box.bottom;
  });
}

/** The tool under the pointer. While it hangs, the gaps between its parts count too. */
function toolAt(target) {
  const part = target.closest?.(".tool, .hanger:not(.off) .place");
  return part && tools.find((tool) => tool.state !== "leaving" && tool.hanger.contains(part));
}

function down(event) {
  const tool = event.button === 0 && toolAt(event.target);
  if (!tool || hand) return;
  const { clientX: x, clientY: y, pointerId: id } = event;
  hand = { tool, id, x, y, from: { x, y } };
}

function pass(event) {
  const time = (event.timeStamp - passing.time) / 1000;
  const way = event.clientX - passing.x;
  passing = { x: event.clientX, time: event.timeStamp };
  const tool = event.pointerType === "mouse" && !event.buttons && toolAt(event.target);
  if (tool?.state !== "hung" || !way || time <= 0) return;
  brush(tool.body, way / time, time);
  wake();
}

function move(event) {
  if (!hand) return pass(event);
  if (event.pointerId !== hand.id) return;
  const { tool, from } = hand;
  hand.x = event.clientX;
  hand.y = event.clientY;
  const dx = Math.abs(hand.x - from.x);
  const dy = Math.abs(hand.y - from.y);
  if (tool.state !== "held") {
    const scrolling = event.pointerType === "touch" && dy > dx;
    if (scrolling || Math.hypot(dx, dy) < 5) return;
    page.setPointerCapture(event.pointerId);
    page.classList.add("carrying");
    become(tool, "held");
    hold(tool.body, from, IN_HAND);
  }
  if (!ways.length) return;
  const over = wayUnder(hand.x, hand.y);
  ways.forEach((way) => way.classList.toggle("under", way === over));
  const text = over ? `Let go to download ${tool.name}` : `Drop ${tool.name} below to download`;
  if (legend.textContent !== text) say(text);
}

function up(event) {
  if (!hand || event.pointerId !== hand.id) return;
  const { tool } = hand;
  hand = null;
  if (tool.state !== "held") return;
  page.classList.remove("carrying");
  ways.forEach((way) => way.classList.remove("under"));
  say(question);
  drop(tool);
  if (event.type === "pointerup" && wayUnder(event.clientX, event.clientY)) tool.link.click();
}

/** A downloaded tool falls past the footer and off the page, and its place stays empty. */
function downloaded(tool) {
  announce(tool.name);
  const { state, body } = tool;
  if (state === "held" || state === "leaving" || state === "taken") return;
  letGo(body);
  become(tool, "leaving");
  if (state !== "hung") return;
  const side = Math.sign(page.offsetWidth / 2 - tool.hook.x) || 1;
  Object.assign(body, { vx: 90 * side, vy: -320, spin: 2 * side });
}

function start() {
  hang();
  tools.forEach((tool, index) => {
    // The button on the page and the one in the pop-up.
    tool.hanger.closest("article").addEventListener("click", (event) => {
      if (event.target.closest("[download]")) downloaded(tools[index]);
    });
    tool.body.spin = index % 2 ? -0.5 : 0.45;
  });
  page.addEventListener("pointerdown", down);
  page.addEventListener("pointermove", move);
  page.addEventListener("pointerup", up);
  page.addEventListener("pointercancel", up);
  // Selected text reaches across the tools, and the browser would drag a picture of it instead of the tool.
  page.addEventListener("dragstart", (event) => hand && event.preventDefault());
  new ResizeObserver(() => {
    if (size === `${page.offsetWidth} ${page.offsetHeight}`) return;
    hang();
    tools.forEach(draw);
  }).observe(page);
  wake();
}

// The hooks sit where the text puts them, and the text moves once the fonts arrive.
if (!matchMedia("(prefers-reduced-motion: reduce)").matches) document.fonts.ready.then(start);
