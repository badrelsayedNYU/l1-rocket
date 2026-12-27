"""Draws every chart in ../figures from the CSVs in ../results, ../ansys and ../fluent."""
import csv, json, os, sys
import numpy as np, matplotlib.pyplot as plt, matplotlib.tri as mtri
from scipy.integrate import solve_ivp
from scipy.optimize import brentq
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); import house_style as hs
R = os.path.dirname(H); T = hs.TOL_MUTED; O = dict(blue=T['indigo'], vermillion=T['wine'], orange=T['teal'], green=T['green'], black=hs.REFERENCE); d = json.load(open(f'{R}/design.json')); hs.use('web')
BOX = dict(fc='white', ec='none', pad=1.5)

def table(p):
    with open(f'{R}/{p}') as f: rows = list(csv.DictReader(f))
    out = {}
    for k in rows[0]:
        v = [r[k] for r in rows]
        try: out[k] = np.array(v, float)
        except ValueError: out[k] = np.array(v)
    return out
out = lambda fig, n: hs.save(fig, f'{R}/figures/{n}')

def outline(ax):
    D, L, f = d['D']/2, d['nose']['L'], d['fin']; x = np.linspace(0, L, 200); t = np.arccos(1-2*x/L); r = D*np.sqrt(np.maximum(t-np.sin(2*t)/2, 0)/np.pi)
    x0 = L+d['payload_L']+d['band_L']+d['booster_L']; e = x0+d['fincan']['L']; xf = x0+f['x_from_can_fwd']
    X = np.r_[x, e]; Y = np.r_[r, D]; ax.fill(np.r_[X, X[::-1]], np.r_[Y, -Y[::-1]], fc='#EDEDED', ec='black', lw=.9, zorder=2)
    for s, k in ((1, 1), (-1, .5)):      # side view: one fin in the page, two at 60 degrees behind it
        ax.fill([xf, xf+f['sweep'], xf+f['sweep']+f['tip'], xf+f['root']], np.array([D*(k if k < 1 else 1), k*(D+f['span']), k*(D+f['span']), D*(k if k < 1 else 1)])*s, fc='#8FA3CC', ec='black', lw=.9, zorder=3)
    for q in (L, L+d['payload_L'], L+d['payload_L']+d['band_L'], x0): ax.plot([q, q], [-D, D], 'k', lw=.6, zorder=3)

m = table('results/motors.csv'); i = list(m['motor']).index('H100W'); g = lambda k: float(m[k][i])
fig, ax = plt.subplots(figsize=(7, 2.5)); outline(ax)
for x, n, c, mk, y in ((g('CG_liftoff_mm'), f"CG at liftoff {g('CG_liftoff_mm'):.0f} mm", O['blue'], 'o', 72), (g('CG_burnout_mm'), f"CG at burnout {g('CG_burnout_mm'):.0f} mm", O['green'], 's', -72), (g('CP_mm'), f"CP {g('CP_mm'):.0f} mm", O['vermillion'], 'D', 72)):
    ax.plot(x, 0, mk, color=c, ms=7, mec='black', zorder=6); ax.plot([x, x], [0, y*.82], color=c, lw=1, zorder=5)
    ax.text(x+(6 if 'CP' in n else -6), y, n, ha='left' if 'CP' in n else 'right', va='center', color=c, fontweight='bold', zorder=7) if 'CP' not in n else ax.text(x-25, 98, n, ha='center', va='center', color=c, fontweight='bold', zorder=7)
ax.set(aspect='equal', xlim=(-25, 1150), ylim=(-(d['D']/2+d['fin']['span'])-16, d['D']/2+d['fin']['span']+18), xlabel='Distance from the nose tip, mm', ylabel='Height, mm'); ax.grid(False)
out(fig, 'stability')

