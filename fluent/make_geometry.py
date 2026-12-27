"""Outer shape of the rev 3 rocket and the air round it, as STEP files for Fluent Meshing (in progress).

    python fluent/make_geometry.py            # writes fluent/rocket_half.step and fluent/air_half.step
    python fluent/make_geometry.py --full     # also fluent/air_full.step, the whole rocket in a full box

Everything comes from design.json. Metres; x runs aft from the nose tip, the body axis is the x axis.
Half model, y >= 0: the plane y = 0 is the symmetry plane and holds the wind. One fin lies in that plane
on the +z side; the other two are at +/-120 deg from it, so one whole fin and half of the in-plane fin
are in the model. Angle of attack is set by the free-stream direction (cos a, 0, sin a): positive a puts
the in-plane fin on the leeward side, negative a on the windward side.

Kept: von Karman nose, body tube, three fins with rounded edges, flat base, motor retainer.
Left out: rail buttons, vent and rivet holes, the nozzle cavity and plume, the 0.1 mm steps between parts.
The retainer is a plain cylinder with a flat aft face.
"""
import json
import math
from pathlib import Path

import cadquery as cq

HERE = Path(__file__).resolve().parent
d = json.load(open(HERE.parent / "design.json"))
MM = 1e-3
R = d["D"] / 2 * MM
NOSE_L = d["nose"]["L"] * MM
X_CAN = (d["nose"]["L"] + d["payload_L"] + d["band_L"] + d["booster_L"]) * MM   # fin can front face
X_AFT = X_CAN + d["fincan"]["L"] * MM                                           # fin can aft face (the base)
F = d["fin"]
X_FIN = X_CAN + F["x_from_can_fwd"] * MM                                        # fin root leading edge
EDGE_R = (F["t"] / 2 - 0.1) * MM                                                # edge radius used in the CAD macro
RET_R, RET_X0, RET_X1 = 24.5 * MM, X_AFT, (X_AFT / MM + d["mmt"]["aft_overhang"] + d["motor_aft_overhang"] + 2.7) * MM
FAR = dict(x0=-12.0, x1=24.0, r=12.0)                                           # air box: about 10 body lengths away


def vk(x):
    t = math.acos(1 - 2 * x / NOSE_L)
    return R * math.sqrt(max(t - math.sin(2 * t) / 2, 0) / math.pi)


def body():
    n = 80
    xs = [NOSE_L * (1 - math.cos(math.pi / 2 * i / n)) for i in range(n + 1)]
    pts = [(x, vk(x)) for x in xs]
    prof = (cq.Workplane("XY").moveTo(0, 0).spline(pts[1:], includeCurrent=True)
            .lineTo(X_AFT, R).lineTo(X_AFT, RET_R).lineTo(RET_X1, RET_R).lineTo(RET_X1, 0).close())
    return prof.revolve(360, (0, 0, 0), (1, 0, 0))


def fin():
    """One fin in the plane y = 0 on the +z side, root buried 2 mm in the body so the union is clean."""
    t, s = F["t"] * MM, F["span"] * MM
    r0 = R - 2 * MM
    outline = [(X_FIN, r0), (X_FIN, R), (X_FIN + F["sweep"] * MM, R + s),
               (X_FIN + (F["sweep"] + F["tip"]) * MM, R + s), (X_FIN + F["root"] * MM, R), (X_FIN + F["root"] * MM, r0)]
    solid = cq.Workplane("XZ").polyline(outline).close().extrude(t / 2, both=True)
    # round the leading, tip and trailing edges (every edge whose midpoint is outside the body)
    solid = solid.edges(cq.selectors.BoxSelector((0, -1, R + 0.5 * MM), (2, 1, 1))).fillet(EDGE_R)
    return solid


def rocket():
    out = body()
    for k in range(3):
        out = out.union(fin().rotate((0, 0, 0), (1, 0, 0), 120 * k))
    return out


def half(solid):
    box = cq.Workplane("XY").box(60, 30, 60, centered=(True, False, True))      # y >= 0
    return solid.intersect(box)


def air(rocket_solid, full=False):
    """The air box with the rocket cut out: y >= 0 for the half model, both sides for the full one."""
    box = (cq.Workplane("XY").box(FAR["x1"] - FAR["x0"], (2 if full else 1) * FAR["r"], 2 * FAR["r"],
                                  centered=(False, full, True)).translate((FAR["x0"], 0, 0)))
    return box.cut(rocket_solid)


if __name__ == "__main__":
    import sys
    whole = rocket()
    for name, shape in (("rocket_half", half(whole)), ("air_half", air(whole))) + ((("air_full", air(whole, True)),) if "--full" in sys.argv else ()):
        cq.exporters.export(shape, str(HERE / f"{name}.step"))
        bb = shape.val().BoundingBox()
        print(f"{name}: volume {shape.val().Volume():.6e} m3, faces {shape.faces().size()}, valid {shape.val().isValid()}, "
              f"x {bb.xmin:.4f} to {bb.xmax:.4f}, y {bb.ymin:.4f} to {bb.ymax:.4f}, z {bb.zmin:.4f} to {bb.zmax:.4f}")
