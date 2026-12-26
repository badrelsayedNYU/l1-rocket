"""Writes parts.swb (every part), asm.swb and the placement list from design.json. Part origin = axis at the part's aft end, Y toward the nose."""
import json, math, csv, os, re
from pathlib import Path
R = Path(__file__).resolve().parent.parent
W = str(R).replace('/', '\\')
d = json.load(open(R/'design.json'))
D, ID, N, F, C, K, M = d['D'], d['tube_ID'], d['nose'], d['fincan'], d['fin'], d['coupler'], d['mmt']
r = D/2; ri = ID/2
x_pay = N['L']; x_band = x_pay+d['payload_L']; x_boo = x_band+d['band_L']; x_can = x_boo+d['booster_L']; x_aft = x_can+F['L']
LT = x_aft+M['aft_overhang']          # assembly Y = LT - x, so Y = 0 is the motor tube's aft end
x_cpl = (x_band+x_boo)/2              # coupler centre
RIV, VENT, ROD, RODX = 2.0, 1.0, 2.6, 19.0

out = []; place = []; dwg = []
ABS, CARD, PLY, STEEL, ALU = d['abs_g_cc'], 0.90, 0.65, 7.85, 2.70      # g/cc; ABS-M30 from the Stratasys sheet (ASTM D792); cardboard and plywood are assumed until weighed
COL = {'abs': (16, 42, 104), 'tube': (240, 240, 240), 'kraft': (170, 130, 90), 'ply': (205, 170, 120), 'steel': (150, 155, 160), 'alu': (35, 35, 38),
       'motor': (60, 60, 65), 'chute': (200, 30, 40), 'cord': (215, 190, 90), 'pcb': (20, 60, 130), 'batt': (170, 175, 185), 'band': (25, 25, 28), 'sled': (60, 62, 66)}

def seg(kind, pts): return kind + ' ' + ' '.join(f'{v:.4f}' for p in pts for v in p)
def rev(pts): return f'Rev m, "{seg("L", pts+[pts[0]])}"'
def tube(ro, rin, y0, y1): return rev([(rin, y0), (ro, y0), (ro, y1), (rin, y1)])
MAT = {ABS: f'ABS-M30, {ABS} g/cm3', CARD: 'Kraft paper, 0.90 g/cm3 (assumed)', PLY: 'Plywood, 0.65 g/cm3 (assumed)', STEEL: 'Steel, 7.85 g/cm3', ALU: 'Aluminium, 2.70 g/cm3'}
USE = {2.0: 'rivet', 1.0: 'vent', 1.5: 'vent', 2.2: 'rail button screw', 2.8: 'rail button screw'}
def part(name, body, rho, col, x_aft_end, rot=None, xz=(0, 0), mass=None, n=None, desc=None, draw=None):
    mat = MAT.get(rho, '') if mass is None else ''; desc = ', '.join(t for t in (desc, mat if mass is None else 'published mass') if t)
    out.append(f"' {name}\nSet m = NP()\n" + '\n'.join(body) + f'\nDone m, "{name}", {rho if mass is None else -mass}, {COL[col][0]}, {COL[col][1]}, {COL[col][2]}, "{desc}|{mat}"')
    put(name, x_aft_end, rot, xz)
    if draw:                                                              # (scale 1:n, end view, dimensions, extra note lines); hole notes come from the build commands above
        notes = [name.replace('_', ' ') + ': ' + desc, 'Dimensions in mm; stations measured from the aft end (right)'] + draw[3]
        for i, l in enumerate(body):
            h = re.match(r'Hole m, 0, ([\d.]+), ([\d.]+)', l); hx = re.match(r'HoleX m, ([\d.]+), ([\d.]+)', l)
            if h: notes.append(f'{3 if body[i+1:i+2] == ["Pat m, 3"] else 1} x <MOD-DIAM>{2*float(h[2]):g} {USE[float(h[2])]} hole{"s, 120 deg apart," if body[i+1:i+2] == ["Pat m, 3"] else ""} at station {float(h[1]):.1f}')
            if hx: notes.append(f'1 x <MOD-DIAM>{2*float(hx[2]):g} {USE[float(hx[2])]} hole at station {float(hx[1]):.1f}, on the rail side')
        dwg.append('|'.join([name, str(draw[0]), draw[1], ';'.join(draw[2]), '~'.join(notes)]))
