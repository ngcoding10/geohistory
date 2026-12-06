// Long preparation work is written as generators (function*) that yield now and then. runSync runs one to its end
// at once; runSliced runs it in slices of a few milliseconds with the browser free to draw frames in between, so
// that preparing the next map while a change is on screen does not hold up the change's animation.

/** Run a generator to its end; returns its return value. */
export function runSync(it) {
  let r;
  while (!(r = it.next()).done);
  return r.value;
}

// a task boundary: the browser may draw a frame before the work goes on
const pause = () => (globalThis.scheduler?.yield
  ? globalThis.scheduler.yield()
  : new Promise((res) => { const c = new MessageChannel(); c.port1.onmessage = () => { c.port1.close(); res(); }; c.port2.postMessage(0); }));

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

/** For the checks: the longest stretch of work between two yields, and the longest slice, in ms. */
export const sliceStats = { step: 0, slice: 0, slices: 0 };

/** Run a generator in slices of about `slice` ms; resolves to its return value. */
export async function runSliced(it, slice = 6) {
  let t = performance.now(), r;
  // this task's budget is spent already: begin in the next one
  if (t - taskStart(t) > slice) { await pause(); t = performance.now(); newTask(t); }
  while (!(r = it.next()).done) {
    const now = performance.now();
    if (now - t > sliceStats.step) sliceStats.step = now - t;
    t = now;
    const t0 = taskStart(now);
    if (now - t0 > slice) {
      if (now - t0 > sliceStats.slice) sliceStats.slice = now - t0;
      sliceStats.slices++;
      await pause();
      t = performance.now();
      newTask(t);
    }
  }
  return r.value;
}
