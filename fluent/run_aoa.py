r"""L1 rocket at angle of attack: mesh, run and overnight queue (Fluent 2026 R1 Student, PyFluent 0.45). In progress.

    python -B run_aoa.py mesh coarse|medium|fine|full     Fluent Meshing, poly-hexcore, writes meshes\<name>.msh.h5
    python -B run_aoa.py run <case>                       one case from CASES, resumes from its newest checkpoint
    python -B run_aoa.py trial                            medium mesh, 10 min on 2 and on 3 processes; picks the count
    python -B run_aoa.py queue                            everything in order
    python -B run_aoa.py selftest                         checks that need no Fluent (zone rules, formulas, parsing)

Heat: a reader thread samples the CPU every 10 s. Two readings in a row at HOT end the run after the current
batch: save, exit Fluent, restart from the checkpoint on one process fewer. Processes are never frozen.
The sensor name 'hptz' belongs to the desktop these cases ran on: change it for another PC.

Warning: this expects a PC with no other Fluent open. It refuses to start if one is running, but a failed launch
stops every Fluent process that has appeared by then.

Run make_geometry_mm.py first. Meshes, cases and results go to fluent/aoa_runs, which git ignores. This is the script
that made aoa_table.csv, except that its helper functions are now included and the desktop's status file is left out.
"""
import warnings; warnings.filterwarnings("ignore", message=".*deprecated.*")
import csv, ctypes, glob, json, math, os, re, subprocess, sys, threading, time

import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "aoa_runs")
STEP = os.path.join(ROOT, "geometry_mm")
MESHES, RUNS = os.path.join(ROOT, "meshes"), os.path.join(ROOT, "runs")
STATE = os.path.join(ROOT, "state.json")
RHO, MU, U = 1.2077, 1.7895e-5, 16.8314
D, CG = 0.057404, 0.8014
A = math.pi * (D / 2) ** 2
Q = 0.5 * RHO * U * U
CAP, FINE_MAX = 1048576, 950000
HOT, COOL = 85.0, 75.0
BATCH, SAVE, MIN_IT, MAX_IT, WIN = 25, 200, 1000, 2000, 500
# medium sizes in mm; every one but the first layer is scaled by 1.3 between meshes
SIZE = dict(body=5.0, fin=3.0, edge=1.0, base=2.5, box=13.0)
FIRST, GROWTH, LAYERS = 0.04, 1.2, 20
SCALE = {"coarse": 1.3, "medium": 1.0, "fine": 1 / 1.3, "full": 1.0}
CASES = [("a13p7_medium", "medium", 13.748, "sst"), ("a13p7_coarse", "coarse", 13.748, "sst"), ("a13p7_fine", "fine", 13.748, "sst"),
         ("a08_medium", "medium", 8.0, "sst"), ("a04_medium", "medium", 4.0, "sst"), ("a18_medium", "medium", 18.0, "sst"),
         ("a00_medium", "medium", 0.0, "sst"), ("am13p7_medium", "medium", -13.748, "sst"),
         ("a13p7_medium_tsst", "medium", 13.748, "transition"), ("a13p7_full", "full", 13.748, "sst")]
WALLS = ["nose", "tube", "base", "fin_inplane", "fin_side", "fin_side2"]     # fin_side2 only in the full model
COMP = [("fx", "force", [1, 0, 0]), ("fz", "force", [0, 0, 1]), ("my", "moment", [0, 1, 0])]


FLUENT_PROC = re.compile(r"^(fluent|cx\d|fl\d|fl_mpi|mpiexec|hydra)", re.I)


def fluent_procs():
    out = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, text=True).stdout
    rows = [l.split('","') for l in out.splitlines() if l]
    return {int(r[1]): r[0].strip('"') for r in rows if len(r) > 1 and FLUENT_PROC.match(r[0].strip('"'))}