f = table('results/flight_H100W.csv'); tb = 2.35
fig, ax = plt.subplots(1, 2, figsize=(7, 2.9))
ax[0].plot(f['t_s'], f['z_m'], color=O['blue']); ax[0].set(xlabel='Time, s', ylabel='Altitude above the pad, m', ylim=(0, 1000))
ax[0].annotate(f"apogee {g('apogee_m'):.0f} m ({g('apogee_ft'):.0f} ft)\nat {f['t_s'][-1]:.1f} s", (f['t_s'][-1], f['z_m'][-1]), (12.4, 380), ha='right', bbox=BOX, arrowprops=dict(arrowstyle='-', lw=.7))
k = f['V_m_s'].argmax(); ax[1].plot(f['t_s'], f['V_m_s'], color=O['vermillion']); ax[1].set(xlabel='Time, s', ylabel='Speed, m/s', ylim=(0, 190))
ax[1].annotate(f"{g('Vmax_m_s'):.0f} m/s, Mach {g('Mach_max'):.2f}", (f['t_s'][k], f['V_m_s'][k]), (5, 168), va='center', bbox=BOX, arrowprops=dict(arrowstyle='-', lw=.7))
out(fig, 'flight')

w = table('results/wind.csv'); fig, ax = plt.subplots(1, 2, figsize=(7, 2.8))
ax[0].plot(w['wind_m_s'], w['x_landing_m'], '-o', color=O['blue'], label='landing, Chute Release at 150 m'); ax[0].plot(w['wind_m_s'], w['x_landing_chute_at_apogee_m'], '-.^', color=O['vermillion'], label='landing, chute at apogee'); ax[0].plot(w['wind_m_s'], w['x_apogee_m'], '--s', color=O['orange'], label='apogee'); ax[0].legend(loc='upper left')
ax[0].set(xlabel='Wind, m/s', ylabel='Distance downwind of the pad, m', ylim=(-300, 1900))
ax[1].plot(w['wind_m_s'], w['AoA_rail_exit_deg'], '-o', color=O['green']); ax[1].set(xlabel='Wind, m/s', ylabel='Angle of attack at rail exit, deg'); out(fig, 'wind')

rl = table('results/rail.csv'); fig, ax = plt.subplots(figsize=(5.2, 3.1))
for L, st, cc in ((1.83, '-o', O['blue']), (2.44, '--s', O['vermillion'])):
    k = rl['rail_m'] == L; ax.plot(rl['wind_m_s'][k], rl['margin_cal'][k], st, color=cc, label=f"{L:g} m rail, leaves at {rl['rail_exit_m_s'][k][0]:.1f} m/s")
ax.axhline(0, color=O['black'], lw=.8); ax.text(.15, .06, 'neutral', bbox=BOX); ax.legend(loc='upper right')
ax.set(xlabel='Crosswind, m/s', ylabel='Stability margin leaving the rail, calibers', xlim=(0, 8.2)); out(fig, 'rail_margin')

c = table('results/drag.csv'); fig, ax = plt.subplots(figsize=(5, 3.1))
ax.plot(c['M'], c['CDoff'], '-', color=O['blue']); ax.plot(c['M'], c['CDon'], '--', color=O['vermillion']); ax.axvline(g('Mach_max'), color=hs.GREY, lw=.8, ls=':')
lead = dict(arrowstyle='-', lw=.7)      # names sit in empty space with a short leader, never on a curve
ax.annotate('coasting', (.2, np.interp(.2, c['M'], c['CDoff'])), (.2, .70), color=O['blue'], ha='center', arrowprops=dict(lead, color=O['blue'])); ax.annotate('motor burning', (.2, np.interp(.2, c['M'], c['CDon'])), (.2, .535), color=O['vermillion'], ha='center', va='top', arrowprops=dict(lead, color=O['vermillion'])); ax.text(g('Mach_max')-.012, .77, f"H100W peak, M = {g('Mach_max'):.2f}", ha='right', va='center')
ax.set(xlabel='Mach number', ylabel='Drag coefficient on body area (dimensionless)', xlim=(0, .85), ylim=(.5, .8)); out(fig, 'drag')

