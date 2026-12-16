<!-- DRAFT, not posted. For https://gitlab.gnome.org/GNOME/gjs/-/merge_requests/1137 -->
<!-- Before posting: make the repository public and put its URL in place of <REPO URL>. -->

Some performance numbers for this branch, since the description says it still
needs performance testing. Measurements first; there is a small experiment at
the end that I can turn into a merge request if it is of any use.

**Setup.** GNOME Shell 51.0, mozjs 140, Intel i7-8565U laptop, a `libgjs`
built from the tree under test, `JS_GC_PROFILE=0` logging every major GC
slice. The bench is a headless shell with its own D-Bus session and one
synthetic extension (creates and destroys `St.Label`s, keeps a JS heap and a
number of actors alive, repaints one actor on every frame so the frame clock
runs at 60 Hz). Bench, tools, raw logs: <REPO URL>

### 1. This branch against master

400 labels per second, 53 MB of live JS heap, 120 s, two runs each:

| libgjs | longest GC pause | full collections | RSS at the end |
|---|---|---|---|
| master (149411d4) | 131, 148 ms | 10, 12 | 289, 290 MB |
| this branch (b106f61a) | 434, 399 ms | 1, 1 | 353, 360 MB |

Over 300 s: master 130 ms, 25 collections, 299 MB; this branch 190 ms,
1 collection, 420 MB and still rising when the run ended.

Frames arriving 25 ms or more after the previous one, out of 7800: master 14,
this branch 5.

So the branch does what it says, 1 forced collection instead of 10 to 25, and
fewer late frames. The cost on this workload: the collection that is left
(`LINUX_RSS_TRIGGER`, non-incremental, shrinking) is longer than a Big Hammer
pause, and the shell holds 22 to 40% more memory in the meantime.

I could not reproduce or look into the `Gjs::Closure::marshal` crash reported
above. The bench ran this branch for more than 30 minutes in total without a
crash.

### 2. An experiment: the forced collections in slices

Independent of the toggle-ref work, I tried running the forced full
collections (the Big Hammer on master, the RSS-triggered one on both)
incrementally: started with a budget, continued from a `G_PRIORITY_LOW` idle
source, no compacting, finished in one go if the next one comes due. About
100 lines, off unless `GJS_GC_SLICE_MS` is set.

Bench, same workload, 3 ms budget:

| libgjs | longest GC pause | late frames of 7800 | RSS at the end |
|---|---|---|---|
| master | 131, 148 ms | 14 | 289, 290 MB |
| master + slices | 5, 4 ms | 1 | 293, 299 MB |
| this branch | 434, 399 ms | 5 | 353, 360 MB |
| this branch + slices | 6, 5 ms | 2 | 359, 361 MB |

None of the late frames left falls on a GC slice.

Master as of today (c5ff3a8b), same workload on a busier machine: longest
pause 65, 95 ms and 19, 24 late frames; with slices 5, 5 ms and 6, 7.

My own session (GJS 1.90.0 with the patch, 23 extensions, desktop left alone,
a fresh login for each column, 120 s runs, two per cell where it says "a, b").
For every forced collection, the longest interval between two frame
dispatches while it runs; "control" is the same 5 seconds later, when no
collection runs:

| | original | 3 ms slices | 1 ms slices |
|---|---|---|---|
| power profile "performance": collections with a frame interval ≥ 25 ms | 4 of 10 (up to 36 ms) | 1 of 10, 1 of 10 (31, 28 ms) | 0 of 11, 0 of 12 |
| same, control | 0 of 9 | 0 of 10, 0 of 10 | 0 of 11, 0 of 12 |
| power profile "balanced": collections with a frame interval ≥ 25 ms | 11 of 11, 9 of 9 (median 55 ms, up to 69) | 2 of 11, 8 of 11 (up to 34 ms) | 4 of 11, 7 of 11 (up to 34 ms) |
| same, control | 1 of 10, 2 of 9 | 6 of 11, 7 of 11 | 6 of 11, 3 of 11 |
| longest GC slice | 68 ms | 3 ms | 3 ms (one sweeping slice of 10 ms before the runs) |
| GC work per collection (balanced / performance) | 25 to 43 ms, one of 60 / 15 ms | 21 to 31 ms / 14 to 15 ms | 18 to 30 ms / 15 to 17 ms |
| shell main thread on CPU (balanced / performance) | 21% / 7% | 22% / 7% | 22% / 7% |
| RSS | 374 MB | 347 MB | 339 MB |

