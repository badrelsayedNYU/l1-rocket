# L1 rocket

A 54 mm, minimum-cost high-power rocket for a Level 1 certification flight: cardboard airframe, 3D-printed ABS nose cone and fin can, commercial AeroTech H100W motor. Designed in SolidWorks, with flight, flutter and drag checks in MATLAB, Ansys and Fluent.

**Status: revision 2, in progress.** Nothing has been built or flown. Every number below is a prediction.

![Rocket](figures/view_iso.png)

| Revision 2, H100W | |
|---|---|
| Length, body diameter | 1126 mm, 57.4 mm |
| Mass at liftoff, at burnout | 1199 g, 1078 g |
| CG at liftoff, at burnout (from the nose tip) | 791 mm, 763 mm |
| CP (from the nose tip) | 883 mm |
| Stability margin at liftoff, at burnout | 1.61, 2.10 calibers |
| Thrust to weight, speed leaving a 1.83 m rail | 8.1, 16.4 m/s |
| Max speed | 157 m/s, Mach 0.46 |
| Apogee | 872 m (2862 ft) |
| Ejection delay needed | 10.4 s (trim the 14 s delay to 10 s) |
| Descent before, after the parachute opens at 150 m | about 18 m/s (estimate), 5.8 m/s |
| Fin flutter speed, margin on max speed | 373 m/s (strip theory), 2.37 (2.40 on the TN 4197 value, 378 m/s) |

![Section](figures/view_section.png)
![Exploded](figures/view_exploded.png)

## Stability and flight

`matlab/run_all.m` takes the masses from the SolidWorks parts, adds allowances for epoxy (35 g), paint (35 g) and small hardware (15 g), and flies the rocket with a planar 3-DOF model: Barrowman CP, a component drag build-up after the OpenRocket method, and the certified thrust curve from thrustcurve.org.

![Stability](figures/stability.png)
![Flight](figures/flight.png)

| Motor | Liftoff mass | Stability | Rail exit | Max speed | Apogee |
|---|---|---|---|---|---|
| H100W (38 mm) | 1199 g | 1.61 cal | 16.4 m/s | 157 m/s | 872 m (2862 ft) |
| H123W (38 mm) | 1217 g | 1.54 cal | 18.3 m/s | 160 m/s | 896 m (2940 ft) |
| H135W (29 mm) | 1150 g | 1.89 cal | 18.6 m/s | 167 m/s | 895 m (2938 ft) |
| H169WS (29 mm) | 1140 g | 1.93 cal | 24.7 m/s | 184 m/s | 920 m (3017 ft) |
| H219T (38 mm) | 1199 g | 1.60 cal | 26.4 m/s | 185 m/s | 889 m (2917 ft) |
| H130W (38 mm) | 1175 g | 1.69 cal | 25.3 m/s | 156 m/s | 809 m (2654 ft) |
| I140W (38 mm) | 1294 g | 1.39 cal | 19.0 m/s | 215 m/s | 1257 m (4124 ft) |

The motor pushes the parachute out at apogee, and a Jolly Logic Chute Release holds it shut until 150 m (500 ft). In a 4 m/s wind the rocket should land about 230 m downwind, against 560 m if the parachute opened at apogee. The fall before 150 m assumes the two halves tumble at about 18 m/s, which is an estimate. If the release does not open, the rocket lands at that speed, so test it on the ground first.

![Wind](figures/wind.png)
![Drag](figures/drag.png)

Finish matters. A rough print (150 µm) loses about 46 m of apogee and a well sanded one (20 µm) gains about 52 m against the 60 µm assumed here.

## Nose cone drag

Axisymmetric RANS (k-omega SST, 24,200 cells, y+ near 1) on three 5:1 noses, without the base of the rocket.

| Mach | von Karman | Tangent ogive | Cone |
|---|---|---|---|
| 0.3 | 0.053 | 0.054 | 0.043 |
| 0.5 | 0.048 | 0.049 | 0.039 |
| 0.7 | 0.045 | 0.046 | 0.037 |
| 0.8 | 0.043 | 0.044 | 0.036 |
| 0.9 | 0.042 | 0.044 | 0.043 |
| 1.1 | 0.075 | 0.084 | 0.094 |
| 1.2 | 0.074 | 0.083 | 0.087 |
| 1.5 | 0.069 | 0.078 | 0.077 |
| 2.0 | 0.063 | 0.072 | 0.067 |

Drag coefficients on body area, pressure plus friction. At this rocket's speeds the nose drag is almost all skin friction: pressure drag is only about 0.0015, so the MATLAB model is right to leave it out. The cone has slightly less friction because it has less surface. Above Mach 1 the von Karman shape has the lowest pressure drag of the three.

