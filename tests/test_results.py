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
        row = re.search(rf'^\| {m} \((\d+) mm\) \| (\d+) g \| ([\d.]+) cal \| ([\d.]+) m/s \| (\d+) m/s \| (\d+) m \((\d+) ft\) \| ([\d.]+) cal \|$', README, re.M)
        assert row, m
        got = [float(x) for x in row.groups()]
        want = [r['dia_mm'], round(r['liftoff_g']), round(r['stab_liftoff_cal'], 2), round(r['rail_exit_m_s'], 1),
                round(r['Vmax_m_s']), round(r['apogee_m']), round(r['apogee_ft']), round(r['stab_wind4_cal'], 2)]
        assert got == want, m
    k = MOTORS['H130W']
    assert f"The H130W leaves the rail at {k['rail_exit_m_s']:.1f} m/s and keeps {k['stab_wind4_cal']:.2f} calibers there against {H['stab_wind4_cal']:.2f} for the H100W, with {k['prop_g']:.0f} g of propellant" in README


def test_readme_main_table():
    for text in (f"{H['liftoff_g']:.0f} g, {H['burnout_g']:.0f} g", f"{H['CG_liftoff_mm']:.0f} mm, {H['CG_burnout_mm']:.0f} mm",
                 f"| {H['CP_mm']:.0f} mm |", f"{H['stab_liftoff_cal']:.2f}, {H['stab_burnout_cal']:.2f} calibers",
                 f"{H['thrust_to_weight']:.1f}, {H['rail_exit_m_s']:.1f} m/s", f"{H['Vmax_m_s']:.0f} m/s, Mach {H['Mach_max']:.2f}",
                 f"{H['apogee_m']:.0f} m ({H['apogee_ft']:.0f} ft)", f"{H['delay_s']:.1f} s", f"{H['descent_m_s']:.1f} m/s"):
        assert text in README, text


def flutter_speeds():
    """TN 4197 speed (run_all.m: the same for every motor) and the lowest strip-theory speed."""
    vf = [r['flutter_margin']*r['Vmax_m_s'] for r in MOTORS.values()]
    assert np.ptp(vf) < 1e-6
    t = {float(r['t_mm']): float(r['V_flutter_m_s']) for r in rows('results/flutter_tn4197.csv')}
    assert abs(t[D['fin']['t']]-vf[0]) < 1e-6
    s = rows('ansys/section_flutter.csv')
    return vf[0], min(float(r[k]) for r in s if r['clamp'] == 'web_f' for k in ('V_flutter_m_s', 'V_divergence_m_s'))


def test_flutter_margin():
    tn, strip = flutter_speeds()
    assert f"{tn:.0f} m/s (TN 4197) and {strip:.0f} m/s (strip theory), margin {min(tn, strip)/H['Vmax_m_s']:.2f} on the lower" in README
    assert f"**NACA TN 4197:** {tn:.0f} m/s." in README and f"75% span section: {strip:.0f} m/s" in README
    assert f"{D['fin']['t']:g} mm ABS fins" in README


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


