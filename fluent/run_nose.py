"""Nose drag across Mach: axisymmetric RANS (SST k-omega), ideal gas, Sutherland viscosity, sea-level static conditions.
Usage: run_nose.py mesh[,mesh] M[,M...]   Appends to nose_cd.csv and skips cases already there."""
import sys, csv, os, math, re, warnings
warnings.filterwarnings('ignore')
import ansys.fluent.core as pf
R, A = 0.028702, math.pi*0.028702**2
P, T = 101325.0, 288.15
here = os.path.dirname(os.path.abspath(__file__)); out = os.path.join(here, 'nose_cd.csv')
done = {(r[0], float(r[1])) for r in csv.reader(open(out))} if os.path.exists(out) else set()
meshes, machs = sys.argv[1].split(','), [float(m) for m in sys.argv[2].split(',')]
s = pf.launch_fluent(mode='solver', dimension=2, precision='double', processor_count=3, ui_mode='no_gui', cwd=here, cleanup_on_exit=True)
for mesh in meshes:
    todo = [m for m in machs if (mesh, m) not in done]
    if not todo: continue
    s.settings.file.read_mesh(file_name=os.path.join(here, mesh+'.msh'))
    g = s.settings.setup
    s.tui.mesh.check()                  # prints 'Mesh check failed' on a bad mesh
    g.general.solver.two_dim_space = 'axisymmetric'
    g.general.solver.type = 'density-based-implicit'
    g.models.energy.enabled = True
    g.models.viscous.model = 'k-omega'; g.models.viscous.k_omega_model = 'sst'
    air = g.materials.fluid['air']; air.density.option = 'ideal-gas'; air.viscosity.option = 'sutherland'
    g.general.operating_conditions.operating_pressure = P
    for m in todo:
        V = m*math.sqrt(1.4*287.05*T); q = 0.5*1.4*P*m*m
        for z in ('inlet', 'farfield'):
            b = g.boundary_conditions.pressure_far_field[z]
            b.momentum.gauge_pressure = 0; b.momentum.mach_number = m; b.thermal.temperature = T
            b.turbulence.turbulent_intensity = 0.005; b.turbulence.turbulent_viscosity_ratio = 5
        o = g.boundary_conditions.pressure_outlet['outlet']; o.momentum.gauge_pressure = 0; o.thermal.backflow_total_temperature = T*(1+.2*m*m)
        rv = g.reference_values; rv.area = A; rv.density = 1.4*P/(1.4*287.05*T); rv.velocity = V; rv.pressure = 0; rv.temperature = T
        sol = s.settings.solution
        sol.initialization.initialization_type = 'standard'
        sol.initialization.defaults.set_state({'pressure': 0, 'x-velocity': V, 'temperature': T, 'k': 1.5*(0.005*V)**2, 'omega': 1.5*(0.005*V)**2/(5*1.46e-5)})
        sol.initialization.standard_initialize()
        sol.monitor.residual.options.criterion_type = 'none'
        def forces():
            f = os.path.join(here, 'f.txt')
            if os.path.exists(f): os.remove(f)
            s.tui.report.forces.wall_forces('no', 'nose', '()', '1', '0', 'yes', 'f.txt')
            return open(f).read()
        old = None; n = 0
        for cfl, its in [(2, 100), (10, 200)]+[(40, 300)]*12:
            sol.controls.courant_number = cfl
            sol.run_calculation.iterate(iter_count=its); n += its
            txt = forces(); row = [float(v) for v in re.findall(r'[-+]?\d+\.?\d*(?:e[-+]?\d+)?', [l for l in txt.splitlines() if l.startswith('nose') and '(' not in l][0][5:], re.I)]
            if n == 100: print(txt, flush=True)
            fp, fv, ft = row[:3]; cd = ft/(q*A); print('  it', n, 'Cd', round(cd, 6), flush=True)
            if old is not None and cfl == 40 and abs(cd-old) < 2e-4*abs(cd): break
            old = cd
        s.tui.plot.plot('yes', f'cp_{mesh}_{m}.xy', 'yes', 'no', 'no', 'pressure-coefficient', 'yes', '1', '0', 'nose', '()')
        s.tui.plot.plot('yes', f'yplus_{mesh}_{m}.xy', 'yes', 'no', 'no', 'y-plus', 'yes', '1', '0', 'nose', '()')
        with open(out, 'a', newline='') as f: csv.writer(f).writerow([mesh, m, fp/(q*A), fv/(q*A), cd, n, abs(cd-old)/abs(cd)])
        print('CASE', mesh, m, fp/(q*A), fv/(q*A), cd, flush=True)
        if mesh == 'vk' and m in (0.5, 1.2): s.settings.file.write_case_data(file_name=os.path.join(here, f'vk_{m}.cas.h5'))
s.exit()