def free_ram_mb():
    class M(ctypes.Structure):
        _fields_ = [("n", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(k, ctypes.c_ulonglong) for k in
                    ("tot", "avail", "tpf", "apf", "tv", "av", "ext")]
    m = M(); m.n = ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.avail / 2**20


def below_normal(pids):
    """Set BelowNormal priority (no affinity change) on the given PIDs; return the class read back per PID."""
    k, out = ctypes.windll.kernel32, {}
    for pid in pids:
        h = k.OpenProcess(0x0200 | 0x1000, False, pid)      # SET_INFORMATION | QUERY_LIMITED_INFORMATION
        if h:
            k.SetPriorityClass(h, 0x4000)                   # BELOW_NORMAL_PRIORITY_CLASS
            out[pid] = k.GetPriorityClass(h); k.CloseHandle(h)
        else:
            out[pid] = None
    return out


def log(msg):
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}  [free RAM {free_ram_mb():.0f} MB]"
    print(line, flush=True)
    open(os.path.join(ROOT, "queue.log"), "a").write(line + "\n")


def state(**kw):
    s = json.load(open(STATE)) if os.path.exists(STATE) else {}
    if kw:
        s.update(kw); json.dump(s, open(STATE, "w"), indent=1)
    return s


# ------------------------------------------------------------------ pure functions (covered by selftest)
def zone_of(b, full=False):
    """Zone name from a face's bounding box (xmin, ymin, zmin, xmax, ymax, zmax) in mm."""
    x0, y0, z0, x1, y1, z1 = b
    if x1 - x0 > 5000 or y1 - y0 > 5000 or z1 - z0 > 5000:
        if x0 > 23000: return "outlet"
        if abs(y0) < 1 and abs(y1) < 1 and not full: return "symmetry"
        return "inlet"
    if x1 < 288: return "nose"
    if x0 > 1106: return "base"
    if x0 < 288: return "tube"
    if z0 > 28 and max(abs(y0), abs(y1)) < 2.4: return "fin_inplane"
    return "fin_side" if (y0 + y1) > 0 else "fin_side2"


def coeffs(f, factor):
    """f = {zone: (Fx, Fz, My)} -> coefficients per zone and in total. My about the nose tip, x_cp = -My/Fz."""
    f = dict(f); f["total"] = tuple(sum(v[i] for v in f.values()) for i in range(3))
    out = {}
    for z, (fx, fz, my) in f.items():
        x = -my / fz if abs(fz) > 1e-9 else None
        out[z] = {"Fx_N": fx, "Fz_N": fz, "My_Nm": my, "CA": factor * fx / (Q * A), "CN": factor * fz / (Q * A),
                  "Cm": factor * my / (Q * A * D), "x_cp_m": x, "margin_cal": None if x is None else (x - CG) / D}
    return out


def steady(h, factor, alpha):
    """h rows = (iteration, Fx, Fz, My) totals. True when the last WIN iterations meet the test."""
    if len(h) < WIN or not np.all(np.isfinite(h[-WIN:])):
        return False, {}
    w = h[-WIN:]; k = factor / (Q * A)
    sp = lambda v: float(v.max() - v.min())
    r = {"CN_spread": sp(k * w[:, 2]), "CA_spread": sp(k * w[:, 1]), "Cm_spread": sp(k * w[:, 3] / D),
         "CN": float(k * w[:, 2].mean()), "CA": float(k * w[:, 1].mean())}
    if alpha == 0:      # x_cp is undefined with no normal force
        # Cm limit = the CN limit acting at the centre of gravity
        return r["CA_spread"] <= 0.005 * abs(r["CA"]) and r["CN_spread"] <= 0.002 and r["Cm_spread"] <= 0.002 * CG / D, r
    r["x_cp_spread_m"] = sp(-w[:, 3] / w[:, 2])
    return r["CN_spread"] <= 0.005 * abs(r["CN"]) and r["x_cp_spread_m"] <= 5e-4, r


def read_table(path, ncol):
    rows = {}
    for l in open(path, errors="ignore"):
        try:
            r = [float(x) for x in l.split()]
        except ValueError:
            continue
        if len(r) == ncol:
            rows[int(r[0])] = r                 # a restart repeats iterations: the later line wins
    return np.array([rows[k] for k in sorted(rows)]).reshape(-1, ncol)


def residuals(text):
    out = {}
    for m in re.finditer(r"^\s*(\d+)((?:\s+[-+.\de]+){6,})\s+\d+:\d+:\d+", text, re.M):
        out[int(m[1])] = [float(x) for x in m[2].split()]
    return out