Ce = lambda y, rad, x=0: f'C {x} {y:.4f} 0 {rad:.4f}'                    # circular edge for a drawing dimension
tdim = lambda ro, rin, L: (['S,H,' + Ce(0, ro) + ',' + Ce(L, ro), 'E,D,' + Ce(L, ro) + ',', 'E,D,' + Ce(L, rin) + ','])
def put(name, x, rot=None, xz=(0, 0)):
    place.append([f'{W}\\parts\\{name}.SLDPRT', xz[0], round(LT-x, 4), xz[1]] + (rot or [1,0,0,0,1,0,0,0,1]))
holes3 = lambda y, rad: [f'Hole m, 0, {y:.3f}, {rad}, False', 'Pat m, 3']

# nose cone: von Karman outer profile, inner surface offset by the wall, open shoulder
def vk(x): t = math.acos(1-2*x/N['L']); return r*math.sqrt(max(t-math.sin(2*t)/2, 0)/math.pi)
n = 60; xs = [N['L']*(1-math.cos(math.pi/2*i/n)) for i in range(n+1)]; op = [(vk(x), x) for x in xs]
ip = []
for i in range(1, n):
    tx, ty = op[i+1][0]-op[i-1][0], op[i+1][1]-op[i-1][1]; q = math.hypot(tx, ty)
    a, b = op[i][0]-N['wall']*ty/q, op[i][1]+N['wall']*tx/q
    if a > 2.0: ip.append((a, b))
Ln = N['L']+N['shoulder_L']; Y = lambda x: Ln-x
rs = N['shoulder_OD']/2; rsi = rs-N['wall']
o = [(a, Y(b)) for a, b in op]; inn = [(a, Y(b)) for a, b in ip if b < N['L']-8]
sk = '|'.join([seg('S', o), seg('L', [o[-1], (rs, N['shoulder_L']), (rs, 0), (rsi, 0), (rsi, N['shoulder_L']+4), inn[-1]]), seg('S', inn[::-1]), seg('L', [inn[0], (0, inn[0][1]), o[0]])])
part('Nose_Cone_F370', [f'Rev m, "{sk}"'] + holes3(30, RIV), ABS, 'abs', Ln, draw=(2, '*Bottom', ['S,H,'+Ce(0, rs)+f',V 0 {Ln:.4f} 0', 'S,H,'+Ce(0, rs)+','+Ce(N['shoulder_L'], rs), 'E,D,'+Ce(N['shoulder_L'], r)+',', 'E,D,'+Ce(0, rs)+',', 'E,D,'+Ce(0, rsi)+','],
     [f'Outer profile: {N["shape"]}, length {N["L"]:g}, wall {N["wall"]:g}', 'Print from out/Nose_Cone_F370.STL']))
x_riv1 = Ln-30                                                         # rivets through the nose shoulder
x_riv2 = x_band-25                                                     # rivets holding the av-bay in the payload tube
P = d['payload_L']
part('Payload_Tube_LOC54', [tube(r, ri, 0, P)] + holes3(x_band-x_riv1, RIV) + holes3(x_band-x_riv2, RIV) + [f'Hole m, 0, {P/2:.3f}, 1.5, False'], CARD, 'tube', x_band, desc='LOC 2.14 in airframe', draw=(2, '*Top', tdim(r, ri, P), []))
h = K['L']
part('AvBay_Coupler', [tube(K['OD']/2, K['ID']/2, 0, h)] + holes3(x_cpl+h/2-x_riv2, RIV) + holes3(h/2, VENT), CARD, 'kraft', x_cpl+h/2, desc='LOC 2.14 in coupler', draw=(1, '*Top', tdim(K['OD']/2, K['ID']/2, h), []))
part('Switch_Band', [tube(r, K['OD']/2+.05, 0, d['band_L'])] + holes3(d['band_L']/2, VENT), CARD, 'band', x_boo, desc='Switch band', draw=(1, '*Top', tdim(r, K['OD']/2+.05, d['band_L']), []))
# lids: plug faces the bay (+Y); the forward one is the same part turned over
lid = [rev([(0, 0), (K['OD']/2, 0), (K['OD']/2, 3), (K['ID']/2-.15, 3), (K['ID']/2-.15, 6), (0, 6)])] + [f'HoleY m, {x}, {a}' for x, a in ((0, 2.5), (RODX, 2.55), (-RODX, 2.55))]
FLIP = [1,0,0, 0,-1,0, 0,0,-1]
part('AvBay_Lid', lid, PLY, 'ply', x_cpl+h/2+3, desc='Bay lid', draw=(0.5, '*Top', ['S,H,'+Ce(0, K['OD']/2)+','+Ce(6, K['ID']/2-.15), 'S,H,'+Ce(0, K['OD']/2)+','+Ce(3, K['OD']/2), 'E,D,'+Ce(3, K['OD']/2)+',', 'E,D,'+Ce(6, K['ID']/2-.15)+',', 'E,D,'+Ce(6, 2.55, RODX)+',', 'E,D,'+Ce(6, 2.5)+',', 'E,H,'+Ce(6, 2.55, RODX)+','+Ce(6, 2.55, -RODX)], ['2 off; the forward lid is the same part turned over'])); put('AvBay_Lid', x_cpl-h/2-3, FLIP)
# rods with nuts, 160 mm; aluminium from revision 3 (33 g lighter than the steel pair)
lr, ny = 160.0, (160-h)/2-3
rod = [rev([(0, 0), (2.4, 0), (2.4, ny-3.2), (4.7, ny-3.2), (4.7, ny), (2.4, ny), (2.4, lr-ny), (4.7, lr-ny), (4.7, lr-ny+3.2), (2.4, lr-ny+3.2), (2.4, lr), (0, lr)])]
for s in (1, -1):
    if s == 1: part('AvBay_Rod_10-24', rod, ALU, 'steel', x_cpl+lr/2, xz=(RODX, 0), desc='10-24 threaded rod cut to 160 mm, with nuts')
    else: put('AvBay_Rod_10-24', x_cpl+lr/2, xz=(-RODX, 0))
