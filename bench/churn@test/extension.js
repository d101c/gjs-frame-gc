// Bench workload, never shipped. Two knobs from the environment:
//   CHURN_BALLAST_MB  approximate size of live JS data kept reachable
//   CHURN_RATE        St widgets created and destroyed per second
//   CHURN_GOBJECTS    actors with JS state kept alive (rooted wrappers)
//   CHURN_ANIMATE    1 keeps a visible actor rotating, so the stage paints every frame
//   CHURN_STARVE      1 keeps the main loop from ever being idle
//   CHURN_BUSY_MS     main loop held this many ms out of every 16
// Destroying a widget drops a toggle ref, which is what schedules the
// "Big Hammer" in GJS; the ballast sets how much a full mark has to walk.
import GLib from 'gi://GLib';
import Clutter from 'gi://Clutter';
import Meta from 'gi://Meta';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';

export default class Churn extends Extension {
    enable() {
        const mb = parseInt(GLib.getenv('CHURN_BALLAST_MB') ?? '0');
        const rate = parseInt(GLib.getenv('CHURN_RATE') ?? '50');
        // ~64 bytes per small object with two slots + array entry: 12k objects per MB is a fair estimate
        this._ballast = [];
        for (let i = 0; i < mb * 12000; i++)
            this._ballast.push({i, next: this._ballast[i >> 1] ?? null});
        this._box = new St.BoxLayout({visible: false});
        Main.uiGroup.add_child(this._box);
        // CHURN_GOBJECTS=n: n actors kept alive in a hidden container, each with
        // JS state, so each has a rooted wrapper as real shell UI does.
        const gobjects = parseInt(GLib.getenv('CHURN_GOBJECTS') ?? '0');
        this._keep = new St.Widget({visible: false});
        Main.uiGroup.add_child(this._keep);
        let group = null;
        for (let i = 0; i < gobjects; i++) {
            if (i % 250 === 0) {         // adding to one huge container is quadratic
                group = new St.Widget();
                this._keep.add_child(group);
            }
            const w = new St.Widget();
            w._state = {i};
            group.add_child(w);
        }
        const perTick = Math.max(1, Math.round(rate / 20));
        this._id = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 50, () => {
            for (let i = 0; i < perTick; i++) {
                const l = new St.Label({text: `x${i}`});
                this._box.add_child(l);
                l.destroy();
            }
            return GLib.SOURCE_CONTINUE;
        });
        // CHURN_STARVE=1: an always-ready source above G_PRIORITY_LOW, so that
        // idle-priority work (the GC slices) never gets to run.
        if (GLib.getenv('CHURN_STARVE') === '1')
            this._starve = GLib.idle_add(GLib.PRIORITY_DEFAULT_IDLE, () => GLib.SOURCE_CONTINUE);
        // CHURN_BUSY_MS=n: hold the main loop n ms out of every 16, like a
        // compositor whose frames leave little idle time.
        const busy = parseInt(GLib.getenv('CHURN_BUSY_MS') ?? '0');
        if (busy > 0) {
            this._busy = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 16, () => {
                const end = GLib.get_monotonic_time() + busy * 1000;
                while (GLib.get_monotonic_time() < end)
                    ;
                return GLib.SOURCE_CONTINUE;
            });
        }
        // CHURN_ANIMATE=1: something on screen that changes every frame, so the
        // frame clock runs at the monitor's rate and late frames can be counted.
        if (GLib.getenv('CHURN_ANIMATE') === '1') {
            this._spin = new St.Widget({width: 200, height: 200, x: 300, y: 300,
                style: 'background-color: #2a78d6;'});
            this._spin.set_pivot_point(0.5, 0.5);
            Main.uiGroup.add_child(this._spin);
            // A "later" that reschedules itself: the shell turns eased animations
            // off when headless, this runs before every redraw and asks for the next.
            let angle = 0, last = 0, frames = 0, late = [];
            this._laters = global.compositor.get_laters();
            this._later = this._laters.add(Meta.LaterType.BEFORE_REDRAW, () => {
                this._spin.set_rotation_angle(Clutter.RotateAxis.Z_AXIS, angle = (angle + 1.5) % 360);
                // Frame pacing, measured here: one "[frames]" line every 600 frames
                // with the count and every interval of 25 ms or more (time:ms).
                const now = GLib.get_monotonic_time();
                if (last && now - last >= 25000)
                    late.push(`${(now / 1e6).toFixed(3)}:${((now - last) / 1000).toFixed(1)}`);
                last = now;
                if (++frames % 600 === 0) {
                    console.log(`[frames] ${frames} ${(now / 1e6).toFixed(3)} ${late.join(' ')}`);
                    late = [];
                }
                return GLib.SOURCE_CONTINUE;
            });
        }
        console.log(`[churn] ballast ${mb} MB, ${rate} widgets/s, ${gobjects} kept actors`);
    }
    disable() {
        GLib.source_remove(this._id);
        if (this._busy)
            GLib.source_remove(this._busy);
        if (this._starve)
            GLib.source_remove(this._starve);
        if (this._later)
            this._laters.remove(this._later);
        this._spin?.destroy();
        this._box.destroy();
        this._keep.destroy();
        this._ballast = null;
    }
}