t = table('results/flutter_tn4197.csv'); s = table('ansys/section_flutter.csv'); j = s['clamp'] == 'web_f'
fig, ax = plt.subplots(figsize=(5.4, 3.3)); ax.plot(t['t_mm'], t['V_flutter_m_s'], color=O['blue']); ax.text(5.05, np.interp(5.05, t['t_mm'], t['V_flutter_m_s'])-90, 'NACA TN 4197', color=O['blue'], bbox=BOX)
lo = min(s['V_flutter_m_s'][j].min(), s['V_divergence_m_s'][j].min()); ax.plot(d['fin']['t'], lo, 'D', color=O['vermillion'], mec='black', ms=6, zorder=5)
ax.annotate(f"Ansys modes + Theodorsen\n{lo:.0f} m/s at {d['fin']['t']:g} mm", (d['fin']['t'], lo), (2.55, 530), bbox=BOX, arrowprops=dict(arrowstyle='-', lw=.7))
for v, n, st in ((g('Vmax_m_s'), 'H100W top speed', '--'), (m['Vmax_m_s'].max(), 'I140W top speed', ':')): ax.axhline(v, color=O['black'], ls=st); ax.text(5.95, v+9, f'{n}, {v:.0f} m/s', ha='right', bbox=dict(BOX, pad=.5))
ax.set(xlabel='Fin thickness, mm', ylabel='Speed, m/s', xlim=(2.5, 6), ylim=(0, 720)); out(fig, 'flutter')

q = table('ansys/fin_modes.csv'); fr = [q[f'f{n}_Hz'][1] for n in (1, 2, 3)]; fig, ax = plt.subplots(1, 3, figsize=(7, 2.5), sharey=True)
for n in range(3):
    z = np.loadtxt(f'{R}/ansys/mode{n+1}.csv', delimiter=','); x, y, u = z[:, 1], z[:, 2], z[:, 3]; u = u/np.abs(u).max()*np.sign(u[np.abs(u).argmax()])
    T = mtri.Triangulation(x, y); cs = ax[n].tricontourf(T, u, np.linspace(-1, 1, 21), cmap=hs.CMAP_DIVERGING); T2 = mtri.Triangulation(x, y, T.triangles); T2.set_mask((y[T.triangles].mean(1) < 36) | mtri.TriAnalyzer(T).get_flat_tri_mask(.02)); ax[n].tricontour(T2, u, [0], colors='black', linewidths=.7)
    ax[n].set(aspect='equal', xlabel='Chordwise, mm'); ax[n].set_title(f'Mode {n+1}, {fr[n]:.0f} Hz'); ax[n].grid(False)
ax[0].set_ylabel('From body axis, mm'); fig.colorbar(cs, ax=ax, label='Out-of-plane motion\n(dimensionless)', shrink=.8, ticks=[-1, 0, 1]); out(fig, 'fin_modes')

def cone(M1, half, gm=1.4):
    """Taylor-Maccoll surface pressure coefficient for a cone of given half angle (rad)."""
    def shoot(b, full=False):
        Mn = M1*np.sin(b); de = np.arctan(2/np.tan(b)*(Mn**2-1)/(M1**2*(gm+np.cos(2*b))+2)); M2 = np.sqrt((1+.2*Mn**2)/(gm*Mn**2-.2))/np.sin(b-de)
        V = (2/(.4*M2**2)+1)**-.5
        def rhs(th, y):
            a = (gm-1)/2*(1-y[0]**2-y[1]**2); return [y[1], (y[1]**2*y[0]-a*(2*y[0]+y[1]/np.tan(th)))/(a-y[1]**2)]
        hit = lambda th, y: y[1]; hit.terminal = True
        s = solve_ivp(rhs, (b, 1e-3), [V*np.cos(b-de), -V*np.sin(b-de)], events=hit, rtol=1e-9, atol=1e-11)
        if not full: return s.t[-1]-half
        Vc = s.y[0, -1]; Mc = np.sqrt(2/(.4*(1/Vc**2-1))); p2 = 1+2*gm/(gm+1)*(Mn**2-1); p = p2*((1+.2*M2**2)/(1+.2*Mc**2))**3.5; return (p-1)/(.5*gm*M1**2)
    b = brentq(shoot, np.arcsin(1/M1)+1e-5, 1.1); return shoot(b, True)
