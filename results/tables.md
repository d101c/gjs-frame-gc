# All runs

Columns are explained in `tools/report.py`. `g-`: normal load, 120 s. `b-`: main loop held 14 ms out of 16. `s-`: main loop never idle. `x-`: 123 MB heap, 1 ms slices, main loop held 15 ms out of 16. `long-`: 300 s. `base-`/`slice3-`: GJS 1.90.0, 50 widgets/s, live heap 7, 53 and 123 MB.

Names: `master` 149411d4; `mfinal` master + patch 0001; `mguard`, `v1`, `master-slice` earlier versions of the patch (with compaction); `tog` !1137 at b106f61a; `tfinal` !1137 + patch 0002; `tguard` earlier version; `tguard5`, `tguard2` with the RSS growth threshold at 5% and 2%.

```
run                 longest >frame full GCs  gc ms/s  rss end  rss max  growth
g-master-r1          131 ms     10       10      6.3      289      291      +1
g-master-r2          148 ms     12       12      8.4      290      292      -0
g-mfinal-r1            5 ms      0       12      4.4      293      293      +4
g-mfinal-r2            4 ms      0       11      3.6      299      300      +3
g-mguard-r1           43 ms      1       11      5.5      294      298      -1
g-mguard-r2            5 ms      0       12      5.4      298      301      +1
g-tfinal-r1            6 ms      0        1      1.0      359      361     +55
g-tfinal-r2            5 ms      0        1      0.8      361      364     +56
g-tguard2-r1           5 ms      0        3      1.6      309      310     +17
g-tguard2-r2           5 ms      0        3      1.6      313      314     +17
g-tguard5-r1           6 ms      0        3      4.5      322      330     +26
g-tguard5-r2           5 ms      0        3      2.1      322      331     +27
g-tguard-r1           10 ms      0        1      3.1      357      360     +57
g-tguard-r2           10 ms      0        1      2.9      355      357     +57
g-tog-r1             434 ms      1        1      3.6      353      356     +59
g-tog-r2             399 ms      1        1      3.4      360      363     +62
b-master-r1           63 ms     12       12      5.2      294      296      +1
b-master-r2           88 ms     11       11      5.1      295      299      -1
b-mguard-r1           41 ms      1       10      4.3      293      297      -1
b-mguard-r2           42 ms      1       12      5.2      289      292      -1
b-v1-r1               41 ms      1       12      4.8      290      293      -2
b-v1-r2               41 ms      1       11      4.7      294      298      -1
s-master-r1            0 ms      0        0      0.0      382      392     +77
s-master-r2            0 ms      0        0      0.0      387      398     +75
s-mguard-r1           24 ms      1        1      0.2      380      391     +64
s-mguard-r2            0 ms      0        0      0.0      379      390     +76
s-tguard5-r1          19 ms      1        1      0.2      380      391     +58
s-tguard5-r2           0 ms      0        0      0.0      382      392     +75
s-v1-r1                0 ms      0        0      0.0      381      392     +76
s-v1-r2                0 ms      0        0      0.0      380      390     +74
x-mslice               9 ms      0        7      7.1      387      387      +7
x-v1                  12 ms      0        8      7.1      383      384      +2
long-master          130 ms     25       25      6.2      299      299     +12
long-master-slice     50 ms      1       24      5.6      298      299      +6
long-tog             190 ms      1        1      0.6      420      431    +126
long-tog-slice         7 ms      0        1      0.8      423      434    +127

run             cycles  longest pause  median pause  cycle length slices/cycle  GC stalls>=8ms  heap MB
base-0-r1            7          32 ms         13 ms         13 ms            1 6 (worst  30.1 ms)        7
base-0-r2            5          58 ms         39 ms         39 ms            1 8 (worst  67.1 ms)        7
base-100-r1          7          74 ms         52 ms         52 ms            1 6 (worst  74.5 ms)       53
base-100-r2          7         137 ms         72 ms         72 ms            1 6 (worst 139.6 ms)       53
base-250-r1          7         283 ms        223 ms        223 ms            1 8 (worst 285.3 ms)      123
base-250-r2          7         125 ms        117 ms        117 ms            1 6 (worst 127.9 ms)      123
slice3-0-r1          7           7 ms          3 ms         15 ms           25 0 (worst   0.0 ms)        7
slice3-0-r2          6          13 ms          3 ms         17 ms           24 0 (worst   0.0 ms)        7
slice3-100-r1        7           3 ms          3 ms         70 ms          336 0 (worst   0.0 ms)       53
slice3-100-r2        7           4 ms          3 ms         67 ms          388 0 (worst   0.0 ms)       53
slice3-250-r1        7           7 ms          3 ms        177 ms          787 7 (worst 212.8 ms)      123
slice3-250-r2        7           3 ms          3 ms        109 ms          856 0 (worst   0.0 ms)      123
```

