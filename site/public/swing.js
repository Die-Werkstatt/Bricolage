// How a tool moves: held at one point it swings, let go it falls.
// Lengths are CSS pixels, times seconds, angles radians. y points down.
export const STEP = 1 / 240;
const GRAVITY = 2200;
const MAX_SPIN = 14;
const MAX_BRUSH = 0.6;

const clamp = (value, limit) => Math.max(-limit, Math.min(limit, value));

function turn(point, angle) {
  const cos = Math.cos(angle);
  const sin = Math.sin(angle);
  return { x: point.x * cos - point.y * sin, y: point.x * sin + point.y * cos };
}

/** A tool at rest. The corners are its outline, the hook is where it hangs. */
export function makeTool(hook, corners) {
  // The drawing hangs straight, so its weight sits right under the hook.
  const centre = { x: hook.x, y: corners.reduce((sum, c) => sum + c.y, 0) / corners.length };
  const outline = corners.map((c) => ({ x: c.x - centre.x, y: c.y - centre.y }));
  const inertia = outline.reduce((sum, c) => sum + c.x ** 2 + c.y ** 2, 0) / outline.length / 2;
  const tool = { ...centre, angle: 0, vx: 0, vy: 0, spin: 0, home: centre, outline, inertia, grip: null };
  hold(tool, hook, 40);
  return tool;
}

/** Holds the tool at a point on it. `pull` is how fast that point follows `grip.target`. */
export function hold(tool, point, pull) {
  const rx = point.x - tool.x;
  const ry = point.y - tool.y;
  tool.grip = {
    ...point,
    vx: tool.vx - tool.spin * ry,
    vy: tool.vy + tool.spin * rx,
    local: turn({ x: rx, y: ry }, -tool.angle),
    target: { ...point },
    pull,
  };
}

export function letGo(tool) {
  tool.grip = null;
}

/** The world position of a point given relative to the tool's centre. */
export function place(tool, local) {
  const r = turn(local, tool.angle);
  return { x: tool.x + r.x, y: tool.y + r.y };
}

/** How far the tool reaches: its leftmost and rightmost x, its highest and lowest y. */
export function reach(tool) {
  const corners = tool.outline.map((c) => place(tool, c));
  const xs = corners.map((c) => c.x);
  const ys = corners.map((c) => c.y);
  return { left: Math.min(...xs), right: Math.max(...xs), top: Math.min(...ys), floor: Math.max(...ys) };
}

/** A pointer passing over a hung tool at `speed` for `time` drags it along, never faster than it moves itself. */
export function brush(tool, speed, time) {
  const spin = clamp(-speed * 0.0004, MAX_BRUSH);
  if (spin * (spin - tool.spin) > 0) tool.spin += (spin - tool.spin) * Math.min(1, time / 0.12);
}

function swing(tool, drag) {
  const { grip } = tool;
  // The grip follows its target like a damped spring, so a jumpy pointer never jerks the tool.
  const ax = grip.pull ** 2 * (grip.target.x - grip.x) - 2 * grip.pull * grip.vx;
  const ay = grip.pull ** 2 * (grip.target.y - grip.y) - 2 * grip.pull * grip.vy;
  grip.vx += ax * STEP;
  grip.vy += ay * STEP;
  grip.x += grip.vx * STEP;
  grip.y += grip.vy * STEP;
  const arm = turn({ x: -grip.local.x, y: -grip.local.y }, tool.angle);
  const torque = arm.x * (GRAVITY - ay) + arm.y * ax;
  tool.spin += (torque / (tool.inertia + arm.x ** 2 + arm.y ** 2) - drag * tool.spin) * STEP;
  tool.spin = clamp(tool.spin, MAX_SPIN);
  tool.angle += tool.spin * STEP;
  const now = turn({ x: -grip.local.x, y: -grip.local.y }, tool.angle);
  tool.x = grip.x + now.x;
  tool.y = grip.y + now.y;
  tool.vx = grip.vx - tool.spin * now.y;
  tool.vy = grip.vy + tool.spin * now.x;
}

/** Throws a corner back that runs into a side of the room. (nx, ny) points out of the room. */
function bounce(tool, corner, nx, ny, side) {
  const r = turn(corner, tool.angle);
  const vx = tool.vx - tool.spin * r.y;
  const vy = tool.vy + tool.spin * r.x;
  const into = vx * nx + vy * ny;
  if ((tool.x + r.x) * nx + (tool.y + r.y) * ny < side || into <= 0) return;
  const along = vx * ny - vy * nx;
  const arm = r.x * ny - r.y * nx;
  const slide = r.x * nx + r.y * ny;
  const push = ((into > 150 ? 1.3 : 1) * into) / (1 + arm ** 2 / tool.inertia);
  const rub = clamp(along / (1 + slide ** 2 / tool.inertia), 0.5 * push);
  tool.vx -= push * nx + rub * ny;
  tool.vy -= push * ny - rub * nx;
  tool.spin += (slide * rub - arm * push) / tool.inertia;
}

/** Moves the tool one STEP inside `room`. Returns whether it lies on the floor. */
export function step(tool, room, drag) {
  if (tool.grip) {
    swing(tool, drag);
    return false;
  }
  tool.vy += GRAVITY * STEP;
  for (const corner of tool.outline) {
    bounce(tool, corner, 0, 1, room.floor);
    bounce(tool, corner, 0, -1, -room.top);
    bounce(tool, corner, -1, 0, -room.left);
    bounce(tool, corner, 1, 0, room.right);
  }
  tool.spin = clamp(tool.spin, MAX_SPIN);
  tool.x += tool.vx * STEP;
  tool.y += tool.vy * STEP;
  tool.angle += tool.spin * STEP;
  const { left, right, top, floor } = reach(tool);
  tool.x += (Math.max(0, room.left - left) - Math.max(0, right - room.right)) * 0.2;
  tool.y += (Math.max(0, room.top - top) - Math.max(0, floor - room.floor)) * 0.2;
  return floor >= room.floor;
}
