#!/usr/bin/env python3
"""JS samples of a GJS profiler capture (GJS_ENABLE_PROFILER=1).

  jsprof.py CAPTURE              bursts of main-loop work of 15 ms or more, with who ran
  jsprof.py CAPTURE top          time per extension / shell module over the capture
"""
import struct, sys, collections, re

def load(path):
    d = open(path, "rb").read(); off = 256; names = {}; samples = []
    while off + 24 <= len(d):
        ln, cpu, pid, t, typ = struct.unpack_from("<HhiqB", d, off)
        if ln < 24 or off + ln > len(d): break
        if typ == 2:
            n, = struct.unpack_from("<H", d, off + 24)
            if off + 40 + 8 * n > len(d): break       # capture still being written
            samples.append((t, struct.unpack_from(f"<{n}Q", d, off + 40)))
        elif typ == 7:
            n, = struct.unpack_from("<I", d, off + 24); p = off + 28
            for _ in range(n):
                a, = struct.unpack_from("<Q", d, p); e = d.index(b"\0", p + 8)
                names[a] = d[p + 8:e].decode(errors="replace"); p = e + 1
        off += (ln + 7) & ~7
    return samples, names

def owner(stack):
    for f in stack:            # leaf first
        m = re.search(r"extensions/([^/]+)/", f)
        if m: return m.group(1)
    for f in stack:
        m = re.search(r"resource:///org/gnome/(shell/[a-zA-Z]+/[a-zA-Z_]+|gjs/[a-zA-Z/_]+)", f)
        if m: return m.group(1)
    return stack[0][:40] if stack else "?"

if __name__ == "__main__":
    samples, names = load(sys.argv[1])
    def clean(addrs):
        out = []
        for a in addrs:                      # leaf first; stop at the main loop
            f = names.get(a, "?")
            if "run_main_loop" in f or "ui/init.js:9:" in f: break
            if f not in ("?", "js::RunScript"): out.append(f)
        return out
    st = [(t, clean(addrs)) for t, addrs in samples]
    if len(sys.argv) > 2 and sys.argv[2] == "raw":
        for t, s in st[:int(sys.argv[3])]: print(t, s[:6])
        sys.exit()
    idle = lambda s: not s
    t0 = st[0][0]
    print(f"{len(st)} samples over {(st[-1][0] - t0) / 1e9:.0f} s; {sum(1 for _, s in st if not idle(s))} with JS/GC on the stack")
    if len(sys.argv) > 2 and sys.argv[2] == "top":
        c = collections.Counter(owner(s) for _, s in st if not idle(s))
        for k, v in c.most_common(25): print(f"{v:7d} ms  {k}")
        sys.exit()
    # bursts: consecutive busy samples (gaps under 3 ms)
    bursts = []; cur = []
    for t, s in st:
        if idle(s):
            continue
        if cur and t - cur[-1][0] > 3e6:
            bursts.append(cur); cur = []
        cur.append((t, s))
    if cur: bursts.append(cur)
    big = [b for b in bursts if b[-1][0] - b[0][0] >= 15e6]
    print(f"{len(big)} bursts of 15 ms or more")
    for b in big:
        own = collections.Counter(owner(s) for _, s in b); leaf = collections.Counter(s[0][:70] for _, s in b)
        print(f"+{(b[0][0] - t0) / 1e9:7.2f}s {(b[-1][0] - b[0][0]) / 1e6:5.0f} ms  " + ", ".join(f"{k} {v}" for k, v in own.most_common(3)))
        for k, v in leaf.most_common(3): print(f"            {v:3d}  {k}")
