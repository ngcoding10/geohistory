// Long preparation work is written as generators (function*) that yield now and then. runSync runs one to its end
// at once; runSliced runs it in slices of a few milliseconds with the browser free to draw frames in between, so
// that preparing the next map while a change is on screen does not hold up the change's animation.

/** Run a generator to its end; returns its return value. */
export function runSync(it) {
  let r;
  while (!(r = it.next()).done);
  return r.value;
}

// a task of its own, queued behind the tasks waiting. (Each channel is held until its message has come: one that
// nothing held could be collected with its message on the way, and the work waiting on it never went on.)
const posting = new Set();
const post = (res) => {
  const c = new MessageChannel();
  posting.add(c);
  c.port1.onmessage = () => { posting.delete(c); c.port1.close(); res(); };
  c.port2.postMessage(0);
};
// a task boundary
const pause = () => (globalThis.scheduler?.yield ? globalThis.scheduler.yield() : new Promise(post));

// All sliced work in one task shares one budget: several pieces of work started in the same task (the next map's
// changes, the outlines sent to the map, ...) each used to take a full slice before their first pause, which added
// up to one long task. The budget's start is forgotten at the next task (a message posted to ourselves); a slice
// that goes on after a pause is in a task of its own and starts a new budget at once.
let taskT0 = null;
let resetQueued = false;
let resetPort;
const newTask = (now) => {
  taskT0 = now;
  if (resetQueued) return;
  if (resetPort === undefined) {
    resetPort = null;
    if (typeof MessageChannel !== 'undefined') {
      const c = new MessageChannel();
      c.port1.onmessage = () => { taskT0 = null; resetQueued = false; };
      c.port1.unref?.();   // (Node: an open port would keep the process alive)
      resetPort = c.port2;
    }
  }
  if (resetPort) { resetQueued = true; resetPort.postMessage(0); }
};
const taskStart = (now) => { if (taskT0 == null) newTask(now); return taskT0; };

/** For the checks: the longest stretch of work between two yields, the most sliced work between two frames (in
 *  one task where no frames are drawn), the number of pauses and all the sliced work; in ms. */
export const sliceStats = { step: 0, slice: 0, slices: 0, total: 0 };

/** Run a generator in slices of about `slice` ms; resolves to its return value. */
export async function runSliced(it, slice = 6) {
  let t = performance.now(), r;
  if (raf) watchFrame();   // a frame drawn starts a new budget
  // the budget is spent already: begin after a rest, or in the next task
  if (over(t, slice)) { await gap(); t = performance.now(); }
  while (!(r = it.next()).done) {
    const now = performance.now();
    if (now - t > sliceStats.step) sliceStats.step = now - t;
    sliceStats.total += now - t;
    spent += now - t;
    t = now;
    if (over(now, slice)) {
      sliceStats.slice = Math.max(sliceStats.slice, spent);
      sliceStats.slices++;
      await gap();
      t = performance.now();
    }
  }
  spent += performance.now() - t;
  return r.value;
}

// Slices and frames. A task boundary alone did not give the browser its frame: Chrome lets queued tasks run ahead
// of a frame for up to about 100 ms, and while playing from 1750 on, slices of 6 ms that paused with
// scheduler.yield() ran back to back into frames of 50 to 105 ms (Long Animation Frames, 5 to 15 of them in 20 s of
// playing), and in a small window, where the software renderer of the checks draws a frame as fast as a graphics
// chip, a frame in ten took 100 to 150 ms. So all sliced work together now rests after a budget, until the next
// frame is drawn. While something moves on the map (wantFrames, holdFrames: js/map.js) the budget is a part of the
// time between two frames (MOVING_PART of it, MOVING to MOVING_MAX ms: 9 ms at 60 frames a second); while nothing
// moves it is IDLE ms and a rest IDLE_REST ms at most, so that a frame waits for the work 40 ms at most. In both,
// slices pause at task boundaries for clicks and keys. Where frames come slowly (more than SLOW ms apart while
// something moves, or js/travel.js has found the device slow: a weak graphics chip, which can hold the main thread
// up while it draws, as the software renderer of the checks does for 200 ms a frame in a large window), a rest
// costs a whole frame and the work could not keep up with the changes (playing from 1900 went 7 changes in 20 s
// instead of 12): there, as in a hidden page, which draws no frames, task boundaries alone pause the work.
const MOVING = 8, MOVING_MAX = 25, MOVING_PART = 0.55, IDLE = 40, IDLE_REST = 8, SLOW = 50;
const raf = typeof requestAnimationFrame === 'function' ? requestAnimationFrame : null;
let wantUntil = 0, held = null;
/** Frames are wanted for the next `ms` milliseconds (a change, a fade). */
export function wantFrames(ms) {
  const now = performance.now();
  if (now + ms > wantUntil) wantUntil = now + ms;
  if (raf) measureFrames(now);
}
/** Frames are wanted whenever `fn()` is true (the map being moved). */
export function holdFrames(fn) { held = fn; }
let slowDevice = false;
/** The device draws frames slowly (js/travel.js judges it from the frames of its changes). */
export function framesSlow(v) { slowDevice = !!v; }
const visible = () => globalThis.document?.visibilityState !== 'hidden';
const wanted = (now) => now < wantUntil || !!held?.();

