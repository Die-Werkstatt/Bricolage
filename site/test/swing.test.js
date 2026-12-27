import assert from "node:assert/strict";
import { test } from "node:test";
import { STEP, brush, hold, letGo, makeTool, reach, step } from "../public/swing.js";

const FLOOR = 900;
const ROOM = { left: 0, right: 1000, top: 0, floor: FLOOR };
const corners = [[10, 60], [360, 34], [360, 202], [100, 300], [54, 300]].map(([x, y]) => ({ x, y }));
const hung = () => makeTool({ x: 189, y: 19 }, corners);

function run(tool, seconds, each = () => {}) {
  for (let time = 0; time < seconds; time += STEP) {
    step(tool, ROOM, 1.2);
    each(time);
  }
}

test("a hung tool swings out and rests", () => {
  const tool = hung();
  tool.spin = 2;
  let widest = 0;
  run(tool, 12, () => { widest = Math.max(widest, Math.abs(tool.angle)); });
  assert.ok(widest > 0.1, `swung ${widest}`);
  assert.ok(Math.abs(tool.angle) < 0.01, `rests at ${tool.angle}`);
});

// The pointer crosses 350 px, the width of the tool, and reports its place every `every` seconds.
function passOver(speed, every) {
  const tool = hung();
  let widest = 0;
  let next = 0;
  run(tool, 350 / speed + 2, (time) => {
    if (time * speed < 350 && time >= next) {
      brush(tool, speed, every);
      next += every;
    }
    widest = Math.max(widest, Math.abs(tool.angle));
  });
  return widest;
}

test("a slow pointer moves a tool less than a fast one", () => {
  const [slow, middle, fast] = [80, 400, 2000].map((speed) => passOver(speed, 1 / 60));
  assert.ok(slow < middle && middle < fast, `swung ${slow}, ${middle}, ${fast}`);
  assert.ok(slow < 0.05, `a slow pointer swung it ${slow}`);
  assert.ok(fast < 0.15, `a fast pointer swung it ${fast}`);
});

test("a tool swings the same at any pointer rate", () => {
  assert.ok(Math.abs(passOver(400, 1 / 60) - passOver(400, 1 / 120)) < 0.01);
});

test("a falling tool lands on the floor", () => {
  const tool = hung();
  letGo(tool);
  tool.spin = 3;
  let deepest = 0;
  run(tool, 4, () => { deepest = Math.max(deepest, reach(tool).floor - FLOOR); });
  assert.ok(deepest < 12, `sank ${deepest}`);
  assert.ok(Math.abs(reach(tool).floor - FLOOR) < 1.5, `lies at ${reach(tool).floor}`);
  assert.ok(Math.hypot(tool.vx, tool.vy) < 15, `still moves at ${tool.vy}`);
});

test("a thrown tool stays between the walls", () => {
  for (const vx of [-3000, 3000]) {
    const tool = hung();
    letGo(tool);
    Object.assign(tool, { vx, spin: 5 });
    let out = 0;
    run(tool, 4, () => { out = Math.max(out, ROOM.left - reach(tool).left, reach(tool).right - ROOM.right); });
    assert.ok(out < 20, `went ${out} px past a wall`);
    assert.ok(Math.hypot(tool.vx, tool.vy) < 15, `still moves at ${tool.vx}, ${tool.vy}`);
  }
});

test("a tool thrown up bounces off the top", () => {
  const tool = hung();
  tool.y += 300;
  letGo(tool);
  Object.assign(tool, { vy: -3000, spin: 5 });
  let out = 0;
  run(tool, 4, () => { out = Math.max(out, ROOM.top - reach(tool).top); });
  assert.ok(out < 20, `went ${out} px past the top`);
  assert.ok(Math.abs(reach(tool).floor - FLOOR) < 1.5, `lies at ${reach(tool).floor}`);
});

test("a tool without a floor falls on", () => {
  const tool = hung();
  letGo(tool);
  for (let time = 0; time < 2; time += STEP) step(tool, { ...ROOM, floor: Infinity }, 1.2);
  assert.ok(reach(tool).floor > 4 * FLOOR, `fell to ${reach(tool).floor}`);
});

test("a jumpy pointer does not jerk the tool", () => {
  const tool = hung();
  hold(tool, { x: 230, y: 130 }, 40);
  let before = { x: tool.x, y: tool.y, angle: tool.angle };
  let worst = 0;
  run(tool, 3, (time) => {
    // A pointer that jumps 60 px back and forth eight times a second.
    tool.grip.target = { x: 400 + (Math.floor(time * 16) % 2) * 60, y: 300 };
    worst = Math.max(worst, Math.abs(tool.angle - before.angle));
    before = { x: tool.x, y: tool.y, angle: tool.angle };
  });
  assert.ok(worst <= 14 * STEP + 1e-9, `turned ${worst} rad in one step`);
});

test("gripping a tool does not move it", () => {
  const tool = hung();
  tool.spin = 1;
  run(tool, 0.3);
  const { x, y, vx, vy } = tool;
  hold(tool, { x: 200, y: 140 }, 40);
  step(tool, ROOM, 1.2);
  assert.ok(Math.hypot(tool.x - x, tool.y - y) < 2);
  assert.ok(Math.hypot(tool.vx - vx, tool.vy - vy) < 40);
});
