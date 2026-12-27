"""Normal force along the nose and tube of one finished half-model case, whole-rocket dCN/dx. Reads exports only.

Face normals come from the CAD profile (Haack nose, straight tube). Each face's force is spread over its own length in x,
so narrow bins are not ragged. Usage: aoa_body_load.py [case]
"""
import csv, json, math, os, sys
import numpy as np
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "aoa_runs"); case = (sys.argv[1:] or ["a13p7_medium"])[0]; F = os.path.join(ROOT, "runs", case)
A, D, QA = 2.5881e-3, 0.057404, 0.5 * 1.2077 * 16.8314 ** 2 * 2.5881e-3; L = 0.287; K = 2 / QA
def r(x):
    t = np.arccos(np.clip(1 - 2 * x / L, -1, 1)); return D / 2 * np.sqrt(np.maximum(t - np.sin(2 * t) / 2, 0) / np.pi)
rows = []
for z in ("nose", "tube"):
    d = np.genfromtxt(os.path.join(F, f"surface_{z}.csv"), delimiter=",", names=True); x, y, zz, a, p = (d[k] for k in ("xcoordinate", "ycoordinate", "zcoordinate", "faceareamagnitude", "pressure"))
    e = 1e-6; s = (r(x + e) - r(np.maximum(x - e, 0))) / (x + e - np.maximum(x - e, 0)) if z == "nose" else 0 * x
    c = 1 / np.sqrt(1 + s * s); R = np.hypot(y, zz)
    fz = (-p * c * zz / R + d["zwallshear"]) * a; fx = (p * s * c + d["xwallshear"]) * a
    rep = json.load(open(os.path.join(F, "results.json")))["coefficients"][z]
    print(f"{z}: CN from faces {K * fz.sum():.4f}, Fluent report {rep['CN']:.4f}; My {(zz * fx - x * fz).sum():.5f} vs {rep['My_Nm']:.5f} N m (half)")
    rows.append(np.column_stack([x, fz, zz * fx - x * fz, a, (-p * c * zz / R) * a]))
q = np.vstack(rows); x, fz, my, a, fp = q.T
edge = np.unique(np.round(np.concatenate([np.linspace(0, .287, 11), np.linspace(.287, .9, 13), np.linspace(.9, 1.107, 19)]), 7))
h = np.sqrt(a); lo, hi = np.maximum(x - h / 2, 0), np.minimum(x + h / 2, 1.107)
cn = np.array([(fz * np.clip(np.minimum(hi, v) - np.maximum(lo, u), 0, None) / (hi - lo)).sum() for u, v in zip(edge, edge[1:])]) * K
run = np.cumsum(cn); out = os.path.join(F, "body_load.csv")
with open(out, "w", newline="") as fh:
    w = csv.writer(fh, lineterminator="\n"); w.writerow("x_from_mm x_to_mm dCN_dx_per_m CN_in_bin CN_running".split())
    for u, v, n, t in zip(edge, edge[1:], cn, run): w.writerow(["%.1f" % (1e3 * u), "%.1f" % (1e3 * v), "%.3f" % (n / (v - u)), "%.4f" % n, "%.4f" % t])
print(open(out).read()); xc = lambda m: 1e3 * (x[m] * fz[m]).sum() / fz[m].sum()
print("TOTAL", K * fz.sum(), "binned", run[-1], "centre -My/N mm", -1e3 * my.sum() / fz.sum(), "centre of normal force only", xc(x > 0), "pressure part", K * fp.sum())
for u, v in ((0, .287), (.287, .9), (.9, .944), (.944, 1.094), (1.094, 1.107), (.9, 1.107)):
    m = (x >= u) & (x < v + 1e-9); print(f"{1e3*u:.0f}-{1e3*v:.0f} mm: CN {K*fz[m].sum():.4f}, mean dCN/dx {K*fz[m].sum()/(v-u):.3f} per m, centre {xc(m):.1f} mm")
c = list(zip(edge, edge[1:], cn)); flat = [q_ for q_ in c if q_[0] > .338 and q_[1] < .747]; lev = sum(q_[2] for q_ in flat) / (flat[-1][1] - flat[0][0])
ex = [(n - lev * (v - u), (u + v) / 2) for u, v, n in c if u > .746]; n = sum(q_[0] for q_ in ex)
print(f"SUMMARY {case}: flat level {lev:.4f} per m (338-747 mm), CN above it {n:.4f} centred at {1e3 * sum(a_ * b_ for a_, b_ in ex) / n:.1f} mm, "
      f"nose+tube CN {run[-1]:.4f} centred at {-1e3 * my.sum() / fz.sum():.1f} mm")