# ------------------------------------------------------------------ temperature
def read_temp():
    c = r"((Get-Counter '\Thermal Zone Information(*)\Temperature' -ErrorAction Stop).CounterSamples | Where-Object InstanceName -match 'hptz').CookedValue-273.15"
    try:
        t = float(subprocess.run(["powershell", "-NoProfile", "-Command", c], capture_output=True, text=True, timeout=30).stdout.strip())
        return t if t > 1 else None
    except Exception:
        return None


class Heat(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True); self.hist, self.hot, self.on = [], False, True; self.start()

    def run(self):
        n = bad = 0
        while self.on:
            t = read_temp()
            bad = bad + 1 if t is None else 0
            if t is not None:
                self.hist.append((time.time(), t)); n = n + 1 if t >= HOT else 0
            if n >= 2 or bad >= 6:              # a dead sensor counts as hot
                self.hot = True
            time.sleep(10)

    def peak(self):
        return max((t for _, t in self.hist), default=None)


def cool_down():
    end = time.time() + 1800
    while time.time() < end:
        t = read_temp()
        if t is not None and t < COOL: return
        time.sleep(15)
    raise RuntimeError(f"CPU did not fall below {COOL} C in 30 min")


# ------------------------------------------------------------------ Fluent
def launch(mode, n, cwd):
    import ansys.fluent.core as pf
    if fluent_procs():
        time.sleep(30)
    if fluent_procs():
        raise RuntimeError(f"Fluent-type processes already running, not starting: {fluent_procs()}")
    if free_ram_mb() < 3000:
        raise RuntimeError("less than 3 GB of memory free, not starting")
    for k in range(3):
        try:
            s = pf.launch_fluent(mode=mode, dimension=3, precision="double", processor_count=n, ui_mode="no_gui", cwd=cwd, start_timeout=300)
            break
        except Exception as e:
            log(f"launch try {k + 1} failed: {repr(e)[:200]}"); kill(fluent_procs())   # nothing ran before, so these are ours
    else:
        raise RuntimeError("Fluent did not start after 3 tries")
    pids = fluent_procs(); below_normal(pids); state(pids=list(pids))
    return s, pids


def kill(pids):
    now = fluent_procs()
    for p in pids:
        if int(p) in now:
            subprocess.run(["taskkill", "/PID", str(p), "/F"], capture_output=True)
    time.sleep(5)


def close(s, pids):
    try:
        s.exit()
    except Exception as e:
        log(f"exit: {repr(e)[:150]}")
    time.sleep(15); kill(pids)


