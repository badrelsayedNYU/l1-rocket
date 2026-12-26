"""Writes and runs the MAPDL batch job for one fin (ABS-M30, SHELL281): free-vibration modes with two root conditions and two meshes.
root r=28.7: fin clamped at the body surface (upper bound). r=21.2: clamped only where the web meets the motor tube (lower bound)."""
import json, subprocess, re, csv, os
from pathlib import Path
H = Path(__file__).resolve().parent; d = json.load(open(H.parent/'design.json')); f = d['fin']; r = d['D']/2
EXE = r'D:\ANSYS Inc\ANSYS Student\v261\ansys\bin\winx64\ANSYS261.exe'
def apdl(root, es, tag, shots):
    cr, ct, s, sw = f['root'], f['tip'], f['span'], f['sweep']
    P = [(0, root), (0, r), (sw, r+s), (sw+ct, r+s), (cr, r), (cr, root)]
    L = [f'/CLEAR\n/FILNAME,{tag},1\n/PREP7\nET,1,SHELL281\nMP,EX,1,2300\nMP,PRXY,1,0.35\nMP,DENS,1,{d["abs_g_cc"]}E-9', f'SECTYPE,1,SHELL\nSECDATA,{f["t"]},1']
    inner = root < r-1
    pts = P if inner else P[1:5]
    for i, (x, y) in enumerate(pts, 1): L.append(f'K,{i},{x},{y},0')
    if inner: L += ['A,1,2,5,6', 'A,2,3,4,5', 'AGLUE,ALL']
    else: L.append('A,1,2,3,4')
    L += [f'AESIZE,ALL,{es}\nMSHAPE,0,2D\nMSHKEY,0\nAMESH,ALL', f'NSEL,S,LOC,Y,{root-.01},{root+.01}\nD,ALL,ALL\nALLSEL\nFINISH',
          '/SOLU\nANTYPE,MODAL\nMODOPT,LANB,6\nMXPAND,6,,,YES\nSOLVE\nFINISH\n/POST1', f'*CFOPEN,{tag},txt']
    L += ['*DO,I,1,6\n*GET,FQ,MODE,I,FREQ\n*VWRITE,I,FQ\n(F4.0,F12.4)\n*ENDDO\n*GET,NN,NODE,,COUNT\n*VWRITE,NN\n(F10.0)\n*CFCLOS']
    if shots:
        for k in range(1, 4):
            L += [f'SET,1,{k}\n*GET,NN,NODE,,COUNT\n*DIM,M{k},ARRAY,NN,4\n*VGET,M{k}(1,1),NODE,,NLIST\n*VGET,M{k}(1,2),NODE,ALL,LOC,X\n*VGET,M{k}(1,3),NODE,ALL,LOC,Y\n*VGET,M{k}(1,4),NODE,ALL,U,Z',
                  f'*CFOPEN,mode{k},csv\n*VWRITE,M{k}(1,1),M{k}(1,2),M{k}(1,3),M{k}(1,4)\n(F8.0,3(\',\',E14.6))\n*CFCLOS']
    return '\n'.join(L)+'\nFINISH\n'
cases = [('surf_c', r, 4), ('surf_f', r, 2), ('web_c', 21.2, 4), ('web_f', 21.2, 2)]
(H/'fin_modal.inp').write_text('/BATCH\n'+''.join(apdl(R, es, t, t == 'surf_f') for t, R, es in cases)+'/EXIT,NOSAVE\n')
subprocess.run([EXE, '-b', '-np', '2', '-smp', '-i', 'fin_modal.inp', '-o', 'fin_modal.out', '-dir', str(H), '-j', 'fin'], cwd=H)
with open(H/'fin_modes.csv', 'w', newline='') as g:
    w = csv.writer(g); w.writerow(['case', 'nodes']+[f'f{i}_Hz' for i in range(1, 7)])
    for t, *_ in cases:
        v = [l.split() for l in (H/f'{t}.txt').read_text().split('\n') if l.strip()]
        w.writerow([t, int(float(v[-1][0]))]+[a[1] for a in v[:6]])
print((H/'fin_modes.csv').read_text())
