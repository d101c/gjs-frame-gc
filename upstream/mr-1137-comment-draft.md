<!-- DRAFT, not posted. For https://gitlab.gnome.org/GNOME/gjs/-/merge_requests/1137 -->
<!-- Before posting: make the repository public and put its URL in place of <REPO URL>. -->

Performance numbers for this branch, since the description says it still needs
performance testing.

**Setup.** GNOME Shell 51.0, mozjs 140, Intel i7-8565U, with a `libgjs` built
from the tree under test and `JS_GC_PROFILE=0` logging every major GC slice.
Two kinds of run:

- a headless shell with its own D-Bus session and one synthetic extension
  (creates and destroys `St.Label`s, keeps a JS heap and a number of actors
  alive);
- a full desktop session in a VM, 17 extensions, a script driving it like a
  user (overview, launching apps by search, switching and closing windows).

Bench, raw logs and charts: <REPO URL>

### 1. This branch against master

Headless, 400 labels per second, 53 MB of live JS heap, 120 s, two runs each:

| libgjs | longest GC pause | full collections | RSS at the end |
|---|---|---|---|
| master (149411d4) | 131, 148 ms | 10, 12 | 289, 290 MB |
| this branch (b106f61a) | 434, 399 ms | 1, 1 | 353, 360 MB |

Over 300 s: master 130 ms, 25 collections, 299 MB; this branch 190 ms,
1 collection, 420 MB and still rising.

On this workload the branch does what it says: 1 forced collection instead of
10 to 25. The cost is that the collection left (`LINUX_RSS_TRIGGER`,
non-incremental, shrinking) is longer than a Big Hammer pause, and the shell
holds 22 to 40% more memory in the meantime. Lowering the RSS growth threshold
from 25% to 5% and 2% (an experiment, with the sliced collection of section 2)
brought the extra memory down to 11% and 7%.

### 2. Running the forced collections in slices

Something I tried on top, in case it is useful. The forced full collections
(the Big Hammer on master, the RSS-triggered one on both) are started
incrementally and continued from a `G_PRIORITY_LOW` idle source with a 3 ms
budget, without compacting. About 100 lines, opt-in through an environment
variable; patches for master and for this branch are in the repository.

Headless, same workload as above:

| libgjs | longest GC pause | full collections | RSS at the end |
|---|---|---|---|
| master + slices | 5, 4 ms | 12, 11 | 293, 299 MB |
| this branch + slices | 6, 5 ms | 1, 1 | 359, 361 MB |

Desktop session in the VM, GJS 1.90.0, 300 s each:

| | stock | 3 ms slices |
|---|---|---|
| desktop: longest pause per forced collection | 18 to 48 ms (33 collections) | 3 to 5 ms, one collection at 25 ms |
| desktop with 18 windows open | 17 to 121 ms (36 collections) | 3 to 8 ms |
| RSS at the end | 444 MB, 581 MB | 444 MB, 565 MB |

Frames: the headless bench again, with one actor repainted on every frame so
the frame clock runs at 60 Hz, 130 s (7800 frames). Frames arriving 25 ms or
more after the previous one, timed before each redraw and checked against the
shell's Sysprof trace (`org.gnome.Sysprof3.Profiler`):

| libgjs | late frames, stock | late frames, 3 ms slices |
|---|---|---|
| GJS 1.90.0 | 14, 15 | 1, 3 |
| master | 14 | 1 |
| this branch | 5 | 2 |

Stock: one late frame per forced collection. Sliced: none of the remaining
ones falls on a GC slice (start-up, and one interval of about 90 ms a few
seconds after the measuring tools start, in every run including stock).
Budgets of 1 to 8 ms behave the same; at 12 ms frames start to be late again.

One thing I ran into with Sysprof: the "Garbage collection" mark goes from
JSGC_BEGIN to JSGC_END, so a sliced collection shows as one long mark, idle
time included. A third small patch in the repository marks each slice instead.

**Where it stops working.** The first slice (root marking) and the start of
sweeping are not interruptible, and both grow with the number of live GObject
wrappers. With actors kept alive in the headless shell, 3 ms budget:

| live actors with JS state | master, one go | master, sliced | this branch, sliced |
|---|---|---|---|
| 20 000 (GJS 1.90.0) | 36 ms | 11 ms | not measured |
| 60 000 | 41 ms | 12 ms | 15 ms |
| 120 000 | 68 ms | 22 ms, then 12 ms | 30 ms, then 7 ms |

So slicing bounds the pause by the number of rooted wrappers, not by the
budget. On this branch the bound is the same or slightly higher (one cycle
measured per cell, so the difference between the last two columns is not
significant). The VM desktops above stay well below that regime: their
root-marking slice has a median of 3 ms.

### 3. On a real session

My own session (GNOME Shell 51.0, GJS 1.90.0 with the patch, 24 extensions,
ordinary use for 10 minutes, `JS_GC_PROFILE` in the journal and a probe timing
a D-Bus call answered on the main loop):

- from one minute after login on: 44 forced collections, 43 slices each on
  average, 15 ms of work per collection; longest slice 3 ms in 43 of them,
  5 ms in the other;
- in the first minute, while the session was still starting, two forced
  collections had slices of 8 to 41 ms, interruptible marking slices
  included; the budget is wall-clock time and the machine was saturated;
- after that first minute, no main-loop stall of 8 ms or more coincided with
  a GC slice;
- resident memory flat (331 to 329 MB).

The evening before, the stock library in the same setup (another session,
probe only, 5 minutes) showed a stall of 15 to 24 ms every 10 to 12 seconds.
I have not yet run the stock behaviour with the profile in the same session.

### Limits

One laptop; synthetic workloads or a scripted VM desktop without GPU
acceleration; two runs per configuration at most. The Sysprof captures hold Mutter's frame marks only (the shell
does not start GJS's profiler over D-Bus); the GC timings are the engine's own log.

I could not reproduce or look into the `Gjs::Closure::marshal` crash reported
above. The bench ran this branch for more than 30 minutes in total without a crash.

LLM disclosure: the bench, the patches and this comment were written with an
LLM (Claude), which also ran the measurements. The figures are the tools'
output; I have read and checked them.