def mesh(name):
    os.makedirs(MESHES, exist_ok=True)
    full = name == "full"; k = SCALE[name]; sz = {a: b * k for a, b in SIZE.items()}
    out = os.path.join(MESHES, name + ".msh.h5")
    for attempt in range(3):
        m, pids = launch("meshing", 2, MESHES)
        t0 = time.time()
        try:
            trn = os.path.join(MESHES, f"{name}_{attempt}_{int(t0)}.trn"); m.transcript.start(trn)
            mu, w = m.meshing_utilities, m.workflow
            w.InitializeWorkflow(WorkflowType="Watertight Geometry")
            T = w.TaskObject

            def do(task, **args):
                if args: T[task].Arguments.set_state(args)
                if T[task].Execute() is False: raise RuntimeError(f"meshing task failed: {task}")

            # tolerance 0.02 mm: the default gives the nose only a few flat facets
            do("Import Geometry", FileName=os.path.join(STEP, "air_full.step" if full else "air_half.step"), LengthUnit="mm",
               CadImportOptions={"OneZonePer": "face"},
               ImportCadPreferences={"ShowImportCadPreferences": True, "CISeparation": "face", "CIRefaceting": True, "CITolerence": 0.05 if full else 0.02,
                                     "MaxFacetLengthOption": "Yes", "MaxFacetLength": 0.0})
            want = {"inlet", "outlet", "nose", "tube", "base", "fin_inplane", "fin_side"} | ({"fin_side2"} if full else {"symmetry"})

            def grouped(ids):
                g = {}
                for q in ids:
                    b = np.array(mu.get_bounding_box_of_zone_list(zone_id_list=[q]), float).ravel()
                    assert b.size == 6, f"unexpected bounding box {b}"
                    g.setdefault(zone_of(b, full), []).append(q)
                assert set(g) == want, f"zones found: { {a: len(b) for a, b in g.items()} }"
                return g

            def label(ids): return list(mu.convert_zone_ids_to_name_strings(zone_id_list=ids))

            def size(nm, ids, **kw):
                T["Add Local Sizing"].Arguments.set_state({"AddChild": "yes", "BOIControlName": nm, "BOIGrowthRate": 1.2, "BOIZoneorLabel": "zone",
                                                           "BOIFaceZoneList": label(ids), **kw})
                T["Add Local Sizing"].AddChildAndUpdate()

            g = grouped(mu.get_face_zones(filter="*"))
            fins = [q for a_, ids in g.items() if a_.startswith("fin") for q in ids]
            flat = [q for q in fins if float(np.ravel(mu.get_face_zone_area(face_zone_id_list=[q]))[0]) > 5000]
            assert len(flat) == (6 if full else 3), f"{len(flat)} large flat fin faces"
            T["Import Geometry"].InsertNextTask(CommandName="CreateLocalRefinementRegions")
            do("Create Local Refinement Regions", RefinementRegionsName="wake", CreationMethod="Box", BOIMaxSize=sz["box"],
               BoundingBoxObject={"SizeRelativeLength": "Directly specify coordinates", "Xmin": -100.0, "Xmax": 1800.0,
                                  "Ymin": -250.0 if full else 0.0, "Ymax": 250.0, "Zmin": -250.0, "Zmax": 250.0})
            size("body", g["nose"] + g["tube"], BOIExecution="Face Size", BOISize=sz["body"])
            size("base", g["base"], BOIExecution="Face Size", BOISize=sz["base"])
            size("finflat", flat, BOIExecution="Face Size", BOISize=sz["fin"])
            size("finedge", [q for q in fins if q not in flat], BOIExecution="Curvature", BOIScopeTo="faces", BOIMinSize=sz["edge"],
                 BOIMaxSize=sz["fin"], BOICurvatureNormalAngle=18.0)
            do("Generate the Surface Mesh", CFDSurfaceMeshControls={"MinSize": sz["edge"], "MaxSize": 1500.0 * k, "GrowthRate": 1.2,
                                                                    "SizeFunctions": "Curvature", "CurvatureNormalAngle": 18.0})
            do("Describe Geometry", SetupType="The geometry consists of only fluid regions with no voids")
            # Zones are merged only now: merging before the surface mesh loses the CAD edges and the surface crosses itself.
            obj, = [o for o in mu.get_all_objects() if not o.startswith("origin")]
            g = grouped(mu.get_face_zones_of_object(object_name=obj))
            for a_, ids in g.items():
                if len(ids) > 1: mu.merge_face_zones(face_zone_id_list=ids)
                left, = [q for q in mu.get_face_zones_of_object(object_name=obj) if q in ids]
                mu.rename_face_zone(zone_id=left, new_name=a_)
            kind = {"inlet": "velocity-inlet", "outlet": "pressure-outlet", "symmetry": "symmetry"}
            for a_ in want & set(kind): m.tui.boundary.manage.type(a_, "()", kind[a_])
            do("Update Boundaries"); do("Update Regions")
            for q in mu.get_face_zones_of_object(object_name=obj):
                n = label([q])[0]; t = mu.get_zone_type(zone_id=q); assert t == kind.get(n, "wall"), f"{n} is {t}"
            faces = {label([q])[0]: int(np.ravel(mu.get_face_zone_count(face_zone_id_list=[q]))[0]) for q in mu.get_face_zones_of_object(object_name=obj)}
            T["Add Boundary Layers"].Arguments.set_state({"AddChild": "yes", "BLControlName": "walls", "OffsetMethodType": "uniform", "FirstHeight": FIRST,
                                                          "Rate": GROWTH, "NumberOfLayers": LAYERS, "FaceScope": {"GrowOn": "only-walls"}})
            T["Add Boundary Layers"].AddChildAndUpdate()
            do("Generate the Volume Mesh", VolumeFill="poly-hexcore", VolumeFillControls={"HexMaxCellLength": 1500.0 * k})
            time.sleep(3); m.transcript.stop()
            txt = open(trn, errors="ignore").read()
            cells = int(re.findall(r"(\d+) cells were created", txt)[-1])
            row = [r_ for r_ in re.findall(r"^\S+\s+(\d+)\s+(\d+)\s+([\d.eE+-]+)\s+(\d+)\s*$", txt, re.M) if int(r_[3]) == cells][-1]
            info = {"cells": cells, "min_orthogonal_quality": float(row[2]), "cells_below_0.05": int(row[1]), "surface_faces": faces, "sizes_mm": sz,
                    "first_layer_mm": FIRST, "layers": LAYERS, "growth": GROWTH, "seconds": time.time() - t0, "attempt": attempt}
            log(f"mesh {name}: {json.dumps(info)}")
            assert info["min_orthogonal_quality"] > 0.01, "mesh quality too low"
            if cells <= (FINE_MAX if name == "fine" else CAP - 20000):
                q = out.replace("\\", "/"); m.tui.file.write_mesh(f'"{q}"'); time.sleep(2)
                assert os.path.exists(out), "mesh file not written"
                json.dump(info, open(os.path.join(MESHES, name + ".json"), "w"), indent=1)
                return out
            sz["box"] *= 1.15; log(f"mesh {name}: over the limit, box size now {sz['box']:.1f} mm")
        finally:
            close(m, pids)
    raise RuntimeError(f"mesh {name} still over the cell limit after 3 tries")


