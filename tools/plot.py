#!/usr/bin/env python3
"""Charts from bench runs.

  plot.py cross OUT.png  label=out/run-dir ...   longest pause + pauses over a frame + memory over time
  plot.py late  OUT.png  "GJS 1.90.0"=out/stock,out/sliced ...   late frames, stock against sliced (CHURN_ANIMATE runs)
  plot.py scale OUT.png  before=out/a,out/b,...  after=out/c,out/d,...   pause against live heap

Pauses come from the engine's own log (JS_GC_PROFILE lines in shell.log): one
"pause" is one major GC slice, the time the main loop is held in one go.
Shutdown collections are left out; the bench starts measuring once start-up has settled.
"""
import sys, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

INK, MUTED, GRID, SURFACE = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"]      # fixed order, never cycled
FRAME_MS = 1000 / 60

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": INK,
                     "axes.edgecolor": GRID, "axes.labelcolor": MUTED, "xtick.color": MUTED,
                     "ytick.color": MUTED, "figure.facecolor": SURFACE, "axes.facecolor": SURFACE,
                     "axes.spines.top": False, "axes.spines.right": False})


def slices(run):
    """[(shell time s, pause ms, JS heap kB)] for every major GC slice of the steady state."""
    out = []
    for l in open(os.path.join(run, "shell.log"), errors="replace"):
        if not l.startswith("MajorGC:") or "Timestamp" in l or "TOTALS" in l:
            continue
        f = l.split()
        if f[4] in ("COMPONENT_UTILS", "DESTROY_RUNTIME") or float(f[3]) < 15:
            continue
        nums = [int(t) for t in f[8:] if t.isdigit()]
        out.append((float(f[3]), nums[-9], nums[0]))
    return out


def rss(run):
    rows = [l.split() for l in open(os.path.join(run, "rss.log")) if l.strip()]
    t0 = float(rows[0][0])
    return [float(r[0]) - t0 for r in rows], [float(r[1]) / 1024 for r in rows]


def bars(ax, labels, values, title, unit, ref=None):
    y = range(len(labels))[::-1]
    ax.barh(list(y), values, height=0.5, color=SERIES[:len(labels)])
    top = max(max(values), ref or 0) * 1.25 or 1
    for yi, v in zip(y, values):
        ax.text(max(v, ref + top * 0.01 if ref and v < ref else v) + top * 0.015, yi, f"{v:g} {unit}", va="center", color=INK, fontsize=10)
    if ref:
        ax.axvline(ref, color=MUTED, lw=1, ls=(0, (4, 3)))
        ax.text(ref, len(labels) - 0.45, " one frame at 60 Hz", color=MUTED, fontsize=8.5, va="bottom")
        ax.set_ylim(-0.6, len(labels) - 0.4)
    ax.set_yticks(list(y), labels)
    ax.set_xlim(0, top)
    ax.set_title(title, loc="left", fontsize=11, color=INK, pad=14)
    ax.tick_params(length=0)
    ax.xaxis.grid(True, color=GRID, lw=0.8); ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False)


def cross(out, pairs):
    labels = [p.split("=", 1)[0] for p in pairs]
    runs = [p.split("=", 1)[1] for p in pairs]
    data = [slices(r) for r in runs]
    fig = plt.figure(figsize=(10, 9.2))
    gs = fig.add_gridspec(3, 1, height_ratios=[1, 1, 1.5], hspace=0.62)
    bars(fig.add_subplot(gs[0]), labels, [max((p for _, p, _ in d), default=0) for d in data],
         "Longest time one garbage collection step holds the compositor's main loop", "ms", FRAME_MS)
    bars(fig.add_subplot(gs[1]), labels, [sum(1 for _, p, _ in d if p > FRAME_MS) for d in data],
         "Collection steps longer than one frame, over the run", "")
    ax = fig.add_subplot(gs[2])
    for i, (lab, r) in enumerate(zip(labels, runs)):
        t, m = rss(r)
        ax.plot(t, m, color=SERIES[i], lw=2, label=lab)
    ax.set_title("Resident memory of gnome-shell over the run", loc="left", fontsize=11, color=INK, pad=30)
    ax.set_xlabel("seconds"); ax.set_ylabel("MB")
    ax.yaxis.grid(True, color=GRID, lw=0.8); ax.set_axisbelow(True); ax.tick_params(length=0)
    ax.set_xlim(0, max(max(rss(r)[0]) for r in runs))
    ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(0, 1.0), fontsize=9, ncols=len(labels), borderaxespad=0)
    fig.savefig(out, dpi=160, bbox_inches="tight")


