// The forced full collection must still collect, sliced or not.
//
//   GJS_GC_SLICE_MS=1 gjs -m tests/sliced-hammer.js     (and once without the variable)
//
// A GObject wrapper with a JS property set on it is kept alive by a toggle
// ref. Dropping the last other reference queues the "Big Hammer", which runs
// 10 seconds later. Nothing here calls System.gc(): after 14 seconds, the
// WeakRefs to the dropped wrappers must have been cleared by that collection.
// They are read only once, at the end, because reading a WeakRef keeps its
// target alive for a while.
import GLib from 'gi://GLib';
import Gio from 'gi://Gio';
import System from 'system';

const N = 200;
const weak = [];
(function () {
    const holder = new Gio.ListStore({item_type: Gio.SimpleAction.$gtype});
    for (let i = 0; i < N; i++) {
        const o = new Gio.SimpleAction({name: `a${i}`});
        o.expando = {i};               // forces a toggle ref
        holder.append(o);
        weak.push(new WeakRef(o));
    }
    holder.remove_all();               // toggle refs go down: hammer queued
})();
// Creating a WeakRef keeps its target alive until the microtask queue is
// drained; GJS's own WeakRef tests do the same.
imports._promiseNative.drainMicrotaskQueue();

const loop = new GLib.MainLoop(null, false);
GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 14, () => {
    imports._promiseNative.drainMicrotaskQueue();
    const alive = weak.filter(w => w.deref() !== undefined).length;
    const mode = `GJS_GC_SLICE_MS=${GLib.getenv('GJS_GC_SLICE_MS') ?? 'unset'}`;
    if (alive === 0) {
        print(`PASS: all ${N} wrappers collected (${mode})`);
        loop.quit();
    } else {
        print(`FAIL: ${alive} of ${N} wrappers still alive (${mode})`);
        System.exit(1);
    }
    return GLib.SOURCE_REMOVE;
});
loop.run();
