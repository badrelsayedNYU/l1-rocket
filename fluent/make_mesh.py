"""2D axisymmetric structured meshes (Fluent .msh) for three 5:1 noses on a 10-caliber cylinder: von Karman, tangent ogive, cone."""
import numpy as np, sys
R, L = 0.028702, 0.287
LU, LA, H = 3.0, 20*R, 3.0            # upstream, afterbody, radial extent (m): the far boundary is about 100 radii away

def radius(shape, x):
    s = np.clip(x/L, 0, 1)
    if shape == 'cone': y = R*s
    elif shape == 'ogive':
        rho = (R*R+L*L)/(2*R); y = np.sqrt(rho**2-(L-L*s)**2)+R-rho
    else:
        t = np.arccos(1-2*s); y = R*np.sqrt(np.maximum(t-np.sin(2*t)/2, 0)/np.pi)
    return np.where(x <= 0, 0, np.where(x >= L, R, y))

def geo(n, first, total):             # n cells, first size, filling total: solve the growth ratio
    lo, hi = 1+1e-9, 3.0
    for _ in range(200):
        q = (lo+hi)/2
        if first*(q**n-1)/(q-1) > total: hi = q
        else: lo = q
    s = first*(q**np.arange(n+1)-1)/(q-1); return s*total/s[-1], q

def nose_x(n, d0, d1):                # cells grow from d0 at the tip to d1 at the shoulder
    w = np.linspace(0, 1, n); d = d0*(1-w)**3+d1*w**2+L/n*4*w*(1-w); d *= L/d.sum(); return np.r_[0, np.cumsum(d)]

def build(shape, k, path):
    nu, nn, na, nr = int(50*k), int(120*k), int(50*k), int(110*k)
    xn = nose_x(nn, 3e-4/k, 2e-3/k)
    up, _ = geo(nu, xn[1], LU); af, _ = geo(na, xn[-1]-xn[-2], LA)
    x = np.r_[-up[::-1][:-1], xn, L+af[1:]]
    q = geo(nr, 3e-6/k, H)[1]          # the first cell grows upstream of the tip: no wall there, so no need for 3 um cells on the axis
    r = np.array([geo(nr, 3e-6/k+0.02*max(-a, 0), H)[0] for a in x])
    ys = radius(shape, x); ni, nj = len(x), nr+1
    X = np.repeat(x[:, None], nj, 1); Y = ys[:, None]+(H-ys)[:, None]*r/H
    node = lambda i, j: i*nj+j+1
    cell = lambda i, j: i*nr+j+1
    ci = ni-1
    z = {}                             # zone -> faces (n0, n1, right cell, left cell)
    i, j = np.meshgrid(np.arange(1, ni-1), np.arange(nr), indexing='ij')
    f1 = np.c_[node(i, j).ravel(), node(i, j+1).ravel(), cell(i, j).ravel(), cell(i-1, j).ravel()]
    i, j = np.meshgrid(np.arange(ci), np.arange(1, nr), indexing='ij')
    f2 = np.c_[node(i, j).ravel(), node(i+1, j).ravel(), cell(i, j-1).ravel(), cell(i, j).ravel()]
    z['interior', 2] = np.r_[f1, f2]
    jj = np.arange(nr); ii = np.arange(ci); o = lambda a: 0*a
    z['inlet', 9] = np.c_[node(0, jj), node(0, jj+1), cell(0, jj), o(jj)]
    z['outlet', 5] = np.c_[node(ci, jj+1), node(ci, jj), cell(ci-1, jj), o(jj)]
    z['farfield', 9] = np.c_[node(ii, nr), node(ii+1, nr), cell(ii, nr-1), o(ii)]
    low = np.c_[node(ii+1, 0), node(ii, 0), cell(ii, 0), o(ii)]
    z['axis', 37] = low[:nu]; z['nose', 3] = low[nu:nu+nn]; z['body', 3] = low[nu+nn:]
    nN, nC, nF = ni*nj, ci*nr, sum(len(v) for v in z.values())
    with open(path, 'w') as f:
        f.write(f'(2 2)\n(10 (0 1 {nN:x} 0 2))\n(12 (0 1 {nC:x} 0))\n(13 (0 1 {nF:x} 0))\n(10 (1 1 {nN:x} 1 2)(\n')
        np.savetxt(f, np.c_[X.ravel(), Y.ravel()], fmt='%.12e'); f.write('))\n')
        f.write(f'(12 (2 1 {nC:x} 1 3))\n'); a = 1
        for zid, ((nm, bc), v) in enumerate(z.items(), 3):
            f.write(f'(13 ({zid:x} {a:x} {a+len(v)-1:x} {bc:x} 2)(\n'); np.savetxt(f, v[:, [1, 0, 2, 3]], fmt='%x'); f.write('))\n'); a += len(v)
        t = {2: 'interior', 9: 'pressure-far-field', 5: 'pressure-outlet', 37: 'axis', 3: 'wall'}
        f.write('(45 (2 fluid fluid)())\n')
        for zid, ((nm, bc), _) in enumerate(z.items(), 3): f.write(f'(45 ({zid} {t[bc]} {nm})())\n')
    print(shape, k, nC, 'cells, radial growth', round(q, 3))

if __name__ == '__main__':
    for s in ('vk', 'ogive', 'cone'): build(s, 1.0, f'{s}.msh')
    build('vk', 0.7, 'vk_coarse.msh'); build('vk', 1.5, 'vk_fine.msh')
