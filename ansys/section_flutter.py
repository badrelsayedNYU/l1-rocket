"""Cross-check on TN 4197: two-degree-of-freedom Theodorsen flutter of the 75%-span section, driven by the Ansys fin frequencies.
Uniform flat plate, so the section CG sits at mid-chord (x_alpha = 0) and r_alpha^2 = 1/3 about it. Incompressible strip theory.
shortcut: swept low-aspect-ratio fin treated as one 2D section, use a doublet-lattice model if the margin ever drops below about 2."""
import numpy as np, json, csv, os
from scipy.special import hankel2
here = os.path.dirname(os.path.abspath(__file__)); D0 = json.load(open(os.path.join(here, '..', 'design.json'))); d = D0['fin']
C = lambda k: hankel2(1, k)/(hankel2(1, k)+1j*hankel2(0, k))
rho_s, rho = D0['abs_g_cc']*1e3, 1.2

def flutter(fh, fa, a, c, t, xa=None):
    """V-g method. a = elastic axis aft of mid-chord in semichords. Returns flutter and divergence speeds, m/s (inf if none)."""
    b = c/2; m = rho_s*t*c; mu = m/(np.pi*rho*b*b); xa = -a if xa is None else xa; r2 = 1/3+xa*xa
    wh, wa = 2*np.pi*fh, 2*np.pi*fa
    ks = np.geomspace(3, 0.01, 4000); pts = []
    for k in ks:
        ck = C(k)
        lh = 1-2j*ck/k; la = -a-1j/k-2*ck/k**2-2j*(.5-a)*ck/k
        mh = -a+(a+.5)*2j*ck/k; ma = 1/8+a*a-1j*(.5-a)/k+(a+.5)*(2*ck/k**2+2j*(.5-a)*ck/k)
        # -w^2 [M + A/mu] q + K q = 0 (h/b, alpha), lift from Theodorsen with e^{iwt}
        M = np.array([[1, xa], [xa, r2]])+np.array([[lh, la], [mh, ma]])/mu
        K = np.diag([(wh/wa)**2, r2])
        lam = np.linalg.eigvals(np.linalg.solve(K, M))      # (1+ig) wa^2/w^2
        pts.append([(wa/np.sqrt(l.real)*b/k if l.real > 0 else np.nan, l.imag/l.real) for l in sorted(lam, key=lambda z: z.real)])
    p = np.array(pts); V = np.inf
    for j in range(2):
        v, g = p[:, j, 0], p[:, j, 1]
        i = np.where((g[:-1] < 0) & (g[1:] >= 0))[0]
        if len(i): V = min(V, np.nanmin(v[i]))
    return V, b*wa*np.sqrt(mu*r2/(1+2*a)) if a > -.5 else np.inf

if __name__ == '__main__':
    # sanity: high mass ratio, x_alpha = 0.2, well separated frequencies against the Theodorsen-Garrick estimate
    mu = rho_s*.02*.2/(np.pi*rho*.01); r2 = 1/3+.04
    tg = .1*2*np.pi*100*np.sqrt(mu*r2/(2*(.5-.2+.2))); v = flutter(5, 100, -.2, .2, .02)[0]
    print(f'check: V-g {v:.0f} m/s, Theodorsen-Garrick estimate {tg:.0f} m/s'); assert .7 < v/tg < 1.4
    c = (d['root']-(d['root']-d['tip'])*.75)/1e3; rows = []
    for case in csv.DictReader(open(os.path.join(here, 'fin_modes.csv'))):
        if not case['case'].endswith('_f'): continue
        for a in (-.2, 0, .2):
            f, dv = flutter(float(case['f1_Hz']), float(case['f2_Hz']), a, c, d['t']/1e3); rows.append([case["case"], a, f"{f:.0f}", f"{dv:.0f}"]); print(rows[-1])
    csv.writer(open(os.path.join(here, 'section_flutter.csv'), 'w', newline='')).writerows([['clamp', 'elastic_axis_semichords_aft_of_midchord', 'V_flutter_m_s', 'V_divergence_m_s']]+rows)
    m = np.loadtxt(os.path.join(here, 'mode2.csv'), delimiter=','); tip = m[m[:, 2] > m[:, 2].max()-.5]
    print('mode 2 along the tip chord, x and uz:', [(round(x), round(u, 1)) for x, u in tip[np.argsort(tip[:, 1])][::4, [1, 3]]] if len(tip) else None)
