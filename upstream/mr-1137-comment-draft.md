<!-- DRAFT, not posted. For https://gitlab.gnome.org/GNOME/gjs/-/merge_requests/1137 -->

Performance numbers for this branch, since the description says it still needs
performance testing.

**Setup.** A headless GNOME Shell 51.0 (mozjs 140, Intel i7-8565U) with its own
D-Bus session, loading a `libgjs` built from the tree under test. One extension
creates and destroys 400 `St.Label` per second and keeps 53 MB of JS objects
alive. `JS_GC_PROFILE=0` logs every major GC slice; resident memory is sampled
once per second. 120 s per run, two runs each. Bench, raw logs and charts:
<REPO URL>

| libgjs | longest GC pause | full collections | RSS at the end |
|---|---|---|---|
| master (149411d4) | 131, 148 ms | 10, 12 | 289, 290 MB |
| this branch (b106f61a) | 434, 399 ms | 1, 1 | 353, 360 MB |

Over 300 s: master 130 ms, 25 collections, 299 MB; this branch 190 ms,
1 collection, 420 MB and still rising.

So on this workload the branch does what it says, 1 forced collection instead
of 10 to 25. The cost is that the one collection left
(`LINUX_RSS_TRIGGER`, non-incremental, shrinking) is longer than a Big Hammer
pause, and the shell holds 22 to 40% more memory in the meantime.

Two things I tried on top of the branch, in case they are useful:

1. Running that collection incrementally from a `G_PRIORITY_LOW` idle source
   with a 3 ms budget: longest pause 6 and 5 ms, same memory (359, 361 MB).
   The same change on master, applied to the Big Hammer too: 5 and 4 ms,
   293 and 299 MB, 12 and 11 collections. About 100 lines, opt-in through an
   environment variable; patches are in the repository above.
2. Lowering the RSS growth threshold from 25% to 5% and 2%, with the sliced
   collection: 322 MB and 309–313 MB at the end, 3 collections, pauses of
   5–6 ms.

Limits of all this: one laptop, one synthetic workload, two runs per
configuration, no real session with extensions. I did not capture Sysprof
counters; I can if that is more useful than the engine's own log.

I could not reproduce or look into the `Gjs::Closure::marshal` crash reported
above; the bench ran this branch for about 15 minutes in total without a crash.

LLM disclosure: the bench, the patches and this comment were written with an
LLM (Claude), which also ran the measurements. The figures are the tools'
output; I have read and checked them.
