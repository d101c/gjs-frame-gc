#!/usr/bin/env python3
"""Marks of a Sysprof capture, without libsysprof.

  syscap.py names CAPTURE            every (group, name): count, total and longest duration
  syscap.py marks CAPTURE [SUBSTR]   time_s duration_ms group | name | message, for names containing SUBSTR
"""
import struct, sys, collections


def marks(path):
    """Yield (time ns, duration ns, pid, group, name, message)."""
    d = open(path, "rb").read()
    off = 256
    while off + 24 <= len(d):
        ln, cpu, pid, t, typ = struct.unpack_from("<HhiqB", d, off)
        if ln < 24:
            break
        if typ == 10:
            dur, = struct.unpack_from("<q", d, off + 24)
            s = lambda b: b.split(b"\0", 1)[0].decode(errors="replace")
            yield t, dur, pid, s(d[off + 32:off + 56]), s(d[off + 56:off + 96]), s(d[off + 96:off + ln])
        off += (ln + 7) & ~7


if __name__ == "__main__":
    mode, path = sys.argv[1], sys.argv[2]
    ms = list(marks(path))
    if mode == "names":
        by = collections.defaultdict(list)
        for t, dur, pid, g, n, m in ms:
            by[(g, n)].append(dur / 1e6)
        for (g, n), v in sorted(by.items(), key=lambda kv: -sum(kv[1])):
            print(f"{len(v):7d} {sum(v):10.1f} ms total {max(v):8.2f} ms max  {g} | {n}")
    else:
        sub = sys.argv[3] if len(sys.argv) > 3 else ""
        t0 = min(t for t, *_ in ms)
        for t, dur, pid, g, n, m in sorted(ms):
            if sub in n:
                print(f"{(t - t0) / 1e9:9.3f} {dur / 1e6:8.2f} {g} | {n} | {m}")