Checks:
- Cone pressure drag is within 2.4% of the exact Taylor-Maccoll solution at Mach 1.2, 1.5 and 2.0.
- Friction at Mach 0.3 to 0.8 is 4 to 6% above the smooth-wall formula in the MATLAB model.
- Three meshes (11,858 / 24,200 / 54,450 cells) give 0.0476 / 0.0480 / 0.0483 at Mach 0.5 and 0.0734 / 0.0737 / 0.0739 at Mach 1.2.

![Nose drag](figures/nose_drag.png)
![Mach field](figures/nose_mach.png)

## Fin flutter

Two independent estimates for the 4 mm ABS fins:

- **NACA TN 4197:** 378 m/s.
- **Ansys modes and Theodorsen strip theory** on the 75% span section: 373 m/s, the lowest of six cases (two root clamps, three elastic axis positions). The first bending mode is 195 Hz and the first torsion mode 443 Hz with the root clamped at the body surface, or 163 Hz and 387 Hz clamped at the motor tube. The softer root gives the lowest speed. A finer mesh changes the frequencies by 0.01%.

![Flutter](figures/flutter.png)
![Modes](figures/fin_modes.png)

Both use solid ABS at room temperature (E = 2.3 GPa, the weaker print direction). Sparse infill would lower the result, so the fins need to print solid.

## Printing

F370, ABS, all three parts fit on one tray. Print the fin can standing on its aft face and the nose on its shoulder, both solid walls. Files are in `out/`.

| Part | Volume | Size |
|---|---|---|
| Nose cone | 6.2 in³ | 57 × 57 × 347 mm |
| Fin can | 13.2 in³ | 158 × 182 × 230 mm |
| Avionics sled | 1.2 in³ | 47 × 110 × 9 mm |

## Cost

About $556 with everything, including $62 for the motor, $140 for the Chute Release and $100 for the altimeter and battery, which are not needed to certify. Prices are from 2026-12-19, before shipping, tax and club membership. See [docs/parts.csv](docs/parts.csv) and [docs/L1_certification.md](docs/L1_certification.md).

## Assumptions

- Cardboard 0.90 g/cm³, plywood 0.65 g/cm³, ABS 1.05 g/cm³. Weigh the real parts and rerun.
- The motor, retainer, rail buttons and altimeter are modelled from published or approximate dimensions, not vendor CAD.
- Parachute drag coefficient 0.8, rail 1.83 m tilted 3° downwind, launch site at 120 m and 15 °C.
- Constant wind with height, no gusts, no roll.

## Revisions

| | Liftoff mass | Stability | Apogee | Change |
|---|---|---|---|---|
| 1 | 1182 g | 1.62 cal | 882 m | first design |
| 2 | 1199 g | 1.61 cal | 872 m | Chute Release (17.5 g), dark blue nose and fins |

## Layout

| Folder | Contents |
|---|---|
| `design.json` | every dimension, used by all the tools |
| `macros/` | SolidWorks macros that build the parts and the assembly |
| `matlab/` | aerodynamics, flight, flutter |
| `ansys/` | fin modes and the section flutter check |
| `fluent/` | nose meshes, solver script, drag table |
| `results/` | tables behind the figures |
| `out/` | STLs, part masses |
| `docs/` | parts list, certification notes |

Native SolidWorks files are not kept here.

## Reproduce

Run from a clone, in this order. Each step reads what the one before wrote, and every output is committed, so any step can be rerun on its own.

1. **CAD (Windows, SolidWorks):** `macros/rebuild.sh` runs `macros/gen_cad.py` (macros and `out/place.csv` from `design.json`), then each macro through `macros/run_sw.ps1`, which writes the STLs, part masses and views to `out/`, and `macros/shots.py` crops the views. The scripts use the absolute `D:\SOILDWORKS HUB\Rocket` path of the original machine; edit it to your clone.
2. **Mass, stability and flight (MATLAB, any OS):** `matlab -batch "run('matlab/run_all.m')"` rewrites `results/*.csv` and ends with two checks (the launch mass closes, and apogee is below the drag-free bound) and prints the TN 4197 flutter speed.
3. **Fin modes and nose drag (licensed Ansys and Fluent):** `ansys/fin_modal.py` and `fluent/run_nose.py`. `python ansys/section_flutter.py` reruns the strip-theory check from the committed modes without Ansys.
4. **Figures (Python):** `python style/figures.py` redraws `figures/` from the tables.
5. **Checks:** `pip install -r requirements.txt`, then `pytest`. The tests rerun the STL and flutter checks and compare the README flight, motor, nose drag and flutter numbers with the committed results. GitHub Actions runs them on each push.

## License

MIT, see [LICENSE](LICENSE). The motor files in `motors/` come from [ThrustCurve.org](https://www.thrustcurve.org) and are not covered by it.
