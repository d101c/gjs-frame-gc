#!/usr/bin/env python3
"""GC slices of the real session, from the journal (needs enable.sh ... profile).

  journal-gc.py [MINUTES]   default 15: the last MINUTES of the running gnome-shell

Prints, per reason, how many slices, the longest and those over one frame, then
every slice of 8 ms or more with its phases.
"""
import subprocess, sys, collections
mins = sys.argv[1] if len(sys.argv) > 1 else "15"
out = subprocess.run(["journalctl", "--user", "-u", "org.gnome.Shell@*.service", "--since", f"-{mins}min", "--no-pager", "-o", "cat"],
                     capture_output=True, text=True).stdout
rows = []
for l in out.splitlines():
    if not l.startswith("MajorGC:") or "Timestamp" in l or "TOTALS" in l: continue
    f = l.split(); nums = [int(t) for t in f[8:] if t.isdigit()]
    if len(nums) < 14: continue
    budget = nums[5] if len(nums) == 15 else None
    rows.append(dict(t=float(f[3]), reason=f[4], states=f"{f[5]}->{f[7]}", budget=budget, total=nums[-9],
                     prep=nums[-5], mark=nums[-4], sweep=nums[-3], heap=nums[0]))
by = collections.defaultdict(list)
for r in rows: by[r["reason"]].append(r["total"])
print(f"{len(rows)} major GC slices in the last {mins} min; JS heap {max((r['heap'] for r in rows), default=0) // 1024} MB")
for k, v in sorted(by.items(), key=lambda kv: -max(kv[1])):
    print(f"  {k:20s} slices {len(v):6d}  longest {max(v):4d} ms  over 16.7 ms: {sum(1 for x in v if x > 16.7)}")
for r in rows:
    if r["total"] >= 8:
        print("  t=%9.3f %-18s %-6s budget=%-5s total=%-4d prep=%-3d mark=%-3d sweep=%-3d" %
              (r["t"], r["reason"], r["states"], r["budget"], r["total"], r["prep"], r["mark"], r["sweep"]))