def test_readme_margins():
    rail = {(float(r['rail_m']), float(r['wind_m_s'])): {k: float(v) for k, v in r.items()} for r in rows('results/rail.csv')}
    ej = {float(r['delay_s']): float(r['speed_m_s']) for r in rows('results/ejection.csv')}
    ck = {r['quantity']: float(r['value']) for r in rows('results/checks.csv')}
    assert abs(rail[(1.83, 0)]['rail_exit_m_s']-H['rail_exit_m_s']) < 1e-9 and abs(rail[(1.83, 4)]['margin_cal']-H['stab_wind4_cal']) < 1e-9
    for text in (f"| {rail[(1.83, 4)]['margin_cal']:.2f} calibers (body lift included) |",
                 f"| {rail[(1.83, 0)]['rail_exit_m_s']:.1f} m/s, {rail[(2.44, 0)]['rail_exit_m_s']:.1f} m/s |",
                 f"| {rail[(1.83, 4)]['margin_cal']:.2f} cal, {rail[(2.44, 4)]['margin_cal']:.2f} cal |", f"| {rail[(1.83, 6)]['margin_cal']:.2f} cal, {rail[(2.44, 6)]['margin_cal']:.2f} cal |",
                 f"| {ej[8]:.0f}, {ej[10]:.0f}, {ej[12]:.0f} m/s |", f"| {ck['landing_energy_J']:.0f} J | {ck['landing_energy_no_chute_J']:.0f} J if",
                 f"| {ck['chute_opening_drag_N']:.0f} N |", f"| {ck['shock_cord_to_body_length']:.1f} body lengths |", f"| {ck['drag_separation_pull_N']:.0f} N |",
                 f"in the {ck['chute_bay_volume_cm3']:.0f} cm³ parachute bay | {ck['black_powder_for_15psi_g']:.2f} g | {ck['ejection_force_15psi_N']:.0f} N on the coupler, {ck['motor_ejection_force_15psi_N']:.0f} N on",
                 f"| {ck['avbay_vent_area_mm2']:.1f} mm² | rule of thumb asks for {ck['avbay_vent_area_rule_mm2']:.1f} mm² |"):
        assert text in README, text
    assert ej[10] == min(ej.values())                         # 10 s is the delay to drill
    assert ck['avbay_vent_area_mm2'] > ck['avbay_vent_area_rule_mm2'] and 3 <= ck['shock_cord_to_body_length'] <= 5
    assert rail[(1.83, 4)]['margin_cal'] > 0.5 and H['stab_liftoff_cal'] > 1.5


def test_mass_table_closes():
    dry = sum(float(r['mass_g']) for r in rows('results/mass_table.csv'))
    motor = float(next(l for l in (R/'motors'/'AeroTech_H100W.eng').read_text().splitlines() if l and not l.startswith(';')).split()[5])*1e3
    assert abs(dry+motor-H['liftoff_g']) < 1e-6
    cad = {r[0]: float(r[3]) for r in csv.reader(open(R/'out'/'part_mass.csv')) if len(r) > 3}
    for r in rows('results/mass_table.csv'):
        if r['item'] in cad: assert abs(cad[r['item']]-float(r['mass_g'])) < 1e-3, r['item']


def test_docs_match_results():
    card = (R/'docs'/'flight_card.md').read_text(encoding='utf-8'); notes = (R/'docs'/'L1_certification.md').read_text(encoding='utf-8')
    design = (R/'docs'/'design.md').read_text(encoding='utf-8')
    for text in (f"| Liftoff mass | {H['liftoff_g']:.0f} g |", f"| CG, CP from the nose tip | {H['CG_liftoff_mm']:.0f} mm, {H['CP_mm']:.0f} mm |",
                 f"{H['stab_liftoff_cal']:.2f} calibers at liftoff, {H['stab_burnout_cal']:.2f} at burnout", f"| Expected apogee | {H['apogee_m']:.0f} m ({H['apogee_ft']:.0f} ft) |",
                 f"{H['Vmax_m_s']:.0f} m/s (Mach {H['Mach_max']:.2f}), {H['accel_max_g']:.1f} g", f"revision {D['rev']}"):
        assert text in card, text
    assert f"at {H['CG_liftoff_mm']:.0f} mm from the nose tip or further forward (CP is at {H['CP_mm']:.0f} mm)" in notes
    assert f"weighs {H['liftoff_g']:.0f} g at liftoff" in notes and f"({MOTORS['I140W']['apogee_ft']:.0f} ft)" in notes
    assert f"# Design description, revision {D['rev']}" in design and f"| **Liftoff** | **{H['liftoff_g']:.0f} g** |" in design
    f = D['fin']
    assert f"root {f['root']:.0f} mm, tip {f['tip']:.0f} mm, span {f['span']:.0f} mm, leading edge swept back {f['sweep']:.0f} mm, {f['t']} mm thick" in design


