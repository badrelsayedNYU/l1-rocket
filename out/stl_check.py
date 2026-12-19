"""Each STL: closed (every edge shared by two facets), volume against SolidWorks, and size against the F370 tray."""
import numpy as np, csv, os
h = os.path.dirname(os.path.abspath(__file__)); vol = {r[0]: float(r[1]) for r in csv.reader(open(h+'/part_mass.csv')) if len(r) > 2 and r[1][:1].isdigit()}
for n in ('Nose_Cone_F370', 'Fin_Can_F370', 'AvBay_Sled_F370'):
    b = open(f'{h}/{n}.STL', 'rb').read(); k = int.from_bytes(b[80:84], 'little'); assert len(b) == 84+50*k, 'not binary'
    t = np.frombuffer(b[84:], np.dtype([('n', '<3f4'), ('v', '<9f4'), ('a', '<u2')]))['v'].reshape(-1, 3, 3).astype(float)
    u, i = np.unique(np.round(t.reshape(-1, 3), 4), axis=0, return_inverse=True); f = i.reshape(-1, 3)
    e = np.sort(np.r_[f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]], axis=1); c = np.unique(e, axis=0, return_counts=True)[1]
    v = np.einsum('ij,ij->i', t[:, 0], np.cross(t[:, 1], t[:, 2])).sum()/6000; s = np.ptp(t.reshape(-1, 3), axis=0)
    print(f'{n}: {k} facets, open or shared-wrong edges {np.sum(c != 2)}, volume {v:.1f} cm3 (CAD {vol[n]:.1f}), size {s.round(1)} mm, ABS {v/16.387:.1f} in3, fits tray {all(np.sort(s) <= [254, 355, 355])}')
