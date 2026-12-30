// Conner Ward via Claude Code 2026
//
//   node --test src/player/controlSound.test.mjs
//
// The two rules of the control sounds, on the shipped file with a counting AudioContext:
// nothing sounds without a finger on the control, and a fast turn gives at most one notch per 25 ms.
import test from "node:test";
import assert from "node:assert/strict";

let sounds = 0, clock = 1000;
globalThis.window = new EventTarget();
performance.now = () => clock;
globalThis.AudioContext = class {
  state = "running"; sampleRate = 8000; destination = {};
  createBuffer() { return { copyToChannel() {} }; }
  createBufferSource() { return { playbackRate: {}, connect() {}, start() { sounds++; } }; }
  resume() { return Promise.resolve(); }
  suspend() { return Promise.resolve(); }
};
const { press, turn, setControlSounds } = await import("./controlSound.ts");

const control = (cls) => {
  const el = { tagName: cls === "button" ? "BUTTON" : "DIV", classList: { contains: (c) => c === cls }, getAttribute: () => null, setAttribute() {}, removeAttribute() {} };
  return { closest: () => el };
};
const down = (cls, over = {}) => press({ isTrusted: true, pointerId: 1, button: 0, target: control(cls), ...over }, "metal");
const up = () => window.dispatchEvent(Object.assign(new Event("pointerup"), { pointerId: 1 }));
const count = (fn) => { sounds = 0; fn(); return sounds; };
/** the knob from 0 to 1 in `ms`, a pointer event every 2 ms */
const sweep = (ms, e = { isTrusted: true, pointerId: 1 }) => {
  for (let t = 0; t < ms; t += 2) { clock += 2; turn(e, t / ms, (t + 2) / ms); }
};

test("changes without a finger on the control are silent", () => {
  assert.equal(count(() => sweep(2000)), 0, "value moved, nothing held");
  assert.equal(count(() => turn({ isTrusted: true, pointerId: 1 }, 0, 1)), 0, "value jumped, nothing held");
  assert.equal(count(() => { down("knob"); up(); }), 0, "a knob only touched");
  assert.equal(count(() => sweep(2000)), 0, "value moves on after the release");
  assert.equal(count(() => { down("button", { isTrusted: false }); up(); }), 0, "scripted press");
  assert.equal(count(() => { down("knob"); sweep(2000, { isTrusted: true, pointerId: 2 }); }), 0, "another pointer");
  up();
});

test("a held control sounds", () => {
  assert.equal(count(() => { down("button"); up(); }), 2, "button down and up");
  assert.equal(count(() => { down("sk-slider-h"); up(); }), 2, "slider start and stop");
  assert.equal(count(() => { down("knob"); sweep(2000); up(); }), 24, "a slow full turn passes every notch");
});

test("at most one notch per 25 ms", () => {
  const n = count(() => { down("knob"); sweep(200); up(); });
  assert.ok(n >= 4 && n <= 200 / 25, `${n} notches in 200 ms`);
});

test("off is off", () => {
  setControlSounds(false);
  assert.equal(count(() => { down("button"); up(); down("knob"); sweep(2000); up(); }), 0);
  setControlSounds(true);
});