# eyebolt: ring below the lid, shank up through it with a nut inside the bay
eb = [rev([(0, -2), (2.4, -2), (2.4, 6), (4.7, 6), (4.7, 9.2), (2.4, 9.2), (2.4, 12), (0, 12)]), 'Tor m, -10, 7.5, 2']
part('Eyebolt_10-24', eb, STEEL, 'steel', x_cpl+h/2, xz=(0, 0), desc='10-24 eyebolt with nut'); place[-1][2] = round(LT-(x_cpl+h/2+3), 4)
put('Eyebolt_10-24', x_cpl-h/2-3, FLIP)
ls = 110.0
part('AvBay_Sled_F370', [f'Prism m, "{seg("L", [(-RODX,0),(RODX,0),(RODX,ls),(-RODX,ls),(-RODX,0)])}", 3', f'CylY m, {RODX}, 4.6, {ls}', f'CylY m, {-RODX}, 4.6, {ls}',
     f'HoleY m, {RODX}, {ROD}', f'HoleY m, {-RODX}, {ROD}'], ABS, 'sled', x_cpl+ls/2, draw=(1, '*Top', ['S,H,'+Ce(0, ROD, RODX)+','+Ce(ls, ROD, RODX), 'E,H,'+Ce(ls, ROD, RODX)+','+Ce(ls, ROD, -RODX), 'E,D,'+Ce(ls, 4.6, RODX)+',', 'E,D,'+Ce(ls, ROD, RODX)+','], ['Plate 3 thick', 'Print from out/AvBay_Sled_F370.STL']))
