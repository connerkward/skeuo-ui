// Conner Ward via Claude Code 2026
//
// The sound and the notches of the painted controls. Synthesized here, no audio files; the recipes are those of the
// Skeuo-UI film (portfolio scripts/reel-sound.py: detent, heavy, land, MATERIAL), shortened and much quieter.
//
// THE RULE: a sound needs a finger. press() is called from a pointerdown on a control and opens a grip for that
// pointer; notches and the release only sound while that grip is open. Values that change on their own (song progress,
// Spotify polling, presets, scripted clicks) never come through here, so they are silent.

/** Turns the sounds AND their switch in the bars on or off together. */
export const CONTROL_SOUNDS_ENABLED = true;

export type Material = "metal" | "stone" | "glass" | "clay" | "wet" | "plastic";
export type Kind = "notch" | "grab" | "stop" | "down" | "up";

// No skin carries a material in its data. By skin id, else by the donor style its hardware comes from, else plastic.
const SKIN_MATERIAL: Record<string, Material> = {
  winamp: "metal", halo: "metal", manray: "metal", worldcup: "metal", fallout: "metal", egypt: "metal",
  stonehead: "stone", chacmool: "stone", obelisk: "stone",
  wmp: "glass", toilet: "glass",
  burger: "clay", cupcake: "clay", poophero: "clay",
  biomech: "wet", frog2: "wet", pebble: "wet", tomato: "wet",
  scarab: "plastic",
};
export const skinMaterial = (id: string, style: string): Material => SKIN_MATERIAL[id] ?? SKIN_MATERIAL[style] ?? "plastic";

/* ---------- the notches of a knob ---------- */
const NOTCHES = 24;            // over the whole turn: one every 11 degrees
const NOTCH_GAP_MS = 25;       // at most one per this long, so a fast turn does not become a buzz
/** Where the cap is drawn for a value: it rests in the notches and hurries between them. The value itself stays smooth. */
export const notched = (v: number) => v - (0.8 * Math.sin(2 * Math.PI * NOTCHES * v)) / (2 * Math.PI * NOTCHES);

/* ---------- grips ---------- */
interface Touch { isTrusted: boolean; pointerId: number }
interface Grip { el: Element; material: Material; end: Kind | null; notch?: number }
const grips = new Map<number, Grip>();
let lastNotch = -Infinity;

/** pointerdown anywhere on a skin: a control under it sounds and is marked data-held, which is what makes it go down on
 *  screen (touch browsers give :active late or not at all where the control owns the gesture). */
export function press(e: Touch & { button: number; target: EventTarget }, material: Material) {
  if (!e.isTrusted || e.button !== 0) return;
  const el = (e.target as Element).closest("button, .knob, .xy, .sk-slider-h, .sk-slider-v, .sk-slider-arc, .sk-slider-path");
  if (!el || el.getAttribute("data-disabled") === "true") return;
  const [start, end]: [Kind | null, Kind | null] =
    el.tagName === "BUTTON" ? ["down", "up"] : el.classList.contains("knob") ? [null, null] : ["grab", "stop"];
  if (!grips.size) {
    window.addEventListener("pointerup", release);
    window.addEventListener("pointercancel", release);
  }
  grips.set(e.pointerId, { el, material, end });
  el.setAttribute("data-held", "");
  if (start) play(start, material);
}

/** A knob turned by a pointer from one value to the next. */
export function turn(e: Touch, from: number, to: number) {
  const g = grips.get(e.pointerId);
  if (!e.isTrusted || !g) return;
  g.notch ??= Math.round(from * NOTCHES);
  if (Math.abs(to * NOTCHES - g.notch) < 0.6) return;      // over half, so a still hand on the edge does not rattle
  g.notch = Math.round(to * NOTCHES);
  const now = performance.now();
  if (now - lastNotch < NOTCH_GAP_MS) return;
  lastNotch = now;
  play("notch", g.material);
  // before the first finished tap the browser refuses this and logs it as an error
  if (on && navigator.userActivation?.hasBeenActive) navigator.vibrate?.(8);
}

function release(e: PointerEvent) {
  const g = grips.get(e.pointerId);
  if (!g) return;
  grips.delete(e.pointerId);
  g.el.removeAttribute("data-held");
  if (!grips.size) {
    window.removeEventListener("pointerup", release);
    window.removeEventListener("pointercancel", release);
  }
  if (g.end) play(g.end, g.material);
}

/* ---------- the switch ---------- */
const KEY = "skeuo:controlSounds";
let on = CONTROL_SOUNDS_ENABLED && (() => { try { return localStorage.getItem(KEY) !== "off"; } catch { return true; } })();
export const controlSoundsOn = () => on;
export function setControlSounds(v: boolean) {
  on = CONTROL_SOUNDS_ENABLED && v;
  try { localStorage.setItem(KEY, v ? "on" : "off"); } catch { /* not remembered, still works */ }
}

/* ---------- playing ---------- */
let ctx: AudioContext | null = null;
let idle: ReturnType<typeof setTimeout> | undefined;
function play(kind: Kind, material: Material) {
  if (!on || typeof AudioContext === "undefined") return;
  const c = (ctx ??= new AudioContext({ latencyHint: "interactive" }));
  const asked = performance.now();
  // a sound the browser held back (first touch, waking up) is dropped when it would come late
  const go = () => { if (performance.now() - asked < 120) emit(c, kind, material); };
  if (c.state === "running") go(); else c.resume().then(go, () => {});
  clearTimeout(idle);
  idle = setTimeout(() => void c.suspend(), 30_000);        // an open context keeps the sound device awake
}