assert abs(cone(2, np.radians(10))-.104) < .004        # about 0.104 in the NACA 1135 cone charts

if os.path.exists(f'{R}/fluent/nose_cd.csv'):
    r = [x for x in csv.reader(open(f'{R}/fluent/nose_cd.csv'))]; fig, ax = plt.subplots(1, 2, figsize=(7, 3.1)); half = np.arctan(d['D']/2/d['nose']['L'])
    for n, lab, cc, st in (('vk', 'von Karman (this rocket)', O['blue'], '-o'), ('ogive', 'tangent ogive', O['orange'], '--s'), ('cone', 'cone', O['green'], '-.^')):
        a = np.array(sorted([float(v) for v in x[1:5]] for x in r if x[0] == n))
        if len(a): ax[0].plot(a[:, 0], a[:, 1], st, color=cc, label=lab); ax[1].plot(a[:, 0], a[:, 3], st, color=cc)
    Mx = np.linspace(1.15, 2, 18); ax[0].plot(Mx, [cone(v, half) for v in Mx], color='black', lw=1.6, alpha=.55, label='cone, exact (Taylor-Maccoll)')
    ax[0].legend(loc='upper left', fontsize=7.5); ax[0].set(xlabel='Mach number', ylabel='Pressure drag coefficient (dimensionless)', ylim=(-.01, .16)); ax[1].set(xlabel='Mach number', ylabel='Drag coefficient, pressure + friction\n(dimensionless)', ylim=(0, .18)); out(fig, 'nose_drag')

if os.path.exists(f'{R}/results/mach_vk_1.2.csv'):
    fig, ax = plt.subplots(2, 1, figsize=(7, 5.0), sharex=True); t = np.linspace(0, np.pi, 200); L = d['nose']['L']; xn = L/2*(1-np.cos(t)); yn = d['D']/2*np.sqrt(np.maximum(t-np.sin(2*t)/2, 0)/np.pi)
    for a, mm in zip(ax, (0.5, 1.2)):
        x, y, M = np.loadtxt(f'{R}/results/mach_vk_{mm}.csv', delimiter=',').T; x, y = x*1e3, y*1e3; col = np.unique(x.round(4), return_inverse=True)[1]; n = np.bincount(col).min()     # the mesh is columns of constant x
        G = np.array([np.where(col == c)[0][np.argsort(y[col == c])][:n] for c in range(col.max()+1)]); X, Y, M = x[G], y[G], M[G]
        if mm < 1: cm, nm = hs.cmap(), plt.Normalize(.45, .55); lv = np.linspace(.45, .55, 41)
        else: cm, nm = hs.mach_split(1.4, 1.2, vmin=.8); lv = np.linspace(.8, 1.4, 61)
        cs = a.contourf(X, Y, M, lv, cmap=cm, norm=nm, extend="both")
        if mm > 1:
            a.contour(X, Y, M, [1], colors=hs.KEY_LINE, linewidths=1.2).set(path_effects=hs.key_line()); a.annotate('M = 1, at the edge of the\nboundary layer', (420, 30), (420, 85), ha='center', bbox=BOX, arrowprops=dict(arrowstyle='-', lw=.7), zorder=6)
        a.fill_between(np.r_[xn, 900], np.r_[yn, d['D']/2], color='#DDDDDD', ec='black', lw=.8, zorder=4)
        a.set(aspect='equal', xlim=(-100, 500), ylim=(0, 200), ylabel='Radius, mm'); a.grid(False); a.set_title(f'Free stream Mach {mm}')
        fig.colorbar(cs, ax=a, label='Mach number', shrink=.85, ticks=[.45, .5, .55] if mm < 1 else [.8, 1, 1.2, 1.4])
    ax[1].set_xlabel('Distance from the nose tip, mm'); out(fig, 'nose_mach')