box = lambda w, l, y=0: seg('L', [(-w/2,y),(w/2,y),(w/2,y+l),(-w/2,y+l),(-w/2,y)])
part('Altimeter_BlueJay', [f'Prism m, "{box(16.5,36.8)}", 1.6', f'Prism m, "{box(12,20,9)}", 5'], 1, 'pcb', x_cpl+18.4, xz=(0, 4.1), mass=4.7, desc='Featherweight Blue Jay altimeter, envelope model')
part('Battery_LiPo_400mAh', [f'Prism m, "{box(25,35)}", 5.5'], 1, 'batt', x_cpl+17.5, xz=(0, -4.35), mass=9.5, desc='LiPo 400 mAh')
# recovery gear, packed
x_ch = x_cpl+h/2+3+20
lc = 141.0                                                              # bundle with a flat for the Chute Release; same volume as a 110 mm round one
part('Parachute_36in_packed', [rev([(0, 0), (18, 0), (23, 6), (23, lc-6), (18, lc), (0, lc)]), f'Flat m, "{seg("L", [(10.3,-5),(30,-5),(30,lc+5),(10.3,lc+5),(10.3,-5)])}"'], 1, 'chute', x_ch+lc, mass=79+15+16, desc='36 in parachute packed with blanket and quick links')
part('Chute_Release_JollyLogic', [f'Prism m, "{seg("L", [(0,0),(11.5,0),(11.5,54),(0,54),(0,0)])}", 31'], 1, 'sled', x_ch+lc/2+27, xz=(10.4, 0), mass=17.5, desc='Jolly Logic Chute Release')
part('Shock_Cord_15ft_packed', [rev([(6, 0), (16, 0), (20, 4), (20, 26), (16, 30), (6, 30)])], 1, 'cord', x_ch+lc+33, mass=18, desc='Kevlar shock cord 15 ft, packed')
B = d['booster_L']; b1, b2 = d['rail_button_x']
part('Booster_Tube_LOC54', [tube(r, ri, 0, B), f'HoleX m, {x_can-b1:.3f}, 2.2', f'Hole m, 0, {B-95:.3f}, 1.5, False'], CARD, 'tube', x_can, desc='LOC 54 mm x 14 in tube', draw=(2, '*Top', tdim(r, ri, B), []))
x_mf = LT-M['L']                                                        # motor tube front face
part('Motor_Tube_38', [tube(M['OD']/2, M['ID']/2, 0, M['L'])], CARD, 'kraft', LT, desc='LOC 38 mm x 11 in motor tube', draw=(2, '*Top', tdim(M['OD']/2, M['ID']/2, M['L']), []))
part('Centering_Ring_fwd', [tube(ri-.05, M['OD']/2+.1, 0, 6.35)], PLY, 'ply', x_mf+12+6.35, desc='LOC CR-2.14-38 centering ring')
# fin can
w, sh, Lc, bore = F['wall'], F['shoulder_L'], F['L'], F['bore']/2
so = F['shoulder_OD']/2
body = [tube(r, r-w, 0, Lc), rev([(so-w, Lc-6), (so, Lc-6), (so, Lc+sh), (so-w, Lc+sh)])]
for y0, y1, ro in ((0, 5, r-w/2), (Lc/2-2.5, Lc/2+2.5, r-w/2), (Lc-6, Lc, r-w/2)): body.append(tube(ro, bore, y0, y1))
yl = Lc-C['x_from_can_fwd']                                             # fin root leading edge, local Y
fin = [(bore+.4, yl), (r+0.01, yl), (r+C['span'], yl-C['sweep']), (r+C['span'], yl-C['sweep']-C['tip']), (r+0.01, yl-C['root']), (bore+.4, yl-C['root'])]
body += [f'Prism m, "{seg("L", fin+[fin[0]])}", {C["t"]}', 'Pat m, 3', f'Edges m, {r+0.5:.3f}, {C["t"]/2-.1:.2f}']
for xb in (b1, b2):
    y = x_aft-xb; rr = (so if xb < x_can else r)-1.2
    body += [f'Prism m, "{seg("L", [(-rr,y-6),(-21.2,y-6),(-21.2,y+6),(-rr,y+6),(-rr,y-6)])}", 11', f'HoleX m, {y:.3f}, 2.8']
part('Fin_Can_F370', body, ABS, 'abs', x_aft, draw=(2, '*Bottom', ['S,H,'+Ce(0, r)+','+Ce(Lc+sh, so), 'S,H,'+Ce(0, r)+','+Ce(Lc, r), 'E,D,'+Ce(0, r)+',', 'E,D,'+Ce(Lc+sh, so)+',', 'E,D,'+Ce(0, bore)+','],
     [f'{C["n"]} fins, 120 deg apart: root {C["root"]:g}, tip {C["tip"]:g}, span {C["span"]:g}, leading edge swept back {C["sweep"]:g}, {C["t"]:g} thick', f'Fin root leading edge at station {yl:g}; wall {w:g}', 'Print from out/Fin_Can_F370.STL']))
# motor (AeroTech H100W DMS envelope) and retainer (Aero Pack RA38P envelope)
Lm, ov = d['motor_L'], d['motor_aft_overhang']
part('Motor_AeroTech_H100W_DMS', [rev([(0, 24), (3.2, 24), (5.57, 0), (19, 0), (20.5, 0), (20.5, ov-.1), (19, ov-.1), (19, Lm), (6, Lm), (6, Lm-14), (0, Lm-14)])], 1, 'motor', LT+ov, mass=261, desc=f'AeroTech H100W-14A DMS motor, envelope model, length {Lm:g} mm provisional until measured')
part('Retainer_AeroPack_RA38P', [rev([(17.5, 0), (24.5, 0), (24.5, 18.4), (20.75, 18.4), (20.75, 2.5), (17.5, 2.5)])], ALU, 'alu', LT+ov+.2+2.5, desc='Aero Pack RA38P retainer, envelope model')
# rail buttons stand on the tube at -X
part('Rail_Button_1010', [rev([(0, 0), (5.5, 0), (5.5, 2.4), (3.15, 2.4), (3.15, 5.8), (5.5, 5.8), (5.5, 8.6), (0, 8.6)])], 1.4, 'band', b1, rot=[0,1,0, -1,0,0, 0,0,1], xz=(-r-.15, 0), desc='1010 rail button, envelope model, acetal 1.40 g/cm3 (assumed)')
put('Rail_Button_1010', b2, [0,1,0, -1,0,0, 0,0,1], (-r-.15, 0))