def pick(obj, *want):
    """Set obj to the allowed value containing all the words in want (Fluent's option names carry extra text)."""
    v = [x for x in obj.allowed_values() if all(w in str(x).lower() for w in want)]
    if not v: raise RuntimeError(f"{want} not offered: {obj.allowed_values()}")
    obj.set_state(v[0])


def setup(s, alpha, model, zones, raw):
    S = s.settings; g, sol = S.setup, S.solution
    v = g.models.viscous
    if model == "transition": v.model = "transition-sst"
    else: v.model = "k-omega"; v.k_omega_model = "sst"
    air = g.materials.fluid["air"]; air.density.option = "constant"; air.density.value = RHO; air.viscosity.value = MU
    b = g.boundary_conditions.velocity_inlet["inlet"]; a = math.radians(alpha)
    b.momentum.velocity_specification_method = "Components"
    b.momentum.velocity_components = [{"option": "value", "value": c} for c in (U * math.cos(a), 0.0, U * math.sin(a))]
    pick(b.turbulence.turbulence_specification, "viscosity ratio")
    b.turbulence.turbulent_intensity = 0.005; b.turbulence.turbulent_viscosity_ratio = 5
    o = g.boundary_conditions.pressure_outlet["outlet"]; o.momentum.gauge_pressure.value = 0
    pick(o.turbulence.turbulence_specification, "viscosity ratio")
    o.turbulence.backflow_turbulent_intensity = 0.005; o.turbulence.backflow_turbulent_viscosity_ratio = 5
    m = sol.methods
    m.p_v_coupling.flow_scheme = "Coupled"
    m.pseudo_time_method.formulation.coupled_solver = "global-time-step"
    sol.monitor.residual.options.criterion_type = "none"
    names = []
    for z in zones:
        for c, kind, vec in COMP:
            n = f"{c}-{z}"; names.append(n)
            r = getattr(sol.report_definitions, "drag" if kind == "force" else kind)
            if n not in r.keys(): r.create(name=n)
            r[n].zones = [z]
            if kind == "force": r[n].force_vector = vec
            else: r[n].mom_center = [0, 0, 0]; r[n].mom_axis = vec
            r[n].report_output_type = "Drag Force" if kind == "force" else "Moment"
    f = sol.monitor.report_files
    if "forces" not in f.keys(): f.create(name="forces")
    f["forces"].set_state({"report_defs": names, "file_name": raw, "print": False, "frequency": 1})
    got = b.momentum.velocity_components()
    assert abs(got[2]["value"] - U * math.sin(a)) < 1e-9 and air.density.value() == RHO, "settings did not read back"
    return names


def order(s, second):
    d = s.settings.solution.methods.spatial_discretization.discretization_scheme
    for k, v in d().items():
        if k == "pressure": d[k] = "second-order"
        elif isinstance(v, str): d[k] = "second-order-upwind" if second else "first-order-upwind"
    if second:
        assert all("second-order" in v for v in d().values() if isinstance(v, str)), f"not second order: {d()}"