## 13 Dec: live GObject wrappers, and a real desktop in a VM

`w-*`: CHURN_GOBJECTS actors kept alive (number in the name), 100 widgets/s, 20 MB heap. `base`/`slice`: GJS 1.90.0; `master`/`mslice`: master; `texp-*`: !1137 with a 1% RSS threshold, in one go (`full`) or sliced. `vm-*`: GNOME Shell 51 desktop session in a VM, 17 extensions, scripted user activity, 300 s.

```
run                 longest >frame full GCs  gc ms/s  rss end  rss max  growth
w-base-0              29 ms      3        6      1.6      242      246      -1
w-slice-0              3 ms      0        7      1.5      246      250      -2
w-base-20000          36 ms      9        9      2.5      344      348      -3
w-slice-20000         11 ms      0        9      3.2      344      352      -6
w-base-60000          85 ms      7        7      7.2      520      520      +1
w-slice-60000         28 ms      2        7      5.0      522      525      -2
w-base-120000        128 ms      7        7      9.3      792      796      -4
w-slice-120000        25 ms      7        7      5.9      796      797      -1
w-master-60000        41 ms      7        7      3.9      518      521      -3
w-mslice-60000        12 ms      0        7      3.6      520      525      -2
w-master-120000       68 ms      7        7      6.2      795      801      -4
w-mslice-120000       22 ms      7        7      6.0      795      796      -1
w-texp-full-60000    156 ms      3        3      3.2      530      532     +11
w-texp-slice-60000    15 ms      0        1      1.3      573      575     +45
w-texp-full-120000   126 ms      2        2      2.3      809      810     +10
w-texp-slice-120000    30 ms      1        1      1.8      851      859     +47
vm-orig               48 ms     34       34      3.7      444      454     +27
vm-slice3             25 ms      2       33      3.7      444      454     +23
```

Heavier VM desktop (12 terminal and 6 Files windows kept open):

```
run                 longest >frame full GCs  gc ms/s  rss end  rss max  growth
vm-heavy-orig        121 ms     36       36      3.8      581      583     +29
vm-heavy-slice3        8 ms      0       36      3.2      565      580     +13
```

Real session (duchesse, 24 extensions, 10 min of ordinary use, patched GJS 1.90.0 with 3 ms slices):

```
run                 longest >frame full GCs  gc ms/s  rss end  rss max  growth
real-slice3           41 ms     12       49      2.3      329      332      -2
real-slice3    p99  2.27 ms | GC stalls  0 (worst   0.0 ms) | other stalls 36 (worst  79.1 ms)
```

## Frame pacing (13 Dec 2026)

Headless shell with one actor repainted on every frame (`CHURN_ANIMATE=1`), so
the frame clock runs at 60 Hz. 400 labels/s, 30 MB of JS heap, 130 s, 7800
frames per run. A late frame is an interval of 25 ms or more between two
frames, timed in the shell before each redraw; `capture.syscap` is the shell's
own Sysprof trace of the same run (`tools/shell-trace.py`, `tools/frames.py`).