LIB = open(R/'macros'/'lib.bas').read().replace('@W@', W)
def wrap(l):                                                              # VBA lines stop at 1023 characters
    if len(l) < 900: return l
    q = l.split('"'); w_ = q[1]; ch = [w_[i:i+800] for i in range(0, len(w_), 800)]
    return q[0] + ' & _\n'.join(f'"{c}"' for c in ch) + q[2]
body = '\n'.join(wrap(l) for l in '\n'.join(out).split('\n'))
open(R/'macros'/'parts.swb', 'w', newline='\r\n', encoding='ascii').write(LIB + '\nSub main()\nOn Error GoTo fail\nSet sw = Application.SldWorks\nDim m As Object\nsw.CloseDoc "Rocket_L1.SLDASM"\n' + body + '\nLG "parts done"\nExit Sub\nfail:\nLG "ERROR " & Err.Number & " " & Err.Description\nEnd Sub\n')
with open(R/'out'/'place.csv', 'w', newline='') as f: csv.writer(f).writerows(place)
json.dump({'LT': LT, 'x_aft': x_aft, 'x_cpl': x_cpl, 'x_can': x_can}, open(R/'out'/'stations.json', 'w'))
print(len(place), 'components, length', LT+ov+2.7)
asm = LIB + open(R/'macros'/'asm.bas').read()
sw_ = lambda f, call: open(R/'macros'/f, 'w', newline='\r\n', encoding='ascii').write(asm.replace('@CALL@', call))
sw_('asm.swb', 'Build "place.csv", "Rocket_L1", True')
sw_('asm_exploded.swb', 'Build "place_exploded.csv", "Rocket_L1_exploded", False')
# drawings: one sheet per made or drilled part, then the assembly with its BOM. DWG_ONLY=name limits a run to some sheets.
dwg.append('|'.join(['Rocket_L1', '4', '', '', f'L1 rocket, revision {d["rev"]}: assembly (1:4) and exploded view (1:6) with parts list~Overall length {LT+ov+2.7:.1f} mm, body diameter {D:.1f} mm, {D+2*C["span"]:.1f} mm across the fin tip circle~Not modelled: epoxy 35 g, primer and paint 35 g, screws, inserts, rivets and wire 15 g (allowances)']))
open(R/'out'/'drawings.txt', 'w', newline='\r\n', encoding='ascii').write('\n'.join(dwg)+'\n')
os.makedirs(R/'drawings'/'native', exist_ok=True)
open(R/'macros'/'drawings.swb', 'w', newline='\r\n', encoding='ascii').write(LIB + open(R/'macros'/'drawings.bas').read().replace('@ONLY@', os.environ.get('DWG_ONLY', '')))
# exploded layout: slide each part along the axis by a hand-picked distance (mm, + = toward the nose)
MOVE = {'Nose_Cone_F370': 733, 'Payload_Tube_LOC54': 657, 'Eyebolt_10-24-2': 562, 'AvBay_Lid-2': 538, 'AvBay_Rod_10-24': 511, 'AvBay_Sled_F370': 511, 'Altimeter_BlueJay': 511,
        'Battery_LiPo_400mAh': 511, 'Switch_Band': 345, 'AvBay_Coupler': 345, 'AvBay_Lid-1': 326, 'Eyebolt_10-24-1': 312, 'Parachute_36in_packed': 293, 'Chute_Release_JollyLogic': 293, 'Shock_Cord_15ft_packed': 276,
        'Booster_Tube_LOC54': 0, 'Centering_Ring_fwd': -108, 'Motor_Tube_38': -108, 'Fin_Can_F370': -108, 'Motor_AeroTech_H100W_DMS': -175, 'Retainer_AeroPack_RA38P': -205, 'Rail_Button_1010-1': 0, 'Rail_Button_1010-2': -108}
seen = {}; ex = []
for p_ in place:
    nm = p_[0].split('\\')[-1][:-7]; seen[nm] = seen.get(nm, 0)+1
    q_ = list(p_); q_[2] += MOVE.get(nm, MOVE.get(f'{nm}-{seen[nm]}')); ex.append(q_)
with open(R/'out'/'place_exploded.csv', 'w', newline='') as f: csv.writer(f).writerows(ex)