def run(case, nproc=None, seconds=None, folder=None):
    """One case. seconds: stop after that much iterating (trial). Returns the results dict."""
    name, mname, alpha, model = next(c for c in CASES if c[0] == case)
    R = folder or os.path.join(RUNS, name); os.makedirs(R, exist_ok=True)
    full = mname == "full"; factor = 1 if full else 2
    zones = [z for z in WALLS if full or z != "fin_side2"]; ncol = 1 + 3 * len(zones)
    n = nproc or state().get("nproc", 2)
    msh = os.path.join(MESHES, mname + ".msh.h5")
    done, used, restarts, peak, trn_text, stat, ok = 0, 0.0, [], 0.0, "", {}, False
    seg = 0
    while True:
        raw = os.path.join(R, f"forces_{seg}.out"); trn = os.path.join(R, f"solve_{seg}_{int(time.time())}.trn")
        ck = sorted(glob.glob(os.path.join(R, "ck_*.cas.h5")))
        s, pids = launch("solver", n, R); heat = Heat(); again = False
        try:
            s.transcript.start(trn)
            S = s.settings
            if ck:
                S.file.read_case_data(file_name=ck[-1]); done = int(re.search(r"ck_(\d+)", ck[-1])[1])
                S.solution.monitor.report_files["forces"].file_name = raw
            else:
                start = os.path.join(RUNS, "a13p7_medium", "final.cas.h5")
                if model == "transition":                         # starts from the converged SST field
                    S.file.read_case_data(file_name=start); S.solution.monitor.report_files["forces"].file_name = raw
                    setup(s, alpha, model, zones, raw); order(s, True)
                else:
                    S.file.read_mesh(file_name=msh)
                    S.mesh.check()
                    setup(s, alpha, model, zones, raw); order(s, False)
                    ini = S.solution.initialization
                    ini.initialization_type = "standard"
                    ini.compute_defaults(from_zone_type="velocity-inlet", from_zone_name="inlet"); ini.standard_initialize()
                json.dump(S.setup.get_state(), open(os.path.join(R, "setup.json"), "w"), indent=1, default=str)
            log(f"{name}: iterating from {done} on {n} processes, alpha {alpha}, {model}, mesh {mname}")
            while done < MAX_IT:
                if done == 200 and model != "transition": order(s, True)
                t = time.time(); S.solution.run_calculation.iterate(iter_count=BATCH); used += time.time() - t; done += BATCH
                time.sleep(1)
                h = history(R, zones, ncol)
                if not len(h) or not np.all(np.isfinite(h[-1])) or abs(h[-1, 2]) > 1e3 or "floating point exception" in open(trn, errors="replace").read().lower():
                    raise RuntimeError(f"diverged or no force output near iteration {done}")
                ok, stat = steady(h, factor, alpha)
                if (seconds and used >= seconds) or (ok and done >= MIN_IT): break
                if heat.hot or done % SAVE == 0: checkpoint(S, R, done)
                if heat.hot:
                    again = True; break
            if not again:
                S.file.write(file_type="case-data", file_name=os.path.join(R, "final.cas.h5"))
                yp = export(S, R, zones)
        finally:
            heat.on = False; peak = max(peak, heat.peak() or 0); close(s, pids)
        trn_text += open(trn, errors="replace").read()
        if not again: break
        restarts.append({"iteration": done, "from": n, "to": max(1, n - 1)})
        log(f"{name}: CPU at {HOT} C, stopped at {done}; restarting on {max(1, n - 1)}")
        n = max(1, n - 1); state(nproc=n); seg += 1; cool_down()
        if len(restarts) > 6: raise RuntimeError("more than 6 heat restarts")
    h = history(R, zones, ncol, split=True); w = h[-WIN:]
    f = {z: tuple(w[:, 1 + 3 * i + j].mean() for j in range(3)) for i, z in enumerate(zones)}
    res = residuals(trn_text)
    temps = [t for ts, t in heat.hist if ts > heat.hist[0][0] + 120] if heat.hist else []
    out = {"case": name, "mesh": mname, "alpha_deg": alpha, "model": model, "status": "trial" if seconds else "steady" if ok else "NOT STEADY",
           "iterations": done, "averaged_over": len(w), "seconds_per_iteration": used / max(1, done if not ck else BATCH),
           "processes": n, "peak_C": peak, "last_segment_mean_C": float(np.mean(temps)) if temps else None, "heat_restarts": restarts,
           "steadiness": stat, "coefficients": coeffs(f, factor), "yplus": yp, "last_residuals": res.get(max(res)) if res else None,
           "assumptions": ["first layer held fixed between meshes, so a GCI is approximate", "small unrounded ledge at each fin's root trailing edge kept",
                           "20 layers cover only the inner part of the tail boundary layer", "fin edges are 1 mm on the medium mesh so that the fine mesh fits the cell cap"]}
    out["seconds_per_iteration"] = used / max(1, done)            # iterating time of this call over all iterations it reports
    json.dump(out, open(os.path.join(R, "results.json"), "w"), indent=1)
    with open(os.path.join(R, "history.csv"), "w", newline="") as fh:
        c = csv.writer(fh); c.writerow(["iteration", "CN", "CA", "Cm", "x_cp_m"] + ["residual_%d" % i for i in range(1, 8)])
        for r in history(R, zones, ncol):
            k = factor / (Q * A); c.writerow([int(r[0]), k * r[2], k * r[1], k * r[3] / D, -r[3] / r[2] if r[2] else ""] + res.get(int(r[0]), []))
    t = out["coefficients"]["total"]
    log(f"{name}: {out['status']} at {done}; CN {t['CN']:.4f} CA {t['CA']:.4f} x_cp {t['x_cp_m']} margin {t['margin_cal']}; peak {peak:.0f} C")
    return out