def test_parts_list():
    parts = rows('docs/parts.csv'); cost = sum(float(r['qty'])*float(r['unit_usd']) for r in parts)
    assert f"About ${cost:.0f} with everything" in README
    out = subprocess.run([sys.executable, str(R/'out'/'stl_check.py')], capture_output=True, text=True, check=True).stdout
    printed = sum(float(v) for v in re.findall(r'volume ([\d.]+) cm3', out))/16.387
    row = next(r for r in parts if r['item'].startswith('Nose + fin can + sled'))
    assert f"{printed:.1f} in3" in row['item'] and float(row['qty']) == round(printed, 1)
    can = re.search(r'Fin_Can_F370: .*size \[\s*([\d.]+)\s+([\d.]+)\s+([\d.]+)\] mm, ABS ([\d.]+) in3', out).groups()
    a, h, b = (round(float(v)) for v in can[:3])
    assert f"| Fin can | {can[3]} in³ | {a} × {b} × {h} mm |" in README


def test_trade_row_is_the_design():
    f = D['fin']; rod_al = any(r[0] == 'AvBay_Rod_10-24' and float(r[2]) < 3 for r in csv.reader(open(R/'out'/'part_mass.csv')) if len(r) > 3)
    key = [f['span'], f['root'], f['tip'], f['sweep'], f['t'], f['x_from_can_fwd'], float(rod_al)]
    row = [r for r in rows('results/trade_rev3.csv') if [float(r[k]) for k in ('span', 'root', 'tip', 'sweep', 't', 'x_fwd', 'al_rods')] == key]
    assert len(row) == 1
    for a, b in (('liftoff_g', 'liftoff_g'), ('stab0', 'stab_liftoff_cal'), ('stab_wind4', 'stab_wind4_cal'), ('vrail', 'rail_exit_m_s'), ('apogee', 'apogee_m')):
        assert abs(float(row[0][a])-H[b]) < 1e-6, a



def test_6dof_matches_3dof():
    """fly6.m (in progress) against the committed 3-DOF results: the same flight with no roll, and the same apogee in wind."""
    c = [{k: float(v) for k, v in r.items()} for r in rows('results/compare_3dof_6dof.csv')]
    plain = {r['wind_m_s']: r for r in c if not (r['body_lift'] or r['cant1_deg'] or r['cant2_deg'] or r['cant3_deg'])}
    z = plain[0.0]
    assert abs(z['apogee_6dof_m']-H['apogee_m']) < 0.1 and abs(z['Vmax_6dof_m_s']-H['Vmax_m_s']) < 0.01 and abs(z['rail_exit_6dof_m_s']-H['rail_exit_m_s']) < 0.01
    wind = {float(r['wind_m_s']): float(r['apogee_m']) for r in rows('results/wind.csv')}
    assert set(plain) == set(wind)
    for v, r in plain.items():
        assert abs(r['apogee_3dof_m']-wind[v]) < 1e-6, v      # the 3-DOF column is the committed model
        assert abs(r['apogee_6dof_m']-wind[v]) < 0.5, v
        assert abs(r['y_apogee_6dof_m']) < 1e-6, v            # wind in the rail plane keeps the flight in it
    lift, spin, spin_wind, one = c[6], c[7], c[8], c[9]
    assert [lift['wind_m_s'], lift['body_lift'], one['cant1_deg'], one['cant2_deg'], spin['cant3_deg']] == [4, 1, 0.5, 0, 0.5]
    for name, r in (('No wind', z), ('No wind, every fin canted 0.5°', spin), ('4 m/s wind, body lift in the flight', lift),
                    ('4 m/s wind, body lift, every fin canted 0.5°', spin_wind), ('4 m/s wind, body lift, one fin canted 0.5°', one)):
        assert f"| {name} | {r['apogee_6dof_m']:.0f} m | {r['roll_max_Hz']:.1f} Hz | {r['y_apogee_6dof_m']:.1f} m |" in README, name
    assert f"apogee {-lift['x_apogee_6dof_m']:.0f} m upwind of the pad, against {-plain[4.0]['x_apogee_6dof_m']:.0f} m without body lift" in README
    assert f"at most {spin['roll_over_pitch_freq_max']:.2f} of it" in README and spin['roll_over_pitch_freq_max'] < 1


