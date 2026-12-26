import assert from "node:assert/strict";
import { test } from "node:test";
import { STEP, hold, letGo, lowest, makeTool, step } from "../public/swing.js";

const FLOOR = 900;
const corners = [[10, 60], [360, 34], [360, 202], [100, 300], [54, 300]].map(([x, y]) => ({ x, y }));
const hung = () => makeTool({ x: 189, y: 19 }, corners);

function run(tool, seconds, each = () => {}) {
  for (let time = 0; time < seconds; time += STEP) {
    step(tool, FLOOR, 1.2);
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

test("a falling tool lands on the floor", () => {
  const tool = hung();
  letGo(tool);
  tool.spin = 3;
  let deepest = 0;
  run(tool, 4, () => { deepest = Math.max(deepest, lowest(tool) - FLOOR); });
  assert.ok(deepest < 12, `sank ${deepest}`);
  assert.ok(Math.abs(lowest(tool) - FLOOR) < 1.5, `lies at ${lowest(tool)}`);
  assert.ok(Math.hypot(tool.vx, tool.vy) < 15, `still moves at ${tool.vy}`);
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
  step(tool, FLOOR, 1.2);
  assert.ok(Math.hypot(tool.x - x, tool.y - y) < 2);
  assert.ok(Math.hypot(tool.vx - vx, tool.vy - vy) < 40);
});