def scale(out, groups):
    fig, ax = plt.subplots(figsize=(8, 4.6))
    for i, g in enumerate(groups):
        lab, runs = g.split("=", 1)
        pts = {}
        for r in runs.split(","):
            d = slices(r)
            if d:
                pts.setdefault(round(max(h for _, _, h in d) / 1024), []).append(max(p for _, p, _ in d))
        xs = sorted(pts); ys = [sum(pts[x]) / len(pts[x]) for x in xs]
        ax.plot(xs, ys, color=SERIES[i], lw=2, marker="o", ms=8, markeredgecolor=SURFACE, markeredgewidth=2, label=lab)
        for x in xs:
            for v in pts[x]:
                ax.plot([x], [v], color=SERIES[i], marker="o", ms=4, alpha=0.45, lw=0)
        ax.text(xs[-1] + 3, ys[-1], f"{lab}\n{ys[-1]:.0f} ms", color=INK, fontsize=9, va="center")
    ax.axhline(FRAME_MS, color=MUTED, lw=1, ls=(0, (4, 3)))
    ax.text(0, FRAME_MS, "one frame at 60 Hz ", color=MUTED, fontsize=8.5, va="bottom")
    ax.set_title("Longest garbage collection pause against live JavaScript heap", loc="left", fontsize=11, color=INK, pad=14)
    ax.set_xlabel("live JS heap (MB)"); ax.set_ylabel("ms")
    ax.set_xlim(0, ax.get_xlim()[1] * 1.25); ax.set_ylim(0)
    ax.yaxis.grid(True, color=GRID, lw=0.8); ax.set_axisbelow(True); ax.tick_params(length=0)
    ax.legend(frameon=False, loc="upper left", fontsize=9)
    fig.savefig(out, dpi=160, bbox_inches="tight")


def late(out, groups):
    """Frames that came 25 ms or more after the previous one, per version: stock and sliced."""
    import re
    def count(run):
        n = 0
        for l in open(os.path.join(run, "shell.log"), errors="replace"):
            m = re.search(r"\[frames\] \d+ \S+(.*)", l)
            if m:
                n += len(m.group(1).split())
        return n
    names = [g.split("=", 1)[0] for g in groups]
    vals = [[count(r) for r in g.split("=", 1)[1].split(",")] for g in groups]
    fig, ax = plt.subplots(figsize=(8, 0.9 + 1.0 * len(names)))
    for i, v in enumerate(vals):
        y = len(names) - 1 - i
        for k, (x, lab) in enumerate(zip(v, ("stock", "3 ms slices"))):
            yy = y + 0.17 - 0.34 * k
            ax.barh(yy, x, height=0.3, color=SERIES[k], label=lab if i == 0 else None)
            ax.text(x + 0.25, yy, f"{x}", va="center", color=INK, fontsize=10)
    ax.set_yticks(range(len(names)), names[::-1])
    ax.set_xlim(0, max(max(v) for v in vals) * 1.15)
    ax.set_title("Late frames in 130 s of a 60 Hz animation (7800 frames)", loc="left", fontsize=11, color=INK, pad=28)
    ax.tick_params(length=0); ax.xaxis.grid(True, color=GRID, lw=0.8); ax.set_axisbelow(True)
    ax.spines["left"].set_visible(False)
    ax.legend(frameon=False, loc="lower left", bbox_to_anchor=(0, 1.0), fontsize=9, ncols=2, borderaxespad=0)
    fig.savefig(out, dpi=160, bbox_inches="tight")


if __name__ == "__main__":
    {"cross": cross, "scale": scale, "late": late}[sys.argv[1]](sys.argv[2], sys.argv[3:])
