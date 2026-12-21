"""Checks that the committed results back the README, and that the Python checks in the repo still pass.
Needs only numpy, scipy and pytest: nothing here runs MATLAB, SolidWorks, Ansys or Fluent."""
import ast, csv, json, re, subprocess, sys
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

R = Path(__file__).resolve().parent.parent
README = (R/'README.md').read_text(encoding='utf-8')
D = json.loads((R/'design.json').read_text())


def rows(p):
    with open(R/p, newline='') as f: return list(csv.DictReader(f))


MOTORS = {r['motor']: {k: (v if k == 'motor' else float(v)) for k, v in r.items()} for r in rows('results/motors.csv')}
H = MOTORS['H100W']


def test_stl_check():
    out = subprocess.run([sys.executable, str(R/'out'/'stl_check.py')], capture_output=True, text=True, check=True).stdout
    lines = [l for l in out.splitlines() if 'facets' in l]
    assert len(lines) == 3
    for l in lines:
        assert 'open or shared-wrong edges 0,' in l and l.endswith('fits tray True'), l
        v, cad = map(float, re.search(r'volume ([\d.]+) cm3 \(CAD ([\d.]+)\)', l).groups())
        assert abs(v/cad-1) < 0.01, l


def test_readme_motor_table():
    for m, r in MOTORS.items():
        row = re.search(rf'^\| {m} \((\d+) mm\) \| (\d+) g \| ([\d.]+) cal \| ([\d.]+) m/s \| (\d+) m/s \| (\d+) m \((\d+) ft\) \|$', README, re.M)
        assert row, m
        got = [float(x) for x in row.groups()]
        want = [r['dia_mm'], round(r['liftoff_g']), round(r['stab_liftoff_cal'], 2), round(r['rail_exit_m_s'], 1),
                round(r['Vmax_m_s']), round(r['apogee_m']), round(r['apogee_ft'])]
        assert got == want, m


def test_readme_main_table():
    for text in (f"{H['liftoff_g']:.0f} g, {H['burnout_g']:.0f} g", f"{H['CG_liftoff_mm']:.0f} mm, {H['CG_burnout_mm']:.0f} mm",
                 f"| {H['CP_mm']:.0f} mm |", f"{H['stab_liftoff_cal']:.2f}, {H['stab_burnout_cal']:.2f} calibers",
                 f"{H['thrust_to_weight']:.1f}, {H['rail_exit_m_s']:.1f} m/s", f"{H['Vmax_m_s']:.0f} m/s, Mach {H['Mach_max']:.2f}",
                 f"{H['apogee_m']:.0f} m ({H['apogee_ft']:.0f} ft)", f"{H['delay_s']:.1f} s", f"{H['descent_m_s']:.1f} m/s"):
        assert text in README, text


def test_flutter_margin():
    # run_all.m: flutter_margin = TN 4197 speed / max speed, the same TN 4197 speed for every motor
    vf = [r['flutter_margin']*r['Vmax_m_s'] for r in MOTORS.values()]
    assert np.ptp(vf) < 1e-6 and round(vf[0]) == 378
    s = rows('ansys/section_flutter.csv')
    strip = min(float(r[k]) for r in s if r['clamp'] == 'web_f' for k in ('V_flutter_m_s', 'V_divergence_m_s'))
    assert strip == 373
    assert f"{strip:.0f} m/s (strip theory), {strip/H['Vmax_m_s']:.2f}" in README
    assert f"{H['flutter_margin']:.2f} on the TN 4197 value, {vf[0]:.0f} m/s" in README


def test_section_flutter_reproduces():
    sys.path.insert(0, str(R/'ansys'))
    from section_flutter import flutter
    c = (D['fin']['root']-(D['fin']['root']-D['fin']['tip'])*.75)/1e3
    modes = {r['case']: r for r in rows('ansys/fin_modes.csv')}
    for r in rows('ansys/section_flutter.csv'):
        m = modes[r['clamp']]
        f, dv = flutter(float(m['f1_Hz']), float(m['f2_Hz']), float(r['elastic_axis_semichords_aft_of_midchord']), c, D['fin']['t']/1e3)
        assert (f"{f:.0f}", f"{dv:.0f}") == (r['V_flutter_m_s'], r['V_divergence_m_s']), r


def cone_cp():
    """Taylor-Maccoll cone pressure coefficient, taken from style/figures.py so the test checks the same solver."""
    tree = ast.parse((R/'style'/'figures.py').read_text(encoding='utf-8'))
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'cone')
    ns = {'np': np, 'solve_ivp': solve_ivp, 'brentq': brentq}
    exec(compile(ast.Module([fn], []), 'figures.py', 'exec'), ns)
    return ns['cone']


def test_taylor_maccoll():
    cone = cone_cp()
    assert abs(cone(2, np.radians(10))-.104) < .004          # NACA 1135 cone chart
    half = np.arctan(D['D']/2/D['nose']['L'])
    cfd = {float(r[1]): float(r[2]) for r in csv.reader(open(R/'fluent'/'nose_cd.csv')) if r[0] == 'cone'}
    err = [abs(cfd[M]/cone(M, half)-1) for M in (1.2, 1.5, 2.0)]
    assert max(err) < 0.0245, err                               # README: within 2.4%


def test_readme_nose_table():
    cd = {(r[0], float(r[1])): float(r[4]) for r in csv.reader(open(R/'fluent'/'nose_cd.csv'))}
    for M in (0.3, 0.5, 0.7, 0.8, 0.9, 1.1, 1.2, 1.5, 2.0):
        want = ' | '.join(f'{cd[(n, M)]:.3f}' for n in ('vk', 'ogive', 'cone'))
        assert f'| {M} | {want} |' in README, M


def test_revision_label():
    assert f"revision {D['rev']}" in README.lower()