def history(R, zones, ncol, split=False):
    """Totals (iteration, Fx, Fz, My), or every column with split=True; all restart segments joined."""
    rows = {}
    for f in sorted(glob.glob(os.path.join(R, "forces_*.out"))):
        for r in read_table(f, ncol): rows[int(r[0])] = r
    h = np.array([rows[k] for k in sorted(rows)]).reshape(-1, ncol)
    return h if split else np.column_stack([h[:, 0]] + [h[:, 1 + j::3].sum(1) for j in range(3)])


def checkpoint(S, R, it):
    f = os.path.join(R, f"ck_{it:05d}.cas.h5")
    if not os.path.exists(f): S.file.write(file_type="case-data", file_name=f)
    for old in sorted(glob.glob(os.path.join(R, "ck_*.cas.h5")))[:-2]:      # keep the newest two
        os.remove(old); d = old.replace(".cas.h5", ".dat.h5")
        if os.path.exists(d): os.remove(d)


def export(S, R, zones):
    yp = {}
    for z in zones:
        f = os.path.join(R, f"surface_{z}.csv")
        S.file.export.ascii(file_name=f, surface_name_list=[z], delimiter="comma", location="cell-center",
                            quantities=["pressure", "x-wall-shear", "y-wall-shear", "z-wall-shear", "y-plus", "face-area-magnitude"])
        d = np.genfromtxt(f, delimiter=",", names=True); y, a = d["yplus"], d["faceareamagnitude"]
        yp[z] = {"mean": float((y * a).sum() / a.sum()), "max": float(y.max())}
    return yp


def trial():
    best = 1; rec = {}
    for n in (2, 3):
        r = run("a13p7_medium", nproc=n, seconds=600, folder=os.path.join(RUNS, f"trial_{n}p"))
        rec[n] = {k: r[k] for k in ("seconds_per_iteration", "last_segment_mean_C", "peak_C", "iterations", "heat_restarts")}
        log(f"trial on {n}: {rec[n]}")
        if r["heat_restarts"] or r["peak_C"] >= HOT: break
        best = n
        cool_down()
    state(trial=rec, nproc=best); log(f"process count for the queue: {best}")