The control row gave it away: one extension (Vitals) polls every 5 s, in
phase with the Big Hammer, and makes frames late on its own. The same
comparison with that extension disabled (22 extensions, 3 ms only):

| | original | 3 ms slices |
|---|---|---|
| "balanced": collections with a frame interval ≥ 25 ms | 12 of 12, 9 of 9 (median 58, 51 ms; up to 71) | 0 of 12, 0 of 10 (up to 20 ms) |
| same, control | 0 of 11, 1 of 8 | 0 of 11, 0 of 9 |
| "performance": collections with a frame interval ≥ 25 ms | 8 of 10, 4 of 11 (up to 40 ms) | 1 of 12, 1 of 12 (29, 28 ms) |
| same, control | 0 of 10, 0 of 10 | 0 of 11, 0 of 11 |
| frame intervals ≥ 25 ms in the whole run (balanced; performance) | 26, 12; 9, 7 | 9, 5; 1, 2 |

How I read it:

- on this desktop every unsliced Big Hammer costs a frame in "balanced" (the
  interval is 50 to 60 ms, so two or three frames), and about half of them
  with the CPU at full frequency;
- sliced, 2 collections of 46 still sit next to a late frame (28, 29 ms),
  none in "balanced";
- the first table, taken with the polling extension on, cannot show this:
  there the sliced "balanced" rows are no better than their control;
- 1 ms against 3 ms: 0 of 23 against 2 of 20 in "performance" in the first
  table, too few to tell apart; on the bench no difference (five workloads,
  same late frames, same number of collections completed, same memory);
  budgets up to 8 ms behave the same, at 12 ms frames are late again.

Before this comparison the patched library ran my session for 47 hours with
3 ms slices, without a crash.

**Where slicing stops working.** The first slice (root marking) and the start
of sweeping are not interruptible, and grow with the number of live GObject
wrappers. Actors kept alive in the headless shell, 3 ms budget:

| live actors with JS state | master, one go | master, sliced | this branch, sliced |
|---|---|---|---|
| 60 000 | 41 ms | 12 ms | 15 ms |
| 120 000 | 68 ms | 22 ms, then 12 ms | 30 ms, then 7 ms |

On GJS 1.90.0 with 60 000 actors the first slice is 28 to 31 ms, with a 1 ms
budget as well. So the pause is bounded by the number of rooted wrappers, not
by the budget. My desktop is far from that regime (root marking: 3 ms).

A side note on Sysprof: the "Garbage collection" mark goes from JSGC_BEGIN to
JSGC_END, so a sliced collection shows as one long mark, idle time included.
A small separate patch marks each slice instead.

### Limits

One laptop, one desktop configuration. Synthetic workload on the bench; an
idle desktop in the real session, one or two runs of 120 s per cell, and each
column is a different login. The bench was sometimes run while the machine was
in use; runs are only compared with runs taken in the same series.

The patches are in the repository with a test: one that applies to master
(c5ff3a8b today) and to 1.90.0, one for this branch. If slicing the forced collections is something
you would consider, with or without this branch, I can open a merge request;
if not, I hope the numbers in section 1 are useful on their own.

LLM disclosure: the bench, the patches and this comment were written with an
LLM (Claude), which also ran the measurements. The figures are the tools'
output; I have read and checked them.