Every run, stock included, has one interval of 80 to 100 ms about 4.5 s after
the measuring tools start, with no GC slice and no long mark in the trace, and
sometimes one or two late frames in the first seconds of the shell. They are
counted below.

```
run               frames  late  longest  late intervals (ms)
f2-190              7800    15  100.6 ms  53 36 101 54 46 51 48 33 48 42 44 31 35 41 52
f2-190-slice        7800     3   86.0 ms  28 28 86
f2-master           7800    14   96.6 ms  55 42 97 39 46 48 32 34 49 34 34 47 33 33
f2-master-slice     7800     1   90.0 ms  90
f3-1137             7800     5  154.1 ms  66 31 154 25 102
f3-1137-slice       7800     2   94.1 ms  29 94
f-190               7800    14   95.0 ms  56 95 37 39 50 48 34 46 50 54 43 43 54 45
f-190-slice         7800     1   95.3 ms  95
o-master            4200     7   89.3 ms  50 89 34 73 57 40 46
o-190               4200     8   83.8 ms  62 84 35 63 39 49 50 49
o-master2           4200     9   88.5 ms  29 54 88 37 63 57 40 47 50
run                 longest >frame full GCs  gc ms/s  rss end  rss max  growth
f2-190                49 ms     12       12      3.3      267      267      +4
f2-190-slice           4 ms      0       10      2.3      268      269      +2
f2-master             34 ms     12       12      3.0      269      271      +2
f2-master-slice        5 ms      0       10      2.3      269      271      +1
f3-1137               98 ms      1        1      0.8      314      316     +47
f3-1137-slice          5 ms      0        1      0.6      322      324     +46
f-190                 38 ms     12       12      3.2      267      271      -2
f-190-slice            4 ms      0       12      2.8      267      270      +1
o-master              68 ms      5        5      3.3      269      273      -2
o-190                 45 ms      6        6      3.5      268      271      -1
o-master2             54 ms      6        6      3.7      265      270      -2
```

`o-*` are 60 s runs. The first series of master and !1137 runs (`f-master*`,
`f-1137*`, `f2-1137*`) had bursts of main-loop stalls unrelated to GC (several
hundred "other" stalls of 9 to 14 ms in `tools/attribute.py`, machine in use)
and are left out. `f3-1137` had such a burst too (277 stalls); none of its five
late frames can then be told apart from it except the 154 ms one, which is the
RSS-triggered collection.

Slice budget, master + patch, 100 s (6000 frames), and two
heavier workloads (200 MB ballast; main loop held 8 ms out of every 16):

```
run               frames  late  longest  late intervals (ms)
b-ms1               6000     2   89.8 ms  27 90
b-ms5               6000     2   84.3 ms  30 84
b-ms8               6000     1   84.4 ms  84
b-ms12              6000     6   82.6 ms  27 25 83 30 27 28
b-big               6000    10   94.9 ms  85 95 78 79 81 85 85 81 90 75
b-big-ms3           6000     3   92.6 ms  32 26 93
b-busy              6000    49   88.7 ms  27 26 37 26 34 26 25 25 67 25 25 25 26 25 89 46 25 26 25 25 26 25 47 27 26 25 26 56 26 26 25 45 26 26 45 25 
b-busy-ms3          6000    30  104.5 ms  25 37 27 104 26 31 26 27 26 25 25 25 26 26 27 26 25 26 25 25 26 25 26 26 26 26 25 25 25 27
run                 longest >frame full GCs  gc ms/s  rss end  rss max  growth
b-ms1                  2 ms      0        5      1.5      275      282      +3
b-ms5                  5 ms      0        8      2.5      270      273      -1
b-ms8                  9 ms      0        9      2.9      270      274      -1
b-ms12                12 ms      0        8      2.5      269      272      +0
b-big                 78 ms      8        8      6.4      352      355      +1
b-big-ms3              4 ms      0        8      5.6      360      361      +2
b-busy                73 ms      9        9      3.8      268      272      -2
b-busy-ms3             5 ms      0        9      2.9      269      272      +1
```

