"""STEP files in true millimetres for Fluent Meshing, from make_geometry.py.

CadQuery writes its numbers as mm, so that script's metre values would import 1000 times too small. The body is
turned -90 deg about its axis (same shape) so its surface seam lies in the symmetry plane, not across the half model.
"""
import os, sys
import cadquery as cq
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "aoa_runs", "geometry_mm"); os.makedirs(OUT, exist_ok=True)
sys.path.insert(0, HERE)
import make_geometry as g
plain = g.body
v0 = g.air(g.rocket()).val().Volume(), g.air(g.rocket(), True).val().Volume(), g.half(g.rocket()).val().Volume()
turn = lambda a: (lambda: plain().rotate((0, 0, 0), (1, 0, 0), a))
g.body = turn(-45); full = g.air(g.rocket(), True)       # full model: seam away from every fin
g.body = turn(-90); w = g.rocket()
assert abs(g.half(w).val().Volume() / v0[2] - 1) < 1e-6, "rocket volume changed"
for n, s, v in (("air_half", g.air(w), v0[0]), ("air_full", full, v0[1])):
    s = s.val().scale(1000)
    assert s.isValid() and abs(s.Volume() / 1e9 / v - 1) < 1e-9
    cq.exporters.export(cq.Workplane(obj=s), os.path.join(OUT, n + ".step"))
    print(n, "faces", len(s.Faces()), "volume %.6e mm3" % s.Volume())