if os.path.exists(f'{R}/results/mc_summary.csv'):
    # Monte Carlo study (in progress). Okabe-Ito colours: one strong colour for the result, grey for the rest, names next to the lines.
    OI = hs.OKABE_ITO; s = dict(zip(*[table('results/mc_summary.csv')[k] for k in ('quantity', 'value')])); f = table('results/mc_flights.csv'); n = int(s['flights'])
    fig, ax = plt.subplots(1, 2, figsize=(7, 3.9), gridspec_kw=dict(width_ratios=(1, 1.5)))
    ax[0].hist(f['apogee_m'], bins=np.arange(np.floor(f['apogee_m'].min()/25)*25, f['apogee_m'].max()+25, 25), color='#BDBDBD', ec='white', lw=.4)
    top = ax[0].get_ylim()[1]*1.42; ax[0].set(ylim=(0, top), xlabel='Apogee above the pad, m', ylabel=f'Flights of {n:,} in each 25 m')
    ax[0].plot([s['apogee_p5_m'], s['apogee_p95_m']], [top*.80]*2, '-|', color=OI['blue'], lw=2, ms=9, mew=2)
    ax[0].text((s['apogee_p5_m']+s['apogee_p95_m'])/2, top*.83, f"9 in 10 flights:\n{s['apogee_p5_m']:.0f} to {s['apogee_p95_m']:.0f} m", color=OI['blue'], ha='center', va='bottom', fontweight='bold')
    ax[0].axvline(s['design_apogee_m'], color='black', lw=.9, ls='--', ymax=.70); ax[0].text(s['design_apogee_m'], top*.715, f"design {s['design_apogee_m']:.0f} m", ha='center', va='bottom', bbox=BOX)
    a, b, th = s['ellipse95_half_long_m'], s['ellipse95_half_short_m'], np.radians(s['ellipse95_angle_deg']); t = np.linspace(0, 2*np.pi, 200)
    ex = s['landing_x_mean_m']+a*np.cos(t)*np.cos(th)-b*np.sin(t)*np.sin(th); ey = s['landing_y_mean_m']+a*np.cos(t)*np.sin(th)+b*np.sin(t)*np.cos(th)
    ax[1].plot(f['x_landing_m'], f['y_landing_m'], '.', color='#9E9E9E', ms=3.5, mew=0, zorder=2); ax[1].plot(ex, ey, color=OI['blue'], lw=1.8, zorder=3)
    ax[1].plot(0, 0, '^', color='black', ms=7, zorder=4); ax[1].annotate('pad', (0, 0), (0, -9), textcoords='offset points', ha='center', va='top')
    x0 = min(0, f['x_landing_m'].min()); x1 = max(ex.max(), f['x_landing_m'].max()); y0 = min(ey.min(), f['y_landing_m'].min()); y1 = max(ey.max(), f['y_landing_m'].max()); p = .06*max(x1-x0, y1-y0)
    ax[1].set_aspect('equal', adjustable='datalim'); ax[1].set(xlim=(x0-p, x1+p), ylim=(y0-p, y1+p+.24*(y1-y0+2*p)))      # head room for the label
    ax[1].set(xlabel=f"Distance downwind of the pad, m\n(wind {s['wind_pad_m_s']:g} m/s at the pad, blowing to the right)", ylabel='Distance across the wind, m')
    ax[1].text(.55, .97, f"95% of landings fall in this ellipse:\n{2*a:.0f} m by {2*b:.0f} m, centred {s['landing_x_mean_m']:.0f} m downwind", transform=ax[1].transAxes, color=OI['blue'], ha='center', va='top', fontweight='bold', bbox=BOX)
    hs.panel_labels(ax, loc=(.025, .975)); fig.tight_layout(); out(fig, 'mc_flights')

    w = table('results/mc_wind_limit.csv'); fig, ax = plt.subplots(figsize=(5.6, 3.4))
    for L, key, cc, st, dy in ((2.44, 'safe_wind_rail_2p44_m_s', hs.GREY, '--', 1), (1.83, 'safe_wind_rail_1p83_m_s', OI['blue'], '-', -1)):
        k = w['rail_m'] == L; x, y = w['wind_m_s'][k], 100*w['share_safe'][k]; ax.plot(x, y, st, color=cc, lw=1.8 if L < 2 else 1.2, zorder=3)
        ax.plot(s[key], 95, 'o' if L < 2 else 's', color=cc, mec='black', ms=6, zorder=5)
        yl = 60 if L < 2 else 50; xl = np.interp(yl, y[::-1], x[::-1])
        ax.text(xl+dy*.22, yl, f"{L:g} m rail\n95% up to {s[key]:.1f} m/s", color=cc, ha='right' if dy < 0 else 'left', va='center', fontweight='bold' if L < 2 else 'normal', bbox=BOX)
    ax.axhline(95, color='black', lw=.7); ax.text(.1, 93.5, '95% of flights', va='top', bbox=BOX)
    ax.axvline(2.5, color=OI['blue'], lw=1.1, ls=':', ymax=.47); ax.text(2.4, 30, '1.83 m rail\nwind limit 2.5 m/s', color=OI['blue'], ha='right', va='center', bbox=BOX)
    ax.axvline(3, color=hs.GREY, lw=1.1, ls=':', ymax=.47); ax.text(3.1, 9, '2.44 m rail\nwind limit 3 m/s', color=hs.GREY, ha='left', va='center', bbox=BOX)
    ax.set(xlabel='Wind at the pad, m/s', ylabel=f"Flights that keep {s['margin_safe_cal']:g} calibers leaving the rail, %", xlim=(0, 8), ylim=(0, 105)); out(fig, 'mc_wind_limit')

