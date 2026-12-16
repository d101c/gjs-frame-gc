# gjs-frame-gc

Measuring, and shortening, the time GJS garbage collection holds GNOME Shell's
main loop.

In GNOME Shell the JavaScript engine runs on the compositor's main loop. GJS
forces a full, non-incremental collection there every 10 seconds while
GObjects are being released (the "Big Hammer", [gjs#217]). The whole
collection is one pause, and its length follows the size of the live
JavaScript heap. This repository holds:

- a **bench** that runs a real, headless GNOME Shell with a chosen `libgjs` and
  records every collection step, main-loop stall and memory sample;
- **measurements** of GJS `master`, of the branch that removes the Big Hammer
  ([gjs!1137]), and of both with the patch below;
- a **patch** (103 lines, opt-in) that does the same forced collections in
  slices during the main loop's idle time.

![Before and after](results/cross.png)

## Results

GNOME Shell 51.0, mozjs 140, Intel i7-8565U. Workload: 400 `St.Label` created
and destroyed per second, 53 MB of live JS heap, 120 s per run, two runs each.
A "pause" is one major GC slice as logged by the engine (`JS_GC_PROFILE`).

| libgjs | longest pause | pauses over one frame (16.7 ms) | full collections | resident memory at the end |
|---|---|---|---|---|
| `master` (149411d4) | 131, 148 ms | 10, 12 | 10, 12 | 289, 290 MB |
| `master` + slices | 5, 4 ms | 0, 0 | 12, 11 | 293, 299 MB |
| !1137 (b106f61a) | 434, 399 ms | 1, 1 | 1, 1 | 353, 360 MB |
| !1137 + slices | 6, 5 ms | 0, 0 | 1, 1 | 359, 361 MB |

What this shows:

- On `master`, slicing removes the pauses and keeps memory within 3% of the
  Big Hammer, with as many full collections.
- !1137 makes forced collections rare, but the one that comes is two to three
  times longer than a Big Hammer pause, and the shell holds about 23% more
  memory at the end of the run. Slicing shortens that pause; it does not change
  the memory.
- Lowering the resident-set growth threshold on !1137 from 25% to 5% and 2%
  (experiment, not in the patch) brings the extra memory down to 11% and 7%.

The pause grows with the live heap on GJS 1.90.0 and stays flat with slices:

![Pause against live heap](results/scaling.png)

Other scenarios, all in `results/tables.md`: 300 s runs; a main loop held
14 ms out of every 16; a 123 MB heap with 1 ms slices and a main loop held
15 ms out of 16; a main loop that is never idle.

### Late frames

The same bench with one actor repainted on every frame, so that the frame clock
runs at 60 Hz; a late frame is 25 ms or more between two frames (7800 frames
per run, 400 labels per second, 30 MB heap):

![Late frames](results/frames.png)

On stock GJS one frame is late at every forced collection, by one to five
refresh cycles. With 3 ms slices the late frames left (1 to 3 per run) do not
fall on a collection: one comes about 4.5 s after the measuring tools start in
every run, stock included, the others in the first seconds of the shell.
Budgets of 1 to 8 ms give the same result; at 12 ms a frame is late at about
every other collection. Tables in `results/tables.md`.

The shell's own Sysprof trace (`tools/shell-trace.py`, the D-Bus interface
`sysprof-cli --gnome-shell` uses) is recorded next to each of these runs and
agrees with the count; `tools/frames.py` and `tools/syscap.py` read it without
libsysprof.

## The patch

`patches/0001-master-sliced-full-gc.patch` applies to GJS `master` (c5ff3a8b,
16 December) and to 1.90.0;
`patches/0002-mr1137-sliced-full-gc.patch` is the same change for the branch
of !1137. Nothing changes unless `GJS_GC_SLICE_MS=<n>` is set. With it:

- the Big Hammer and the RSS-triggered collection start an incremental full
  collection with a slice of n ms, then run one slice each time the main loop
  has nothing of higher priority to dispatch (`G_PRIORITY_LOW` idle source);
- a collection still running when the next one is due is finished in one go,
  so memory is reclaimed as often as before;
- the sliced collection does not compact, because compacting cannot be
  interrupted (it was the one 40–50 ms pause left).

`patches/0003-profiler-one-mark-per-gc-slice.patch` goes on top of either: GJS
gives Sysprof one "Garbage collection" mark from the start of a collection to
its end, which for a sliced collection includes the idle time between slices
(one 9.2 ms mark for 1.4 ms of work in the test). With it there is one mark per
slice.

### Cost model

L is the live heap, G the garbage, R the roots and traced GObject wrappers,
b the slice budget.

| | Big Hammer | sliced | !1137 alone |
|---|---|---|---|
| longest pause | Θ(L + G) | O(b + R) | Θ(L + G), with a much larger G |
| work per collection | Θ(L + G) | Θ(L + G) plus slice overhead and re-marking of objects written during the cycle | Θ(L + G) |
| collections | one per 10 s while toggle refs drop | same | follows memory growth |

Slicing spreads the work; it does not reduce it. Only removing the Big Hammer
does that.

### Known limits

- The O(b) bound is not exact: root marking and the start of sweeping are not
  interruptible, and both grow with the number of live GObject wrappers. With
  actors kept alive in the bench, the longest slice for a 3 ms budget was
  11 ms at 20 000 actors, 12 ms at 60 000 and 22 ms at 120 000 on master, and
  15 and 30 ms on !1137 (`results/tables.md`, `w-*` runs).
- The idle source runs when the loop is idle, not when a frame deadline is
  known. A slice can start just before a frame is due.
- A main loop that is never idle starves the slices. It also starves the Big
  Hammer itself, whose timer has the same priority: stock GJS did no forced
  collection at all in those runs, and the patched one did one at most.
- The "finish in one go" path was never reached in any run, so it is not
  exercised by the bench.
- Every figure comes from one laptop, with two runs per configuration at most.
  The workloads are synthetic, or a scripted desktop in a VM without GPU
  acceleration.

### In a desktop session

The same comparison in a VM running a full GNOME Shell 51 session (GJS 1.90.0,
17 extensions, a script opening the overview, launching apps, switching and
closing windows), 300 s per session:

| | stock | 3 ms slices |
|---|---|---|
| desktop: pause per forced collection | 18 to 48 ms | 3 to 5 ms, one collection at 25 ms |
| desktop with 18 windows open | 17 to 121 ms | 3 to 8 ms |
| resident memory at the end | 444 MB, 581 MB | 444 MB, 565 MB |

![Desktop session in a VM](results/vm-desktop.png)

`vm/` holds the scripts (`measure.sh`, `activity.py`); `real-session/` the
ones to try the patched library in one's own session, with a rehearsal and an
automatic way back.

## Reproducing

No root needed. Build dependencies are fetched with `apt-get download` and
unpacked into `sysroot/`; meson and ninja go into a venv. The shell under test
has its own `HOME`, XDG directories and D-Bus session.

```
bench/run.sh NAME 120                      # system libgjs
GJS_LIB=$PWD/build-x bench/run.sh NAME 120 # a libgjs built from a GJS tree
tools/report.py out/NAME ...               # pauses and memory
tools/attribute.py out/NAME                # which stalls are GC
tools/plot.py cross out.png label=out/NAME ...
gjs -m tests/sliced-hammer.js              # forced collection still collects
```

`SYSPROF=1 CHURN_ANIMATE=1 bench/run.sh NAME 120` adds the Sysprof trace and
the frame count (`tools/late.py`, `tools/frames.py`).
`real-session/frame-check.py` does the same on one's own session.

`tools/stall-probe.py` alone measures main-loop stalls of the running session,
read-only.

## Disclosure

The bench, the patch and this text were written with an LLM (Claude), which
also ran the measurements. The numbers are the tools' output, unedited; the raw
logs are in `results/raw.tar.zst`.

[gjs#217]: https://gitlab.gnome.org/GNOME/gjs/-/issues/217
[gjs!1137]: https://gitlab.gnome.org/GNOME/gjs/-/merge_requests/1137