def summary():
    rows = []
    for c in CASES:
        f = os.path.join(RUNS, c[0], "results.json")
        if not os.path.exists(f): rows.append([c[0], "not run or failed"]); continue
        r = json.load(open(f)); t = r["coefficients"]["total"]
        m = json.load(open(os.path.join(MESHES, r["mesh"] + ".json")))
        rows.append([c[0], r["status"], m["cells"], r["alpha_deg"], r["model"], t["CN"], t["CA"], t["Cm"], t["x_cp_m"], t["margin_cal"], r["iterations"],
                     r["seconds_per_iteration"], r["processes"], r["peak_C"], max(y["max"] for y in r["yplus"].values())])
    with open(os.path.join(ROOT, "summary.csv"), "w", newline="") as fh:
        c = csv.writer(fh); c.writerow("case status cells alpha_deg model CN CA Cm_nose x_cp_m margin_cal iterations s_per_iter processes peak_C yplus_max".split()); c.writerows(rows)


def queue():
    """Each step runs in its own process with a time limit, so a hang or crash cannot hold the PC all night."""
    fails = 0

    def step(*args, hours):
        p = subprocess.Popen([sys.executable, "-u", "-B", os.path.abspath(__file__), *args])
        try:
            rc = p.wait(timeout=hours * 3600)
        except subprocess.TimeoutExpired:
            p.kill(); rc = "timeout"
        kill(state().get("pids", []))
        if rc != 0: log(f"FAILED {args}: {rc}")
        return rc == 0

    try:
        have = {}
        need = lambda m: have.setdefault(m, os.path.exists(os.path.join(MESHES, m + ".msh.h5")) or step("mesh", m, hours=1.5))
        if not need("medium") or not (state().get("trial") or step("trial", hours=1.5)):
            log("STOP: the medium mesh or the trial failed"); return
        for name, m, _, _ in CASES:
            if os.path.exists(os.path.join(RUNS, name, "results.json")): continue
            if m == "full" and not os.path.exists(os.path.join(MESHES, "full.msh.h5")):   # its wall layers hang in Fluent Meshing
                log(f"SKIPPED {name}: no full mesh"); continue
            good = need(m) and step("run", name, hours=10)
            fails = 0 if good else fails + 1
            summary()
            if fails == 2:
                log("STOP: two cases in a row failed"); return
        log("queue finished")
    finally:
        kill(state().get("pids", []))
        summary()


def selftest():
    try:
        import cadquery as cq
        for f, full, want in (("air_half", False, dict(inlet=4, outlet=1, symmetry=1, nose=1, tube=1, base=3, fin_inplane=12, fin_side=19)),
                              ("air_full", True, None)):
            n = {}
            for face in cq.importers.importStep(os.path.join(STEP, f + ".step")).faces().vals():
                b = face.BoundingBox(); z = zone_of([b.xmin, b.ymin, b.zmin, b.xmax, b.ymax, b.zmax], full); n[z] = n.get(z, 0) + 1
            print(f, n); assert want is None or n == want
            if full: assert n["fin_side"] == n["fin_side2"] == n["fin_inplane"] and "symmetry" not in n
    except ImportError:
        print("zone rules not checked: no cadquery in this Python")
    c = coeffs({"a": (0.1, 1.0, -0.9), "b": (0.1, 1.0, -0.7)}, 2)["total"]
    assert abs(c["x_cp_m"] - 0.8) < 1e-12 and abs(c["CN"] - 4 / (Q * A)) < 1e-9 and c["margin_cal"] < 0
    it = np.arange(600.0); flat = np.column_stack([it, 0 * it + .1, 0 * it + 1, 0 * it - .9])
    assert steady(flat, 2, 13.7)[0] and not steady(flat[:400], 2, 13.7)[0]
    drift = flat.copy(); drift[:, 2] += it * 2e-5; assert not steady(drift, 2, 13.7)[0]
    zero = flat.copy(); zero[:, 2:] = 0; assert steady(zero, 2, 0.0)[0]
    assert residuals("   12  1.0e-03  2.0e-04  3.0e-04  1e-4  5e-5  6e-5  0:01:02  88\n")[12][0] == 1e-3
    t = read_temp(); print("temperature now", t); assert t and 20 < t < 110
    assert abs(A - 2.5881e-3) < 1e-7
    print("selftest ok")


if __name__ == "__main__":
    a = sys.argv[1:]
    {"mesh": lambda: mesh(a[1]), "run": lambda: run(a[1]), "trial": trial, "queue": queue, "selftest": selftest, "summary": summary}[a[0]]()