if os.path.exists(f'{R}/fluent/aoa_margin.csv'):
    # Angle-of-attack runs (in progress): one strong colour for Fluent, grey for the estimates, names next to the lines.
    sys.path.insert(0, f'{R}/fluent'); import aoa_margin as am
    w = table('fluent/aoa_margin.csv'); C = hs.OKABE_ITO['blue']; fig, ax = plt.subplots(figsize=(5.8, 3.6)); a = np.linspace(0, 20, 81)
    s = (w['mesh'] == 'medium') & (w['turbulence_model'] == 'k-omega SST') & (w['roll_deg'] == 0); tr = w['turbulence_model'] == 'Transition SST'; X, M = w['alpha_deg'], w['margin_fluent_cal']
    ax.plot(a, [am.readme_margin(v) for v in np.radians(a)], '-', color=hs.GREY, lw=1.2); ax.plot(X[s], w['margin_crossflow_data_cal'][s], '--s', color=hs.GREY, lw=1.2, ms=4.5)
    ax.plot(X[s], M[s], '-o', color=C, lw=1.8, ms=5.5, zorder=4); ax.plot(X[tr], M[tr], 'D', color=C, mfc='white', mew=1.6, ms=7, zorder=5)
    ax.text(10.6, 2.12, 'Fluent, fully turbulent', color=C, fontweight='bold', va='center'); ax.annotate('Fluent, transition\nmodel', (X[tr][0], M[tr][0]), (12.6, .97), color=C, fontweight='bold', ha='center', va='center', arrowprops=dict(arrowstyle='-', lw=.7, color=C, shrinkB=5))
    ax.text(18.3, 1.0, 'Fluent fins,\nbody from\ncrossflow data', color=hs.GREY, ha='left', va='center'); ax.text(5.2, 1.12, 'aero.m', color=hs.GREY, ha='right', va='center')
    ax.set(xlabel='Angle of attack, deg', ylabel='Stability margin leaving the rail, calibers', xlim=(0, 22.5), ylim=(0, 2.4), xticks=range(0, 21, 4)); out(fig, 'aoa_margin')