def test_monte_carlo():
    """The Monte Carlo summary, wind limit and README numbers follow from the flights and the wind-limit table (in progress)."""
    f = {k: np.array([float(r[k]) for r in rows('results/mc_flights.csv')]) for k in rows('results/mc_flights.csv')[0]}
    s = {r['quantity']: float(r['value']) for r in rows('results/mc_summary.csv')}
    w = np.array([[float(v) for v in r.values()] for r in rows('results/mc_wind_limit.csv')])
    n = len(f['flight']); close = lambda a, b, tol=2e-5: abs(a-b) <= tol*max(1, abs(b))      # the tables keep 6 significant digits
    assert n == s['flights'] and n % 2 == 0 and list(f['flight']) == list(range(1, n+1))
    for key, sd, lim in (('thrust_factor', .067, 1), ('mass_factor', .02, 1), ('drag_factor', .10, 1), ('cant1_deg', .5, 0), ('rail_tilt_deg', 1, D['rail']['deg']), ('rail_direction_deg', 10, 0)):
        assert np.all(abs(f[key]-lim) <= 3*sd*1.000001) and abs(f[key].std(ddof=1)/sd-1) < 0.1, key      # normal draws, cut off at 3 sigma
    a = f['apogee_m']
    for key, v in (('apogee_mean_m', a.mean()), ('apogee_sd_m', a.std(ddof=1)), ('apogee_p5_m', np.percentile(a, 5)), ('apogee_p50_m', np.percentile(a, 50)), ('apogee_p95_m', np.percentile(a, 95)),
                   ('apogee_min_m', a.min()), ('apogee_max_m', a.max()), ('Vmax_p95_m_s', np.percentile(f['Vmax_m_s'], 95)), ('rail_exit_p5_m_s', np.percentile(f['rail_exit_m_s'], 5)),
                   ('margin_rail_p5_cal', np.percentile(f['margin_rail_cal'], 5)), ('margin_min_min_cal', f['margin_min_cal'].min()), ('share_safe_at_pad_wind', np.mean(f['margin_rail_cal'] >= s['margin_safe_cal'])),
                   ('landing_x_mean_m', f['x_landing_m'].mean()), ('landing_range_p95_m', np.percentile(np.hypot(f['x_landing_m'], f['y_landing_m']), 95)), ('half_sample_apogee_mean_m', a[:n//2].mean())):
        assert close(s[key], v, 1e-4), key
    assert np.all(f['margin_min_cal'] <= f['margin_rail_cal']+1e-6)
    # 95% ellipse of the landing points from their covariance
    xy = np.c_[f['x_landing_m'], f['y_landing_m']]; C = np.cov(xy.T); l, V = np.linalg.eigh(C); k = -2*np.log(.05)
    assert close(s['ellipse95_half_long_m'], np.sqrt(k*l[1]), 1e-3) and close(s['ellipse95_half_short_m'], np.sqrt(k*l[0]), 1e-3)
    q = xy-xy.mean(0); inside = np.mean(np.einsum('ij,jk,ik->i', q, np.linalg.inv(C), q) <= k)
    assert abs(s['ellipse95_share_inside']-inside) < 2.5/n and abs(inside-.95) < .03
    # wind limit: the share of safe flights falls with the wind, and the safe wind is where it crosses 95%
    for L, key in ((1.83, 'safe_wind_rail_1p83_m_s'), (2.44, 'safe_wind_rail_2p44_m_s')):
        t = w[w[:, 0] == L]; assert len(t) and np.all(np.diff(t[:, 2]) <= 0) and t[0, 2] == 1
        j = np.argmax(t[:, 2] < .95); safe = t[j-1, 1]+(t[j, 1]-t[j-1, 1])*(t[j-1, 2]-.95)/(t[j-1, 2]-t[j, 2])
        assert close(s[key], safe, 1e-3), key
        assert s[key.replace('_m_s', '_cp20mm_m_s')] < s[key.replace('_m_s', '_cp10mm_m_s')] < s[key]
    t = w[(w[:, 0] == 1.83) & (w[:, 1] == s['wind_pad_m_s'])][0]; assert close(t[2], s['share_safe_at_pad_wind'])
    assert s['safe_wind_rail_1p83_m_s'] < s['safe_wind_rail_2p44_m_s']
    # doubling the flights moves the answers little
    assert abs(s['half_sample_apogee_mean_m']/s['apogee_mean_m']-1) < .01 and abs(s['half_sample_safe_wind_m_s']-s['safe_wind_rail_1p83_m_s']) < .25
    # one input at a time: the design flight is the first row, and each input moves the flight both ways
    o = rows('results/mc_sensitivity.csv'); assert o[0]['input'] == 'design' and close(float(o[0]['apogee_m']), s['design_apogee_m'])
    assert len(o) == 19 and all(o[i]['input'] == o[i+1]['input'] and (int(o[i]['sigmas']), int(o[i+1]['sigmas'])) == (1, -1) for i in range(1, 19, 2))
    # the README rows are these numbers
    for row in (f"| Apogee | mean {s['apogee_mean_m']:.0f} m, standard deviation {s['apogee_sd_m']:.0f} m; 9 in 10 flights between {s['apogee_p5_m']:.0f} and {s['apogee_p95_m']:.0f} m |",
                f"| Max speed | mean {s['Vmax_mean_m_s']:.0f} m/s, 95th percentile {s['Vmax_p95_m_s']:.0f} m/s |",
                f"95% ellipse {2*s['ellipse95_half_long_m']:.0f} m by {2*s['ellipse95_half_short_m']:.0f} m, centred {s['landing_x_mean_m']:.0f} m downwind; 95% of flights within {s['landing_range_p95_m']:.0f} m of the pad |",
                f"| Minimum stability margin | mean {s['margin_rail_mean_cal']:.2f} cal, 5th percentile {s['margin_rail_p5_cal']:.2f} cal, lowest {s['margin_min_min_cal']:.2f} cal; {100*s['share_safe_at_pad_wind']:.1f}% of flights keep 0.5 cal |",
                f"| Highest safe wind, 1.83 m rail | {s['safe_wind_rail_1p83_m_s']:.1f} m/s |", f"| Highest safe wind, 2.44 m rail | {s['safe_wind_rail_2p44_m_s']:.1f} m/s |",
                f"| {n:,} flights, {s['wind_pad_m_s']:g} m/s at the pad | Result |",
                f"lands {s['design_x_landing_m']:.0f} m downwind, against {s['design_x_landing_constant_wind_m']:.0f} m with",
                f"to {s['safe_wind_rail_1p83_cp10mm_m_s']:.1f} m/s on the 1.83 m rail and {s['safe_wind_rail_2p44_cp10mm_m_s']:.1f} m/s on the 2.44 m rail, and 20 mm to {s['safe_wind_rail_1p83_cp20mm_m_s']:.1f} and {s['safe_wind_rail_2p44_cp20mm_m_s']:.1f} m/s",
                f"a mean apogee of {s['half_sample_apogee_mean_m']:.0f} m and a safe wind of {s['half_sample_safe_wind_m_s']:.1f} m/s"):
        assert row in README, row
    assert s['share_min_margin_at_rail'] == 1 and 'in every flight it is the margin leaving the rail' in README
    assert f"At 4 m/s, {100*w[(w[:, 0] == 1.83) & (w[:, 1] == 4)][0, 2]:.1f}% of the flights keep 0.5 calibers on the 1.83 m rail and {100*w[(w[:, 0] == 2.44) & (w[:, 1] == 4)][0, 2]:.1f}% on the 2.44 m rail." in README
    # wind limits: below the safe wind of each rail, also with a 10 mm spread on the centre of pressure (our own estimate)
    assert 2.5 <= s['safe_wind_rail_1p83_cp10mm_m_s'] <= s['safe_wind_rail_1p83_m_s'] and 3 <= s['safe_wind_rail_2p44_cp10mm_m_s'] <= s['safe_wind_rail_2p44_m_s']
    assert 'The wind limit is 2.5 m/s on the 1.83 m rail and 3 m/s on the 2.44 m rail.' in README and 'The 10 mm is our own estimate, not a published value' in README
    assert '| too little: fly in 2.5 m/s or less on the 1.83 m rail and 3 m/s or less on the 2.44 m rail (see the Monte Carlo flight study) |' in README
    card = (R/'docs'/'flight_card.md').read_text(encoding='utf-8'); notes = (R/'docs'/'L1_certification.md').read_text(encoding='utf-8'); design = (R/'docs'/'design.md').read_text(encoding='utf-8')
    assert '| Wind limit for this rocket | 2.5 m/s (5.6 mph) on a 1.83 m rail, 3 m/s (6.7 mph) on a 2.44 m rail |' in card and abs(2.5/0.44704-5.6) < 0.05 and abs(3/0.44704-6.7) < 0.05
    cp10 = f"{s['safe_wind_rail_1p83_cp10mm_m_s']:.1f} m/s and {s['safe_wind_rail_2p44_cp10mm_m_s']:.1f} m/s"
    assert 'Wind 2.5 m/s (5.6 mph) or less on a 1.83 m rail, 3 m/s (6.7 mph) or less on a 2.44 m rail:' in notes and f"95% of the flights keep 0.5 calibers leaving the rail up to {cp10}." in notes
    assert f"only up to {s['safe_wind_rail_1p83_m_s']:.1f} m/s on the 1.83 m rail and {s['safe_wind_rail_2p44_m_s']:.1f} m/s on the 2.44 m rail, and up to {s['safe_wind_rail_1p83_cp10mm_m_s']:.1f} and {s['safe_wind_rail_2p44_cp10mm_m_s']:.1f} m/s with our own estimate of 10 mm" in design
    assert 'Fly in 2.5 m/s or less on the 1.83 m rail and 3 m/s or less on the 2.44 m rail, and ask for the longer rail' in design


def test_monte_carlo_cp_cases():
    """The safe winds with the Fluent centre of pressure are the README's, and the table the reader takes agrees with itself (in progress)."""
    s = {r['quantity']: float(r['value']) for r in rows('results/mc_summary.csv')}
    c = {(r['cp'], float(r['rail_m'])): float(r['safe_wind_m_s']) for r in rows('results/mc_cp_cases.csv')}
    fluent = sorted({k[0] for k in c} - {'aero.m'}); assert len(c) == 6 and len(fluent) == 2
    for L, key in ((1.83, 'safe_wind_rail_1p83_m_s'), (2.44, 'safe_wind_rail_2p44_m_s')):
        assert abs(c['aero.m', L]-s[key]) <= 2e-5*s[key]                        # the same flights and rule as the study
        assert c[fluent[0], L] == c[fluent[1], L] > c['aero.m', L]              # the same for both: set where the flights pass the last Fluent angle
    assert c[fluent[0], 1.83] < c[fluent[0], 2.44]
    assert f"With it the safe wind is {c[fluent[0], 1.83]:.1f} m/s on the 1.83 m rail and {c[fluent[0], 2.44]:.1f} m/s on the 2.44 m rail" in README
    assert 'The wind limits stay at 2.5 and 3 m/s and still use `aero.m`.' in README and 2.5 < c[fluent[0], 1.83] and 3 < c[fluent[0], 2.44]
    # what matlab/cp_table.m checks when it reads the Fluent table: Xcp = -M/N to 0.5 mm, and 4 to 18 deg on the medium mesh
    t = rows('fluent/aoa_table.csv'); a = []
    for r in t:
        if r['Xcp_mm']: assert abs(-1e3*float(r['M_nose_Nm'])/float(r['N_N'])-float(r['Xcp_mm'])) < 0.5
        if r['Xcp_mm'] and (r['mesh'], r['turbulence_model'], r['roll_deg']) == ('medium', 'k-omega SST', '0'): a.append(float(r['alpha_deg']))
    assert sorted(a) == [4, 8, 13.748, 18] and 'Fluent ran up to 18°' in README
