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
  : new Promise((res) => { const c = new MessageChannel(); c.port1.onmessage = () => res(); c.port2.postMessage(0); }));

/** For the checks: the longest stretch of work between two yields, and the longest slice, in ms. */
export const sliceStats = { step: 0, slice: 0, slices: 0 };

/** Run a generator in slices of about `slice` ms; resolves to its return value. */
export async function runSliced(it, slice = 6) {
  let t0 = performance.now(), t = t0, r;
  while (!(r = it.next()).done) {
    const now = performance.now();
    if (now - t > sliceStats.step) sliceStats.step = now - t;
    t = now;
    if (now - t0 > slice) {
      if (now - t0 > sliceStats.slice) sliceStats.slice = now - t0;
      sliceStats.slices++;
      await pause();
      t0 = t = performance.now();
    }
  }
  return r.value;
}