With a 12 ms budget the late frames at 10.8, 40.8, 60.8 and 80.8 s each fall
on a collection (two slices of 12 ms back to back). From 1 to 8 ms no late
frame falls on a slice. With 1 ms a cycle takes longer and fewer collections
complete (5 in 90 s against 8 or 9).

Sysprof: GJS marks a collection from JSGC_BEGIN to JSGC_END. With the test
`tests/sliced-hammer.js` under `GJS_ENABLE_PROFILER=1` and 3 ms slices, the
capture shows one "Garbage collection" mark of 9.2 ms for 1.4 ms of work in
10 slices; with `patches/0003` it shows 10 marks, the longest 1.4 ms.

## Slice budget again: 1 ms against 3 ms (16 December)

`bench/matrix-budget.sh`: the session's own build (GJS 1.90.0 + patch), runs
interleaved. The machine was in use (about 1450 unrelated main-loop stalls of
8 to 10 ms per run in `tools/attribute.py`), so the late-frame counts are
higher than on 13 December and only comparable within this table.

```
run               frames  late  longest  late intervals (ms)
k-big-ms1           7800    13  133.9 ms  27 26 26 134 43 28 37 27 26 26 28 29 26
k-big-ms3           7800     9  115.5 ms  116 35 42 26 26 27 26 30 27
k-busy-ms1          7800    57   95.8 ms  39 30 27 26 27 26 27 26 26 27 96 33 27 27 26 26 26 26 26 26 26 26 30
k-busy-ms3          7800    47  100.9 ms  25 25 38 27 26 30 27 27 28 101 27 25 26 26 27 27 26 25 27 38 30 26 2
k-normal1-ms1       7800    18  134.2 ms  30 27 134 26 26 29 25 25 25 26 48 25 26 43 27 26 34 37
k-normal1-ms3       7800     9  135.3 ms  43 27 135 27 26 31 38 25 33
k-normal2-ms1       7800    11  123.0 ms  123 26 25 25 32 25 26 26 28 25 31
k-normal2-ms3       7800    15  132.6 ms  28 26 25 133 25 25 30 26 27 26 25 27 41 26 34
k-wrap-ms1          6600    17  143.4 ms  143 30 43 29 121 42 37 30 34 41 28 43 44 46 41 44 25
k-wrap-ms3          6600    14  155.3 ms  155 26 32 125 30 28 34 29 39 43 40 45 33 46
run                 longest >frame full GCs  gc ms/s  rss end  rss max  growth
k-big-ms1              2 ms      0       11      7.5      362      363      +5
k-big-ms3              4 ms      0       12      8.6      358      360      +1
k-busy-ms1             2 ms      0       12      2.9      269      272      +2
k-busy-ms3             5 ms      0       12      3.2      267      269      +2
k-normal1-ms1          3 ms      0       11      4.3      270      273      +0
k-normal1-ms3          4 ms      0       12      5.1      263      267      -1
k-normal2-ms1          3 ms      0       12      4.7      268      268      +3
k-normal2-ms3          5 ms      0       12      5.0      269      271      +2
k-wrap-ms1            31 ms     10       10      7.5      521      523      +1
k-wrap-ms3            30 ms      9       10      7.2      520      521      -1
```

No fewer late frames with 1 ms; as many collections complete; the longest
slice goes from 4-5 ms to 2-3 ms. With 60 000 live actors (`k-wrap`) the
uninterruptible first slice is 30 ms with either budget.

Real session, desktop left alone, 2 x 120 s per power profile
(`real-session/compare.sh`, raw output in `results/real-session-compare/`):

```
                         original   3 ms      1 ms
late frames, balanced    23, 18     11, 27    14, 11
  of which on a GC       9, 8       0, 0      0, 0
late frames, performance 12         1, 1      1, 1
slices per collection    1          21        42
collection, start to end 23 ms      27 ms     27 ms
longest slice            46 ms      3 ms      3 ms
```
