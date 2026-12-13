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