const buffers = new Map<string, AudioBuffer>();
/** One sound = one buffer source. Takes any context, so the same code renders offline. */
export function emit(c: BaseAudioContext, kind: Kind, material: Material) {
  const key = `${kind} ${material} ${c.sampleRate}`;
  let b = buffers.get(key);
  if (!b) {
    const x = samples(kind, material, c.sampleRate);
    b = c.createBuffer(1, x.length, c.sampleRate);
    b.copyToChannel(x, 0);
    buffers.set(key, b);
  }
  const s = c.createBufferSource();
  s.buffer = b;
  s.playbackRate.value = 0.98 + Math.random() * 0.04;       // no two notches are the same
  s.connect(c.destination);
  s.start();
}

/* ---------- making ---------- */
// ring: frequencies, seconds each rings, how loud. noise: seconds, from, to Hz, level. tick: how high and how long a
// notch sits against the film's metal one. trim: dB on everything that rings, because a long high ring sounds louder
// than a short low one at the same peak (evened out by A-weighted energy).
const MATERIAL: Record<Material, { ring: [number[], number[], number[]]; noise: [number, number, number, number]; tick: [number, number]; trim: number }> = {
  metal:   { ring: [[196, 331, 547, 842, 1310, 2030, 3170], [.16, .30, .26, .20, .14, .09, .05], [1, .8, .6, .45, .3, .22, .15]], noise: [.006, 500, 7000, 1.6], tick: [1, 1], trim: -2 },
  stone:   { ring: [[182, 243, 371, 590, 905, 1480], [.060, .055, .040, .028, .018, .010], [1, .9, .8, .6, .4, .3]], noise: [.014, 250, 3800, 1.8], tick: [.62, .8], trim: 0 },
  glass:   { ring: [[1180, 1870, 2790, 4210, 5900], [.30, .22, .16, .09, .05], [.8, 1, .5, .3, .2]], noise: [.002, 2500, 12000, .6], tick: [1.5, 2.2], trim: -8 },
  clay:    { ring: [[210, 318, 455, 690], [.045, .035, .025, .015], [1, .8, .4, .2]], noise: [.012, 200, 1500, 1.2], tick: [.4, .9], trim: 0 },
  wet:     { ring: [[230, 395, 610], [.05, .04, .03], [1, .7, .5]], noise: [.050, 300, 1900, 1.8], tick: [.32, 1.1], trim: 0 },
  plastic: { ring: [[265, 470, 890, 1650], [.022, .018, .012, .007], [1, .8, .6, .3]], noise: [.004, 600, 5000, 1], tick: [.78, .7], trim: 0 },
};
const PEAK_DB: Record<Kind, number> = { notch: -24, grab: -28, stop: -23, down: -19, up: -22 };

export function samples(kind: Kind, material: Material, rate: number): Float32Array<ArrayBuffer> {
  const { ring: [f, k, a], noise: [tau, lo, hi, level], tick: [pitch, long], trim } = MATERIAL[material];
  const n = Math.ceil(rate * (kind === "notch" ? 0.09 : 0.32));
  const make = (fn: (t: number) => number) => Float32Array.from({ length: n }, (_, i) => fn(i / rate));
  const unit = (x: Float32Array) => { const p = x.reduce((m, v) => Math.max(m, Math.abs(v)), 1e-9); return x.map((v) => v / p); };
  const modes = (fs: number[], taus: number[], amps: number[], up = 1, len = 1) =>
    unit(make((t) => fs.reduce((s, hz, i) => s + amps[i] * Math.exp(-t / (taus[i] * len)) * Math.sin(2 * Math.PI * hz * up * t), 0)));
  const burst = (secs: number, from: number, to: number, attack = 0) => {
    const h = 1 - Math.exp((-2 * Math.PI * from) / rate), l = 1 - Math.exp((-2 * Math.PI * Math.min(to, rate * 0.45)) / rate);
    let low = 0, y1 = 0, y2 = 0;
    return unit(make((t) => {
      const x = (Math.random() * 2 - 1) * Math.exp(-t / secs) * (attack ? Math.min(1, t / attack) : 1);
      low += h * (x - low); y1 += l * (x - low - y1); y2 += l * (y1 - y2);
      return y2;
    }));
  };
  const mix = (...parts: [Float32Array, number][]) => make(() => 0).map((_, i) => parts.reduce((s, [x, g]) => s + x[i] * g, 0));
  // the film's pushed button, in the skin's material: its body plus a short ring of what it is made of
  const button = (up: number, len: number) => mix(
    [modes([205, 330, 880, 1540, 2700], [.045, .035, .016, .010, .006], [1, .8, .9, .7, .4], up, len), 0.6],
    [burst(0.003, 700, 7000), 0.4],
    [modes(f, k.map((s) => Math.min(s, 0.09)), a, up, len), 0.8],
    [burst(Math.min(tau, 0.02), lo * up, hi * up), level * 0.35]);
  const x =
    kind === "notch" ? mix([modes([2150, 3480, 5300, 640], [.007, .005, .003, .011], [1, .7, .4, .7], pitch, long), 0.9],
                           [burst(0.0012, 1800 * pitch, 12000 * pitch), 0.5])
    : kind === "down" ? button(1, 1)
    : kind === "up" ? button(1.35, 0.6)
    : kind === "grab" ? mix([burst(0.014, lo, hi, 0.004), 1], [modes(f, k.map((s) => Math.min(s, 0.03)), a, 1.2), 0.35])
    : mix([modes(f, k.map((s) => Math.min(s, 0.07)), a), 1], [burst(Math.min(tau, 0.02), lo, hi), level * 0.4]);
  const gain = 10 ** ((PEAK_DB[kind] + (kind === "notch" || kind === "grab" ? 0 : trim)) / 20);
  const fade = rate * 0.01;
  return unit(x).map((v, i) => v * gain * Math.min(1, (n - 1 - i) / fade));   // ends at zero, however long it rings
}