// the time between two frames while something moves (ms), measured by a frame callback of our own that runs while
// frames are wanted: the fourth shortest of the last 16, so that frames our own work held up (or a stall: garbage
// collection, a first load) do not count, and a device whose frames all come slowly is found within a few frames
let frameIv = 1000 / 60, loopTok = 0, loopAt = -1e9;
const ivs = [];
function measureFrames(now) {
  if (now - loopAt < 250) return;   // (measuring already)
  const tok = ++loopTok;
  let last = 0;
  loopAt = now;
  const f = (t) => {
    if (tok !== loopTok) return;
    if (last) {
      ivs.push(t - last);
      if (ivs.length > 16) ivs.shift();
      if (ivs.length >= 4) frameIv = [...ivs].sort((a, b) => a - b)[Math.min(3, ivs.length >> 2)];
    }
    last = t;
    loopAt = performance.now();
    if (wanted(loopAt) && visible()) raf(f);
    else { loopTok++; loopAt = -1e9; }
  };
  raf(f);
}
const rests = () => !!raf && visible() && !slowDevice && frameIv < SLOW;
const framed = (now) => { if (!wanted(now) || !raf) return false; measureFrames(now); return rests(); };
const budget = (now) => (framed(now) ? Math.min(MOVING_MAX, Math.max(MOVING, frameIv * MOVING_PART)) : IDLE);
const over = (now, slice) => (rests() && spent > budget(now)) || now - taskStart(now) > slice;

let spent = 0;            // ms of sliced work since the browser last had a chance to draw
let frameTok = 0, framePending = false, frameTimer = 0, frameWaiters = [];
function frameCame(tok) {
  if (tok !== frameTok || !framePending) return;
  framePending = false;
  clearTimeout(frameTimer);
  spent = 0;
  const w = frameWaiters;
  frameWaiters = [];
  for (const f of w) f();
}
function watchFrame() {
  if (framePending) return;
  framePending = true;
  const tok = ++frameTok;
  raf(() => frameCame(tok));
  frameTimer = setTimeout(() => frameCame(tok), 150);
}
// one rest for all the work waiting: until the next frame is drawn (a task queued from the frame's callback runs
// once it is drawn) or `ms`; then each piece of work goes on in a task of its own
let resting = null, restTok = 0;
function rest(ms) {
  if (!resting) {
    const tok = ++restTok;
    resting = new Promise((res) => {
      let tm = 0;
      const end = () => { if (tok !== restTok || !resting) return; resting = null; clearTimeout(tm); spent = 0; res(); };
      tm = setTimeout(end, ms);
      frameWaiters.push(() => post(end));
      watchFrame();
    });
  }
  return resting.then(() => new Promise(post));
}

async function gap() {
  let now = performance.now();
  if (rests() && spent > budget(now)) {
    // (work that went on after the same rest may have spent the budget first)
    do { await rest(framed(now) ? Math.max(33, frameIv * 1.3) : IDLE_REST); now = performance.now(); } while (rests() && spent > budget(now));
  } else await pause();
  newTask(performance.now());
}
