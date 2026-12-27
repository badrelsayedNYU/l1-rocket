"""Stability margin at angle of attack from the Fluent forces in aoa_table.csv and aoa_carryover.csv, beside matlab/aero.m and published crossflow data.

Writes aoa_margin.csv. Margins are in calibers of the 57.404 mm body, about the CG at rail exit.
"""
import csv, json, os
import numpy as np
H = os.path.dirname(os.path.abspath(__file__)); d = json.load(open(f'{H}/../design.json'))
D = d['D']; A = np.pi*D**2/4; CG = 801.4                 # mm; CG as the forward rail button leaves the 1.83 m rail
RHO = 1.2077                                             # kg/m3, 120 m and 15 C
ETA, CDN = 0.76, 1.2                                     # Jorgensen, NASA TN D-6996 (1973): finite-length factor read off fig. 4 at L/D = 19; laminar crossflow drag

L, r, f = d['nose']['L'], D/2, d['fin']; x0 = L+d['payload_L']+d['band_L']+d['booster_L']; xf = x0+f['x_from_can_fwd']; Lt = x0+d['fincan']['L']
x = np.linspace(0, L, 20001); t = np.arccos(1-2*x/L); w = 2*r*np.sqrt(np.maximum(t-np.sin(2*t)/2, 0)/np.pi); mid = lambda y: float(np.sum((y[1:]+y[:-1])/2*np.diff(x)))
Ap = mid(w)+D*(Lt-L); Xp = (mid(w*x)+D*(Lt-L)*(Lt+L)/2)/Ap; Xn = L/2      # side area, its centroid, nose centre of pressure

def readme_margin(al):
    """matlab/aero.m: Barrowman nose and fins plus Galejs body lift."""
    Lf = np.hypot(f['sweep']+f['tip']/2-f['root']/2, f['span']); s = f['root']+f['tip']
    CF = (1+r/(f['span']+r))*4*f['n']*(f['span']/D)**2/(1+np.sqrt(1+(2*Lf/s)**2)); XF = xf+f['sweep']/3*(s+f['tip'])/s+(s-f['root']*f['tip']/s)/6
    k = 1.1*Ap/A*np.sin(al); return ((2*Xn+CF*XF+k*Xp)/(2+CF+k)-CG)/D

def crossflow_margin(al, CF, XF, T, XT):
    """Fluent's fins (CF at XF) and the force they put on the tube (T at XT), with the nose and tube force from Jorgensen's formula instead of Fluent."""
    N, V = np.sin(2*al)*np.cos(al/2), ETA*CDN*Ap/A*np.sin(al)**2
    return ((N*Xn+V*Xp+CF*XF+T*XT)/(N+V+CF+T)-CG)/D

if __name__ == '__main__':
    rows = list(csv.DictReader(open(f'{H}/aoa_table.csv'))); out = []
    extra = {(q['alpha_deg'], q['roll_deg'], q['turbulence_model']): (float(q['extra_CN']), float(q['extra_x_mm'])) for q in csv.DictReader(open(f'{H}/aoa_carryover.csv'))}
    for q in rows:
        al, N = np.radians(float(q['alpha_deg'])), float(q['N_N'])
        if al == 0: continue
        S = 0.5*RHO*float(q['V_m_s'])**2*A/1e6; X = -float(q['M_nose_Nm'])/N*1e3; NF = float(q['N_fins_N'])
        assert abs(X-float(q['Xcp_mm'])) < .02 and abs(N/S-float(q['CN'])) < 2e-3 and abs(N-NF-float(q['N_body_N'])) < 2e-4*N      # the table agrees with itself
        same = q['mesh'] == 'medium' and q['turbulence_model'] == 'k-omega SST' and q['roll_deg'] == '0'; key = q['alpha_deg'], q['roll_deg'], q['turbulence_model']
        out.append([q['alpha_deg'], q['roll_deg'], q['mesh'], q['turbulence_model'], f'{X:.1f}', f'{(X-CG)/D:.3f}', f'{readme_margin(al):.3f}', f'{crossflow_margin(al, NF/S, -float(q["M_fins_Nm"])/NF*1e3, *extra[key]):.3f}' if same else 'nan'])
    with open(f'{H}/aoa_margin.csv', 'w', newline='') as g: c = csv.writer(g, lineterminator='\n'); c.writerow('alpha_deg roll_deg mesh turbulence_model Xcp_mm margin_fluent_cal margin_aero_m_cal margin_crossflow_data_cal'.split()); c.writerows(out)
    for o in out: print(*o, sep='\t')
