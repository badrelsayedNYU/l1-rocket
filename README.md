# L1 rocket

A 54 mm, minimum-cost high-power rocket for a Level 1 certification flight: cardboard airframe, 3D-printed ABS nose cone and fin can, commercial AeroTech H100W motor. Designed in SolidWorks, with flight, flutter and drag checks in MATLAB, Ansys and Fluent.

**Status: revision 3, in progress.** Nothing has been built or flown. Every number below is a prediction.

![Rocket](figures/view_iso.png)

| Revision 3, H100W | |
|---|---|
| Length, body diameter | 1126 mm, 57.4 mm |
| Mass at liftoff, at burnout | 1190 g, 1069 g |
| CG at liftoff, at burnout (from the nose tip) | 804 mm, 777 mm |
| CP (from the nose tip) | 913 mm |
| Stability margin at liftoff, at burnout | 1.90, 2.38 calibers |
| Stability margin leaving the rail in a 4 m/s crosswind | 0.57 calibers (body lift included) |
| Thrust to weight, speed leaving a 1.83 m rail | 8.2, 16.4 m/s |
| Max speed | 158 m/s, Mach 0.46 |
| Apogee | 862 m (2828 ft) |
| Ejection delay needed | 10.3 s (trim the 14 s delay to 10 s) |
| Descent before, after the parachute opens at 150 m | about 18 m/s (estimate), 5.8 m/s |
| Fin flutter speed, margin on max speed | 364 m/s (TN 4197) and 377 m/s (strip theory), margin 2.31 on the lower |

![Section](figures/view_section.png)
![Exploded](figures/view_exploded.png)

## Stability and flight

`matlab/run_all.m` takes the masses from the SolidWorks parts, adds allowances for epoxy (35 g), paint (35 g) and small hardware (15 g), and flies the rocket with a planar 3-DOF model: Barrowman CP, a component drag build-up after the OpenRocket method, and the certified thrust curve from thrustcurve.org.

![Stability](figures/stability.png)
![Flight](figures/flight.png)

| Motor | Liftoff mass | Stability | Rail exit | Max speed | Apogee | Margin leaving the rail, 4 m/s crosswind |
|---|---|---|---|---|---|---|
| H100W (38 mm) | 1190 g | 1.90 cal | 16.4 m/s | 158 m/s | 862 m (2828 ft) | 0.57 cal |
| H123W (38 mm) | 1208 g | 1.84 cal | 18.4 m/s | 160 m/s | 884 m (2902 ft) | 0.61 cal |
| H135W (29 mm) | 1141 g | 2.18 cal | 18.6 m/s | 168 m/s | 883 m (2898 ft) | 0.95 cal |
| H169WS (29 mm) | 1131 g | 2.22 cal | 24.9 m/s | 184 m/s | 904 m (2967 ft) | 1.26 cal |
| H219T (38 mm) | 1190 g | 1.90 cal | 26.6 m/s | 186 m/s | 875 m (2870 ft) | 1.02 cal |
| H130W (38 mm) | 1166 g | 1.98 cal | 25.5 m/s | 156 m/s | 799 m (2622 ft) | 1.06 cal |
| I140W (38 mm) | 1285 g | 1.70 cal | 19.0 m/s | 214 m/s | 1229 m (4033 ft) | 0.51 cal |

The last column includes body lift (see Margins and checks). The H130W leaves the rail at 25.5 m/s and keeps 1.06 calibers there against 0.57 for the H100W, with 120 g of propellant, so it is the better motor for a windy day if the vendor has it. The 29 mm motors need an adapter.

The motor pushes the parachute out at apogee, and a Jolly Logic Chute Release holds it shut until 150 m (500 ft). In a 4 m/s wind the rocket should land about 210 m downwind, against 540 m if the parachute opened at apogee. The fall before 150 m assumes the two halves tumble at about 18 m/s, which is an estimate. If the release does not open, the rocket lands at that speed, so test it on the ground first.

![Wind](figures/wind.png)
![Drag](figures/drag.png)

Finish matters. A rough print (150 µm) loses about 46 m of apogee and a well sanded one (20 µm) gains about 52 m against the 60 µm assumed here.

## Margins and checks

`matlab/run_all.m` also writes `results/rail.csv`, `results/ejection.csv` and `results/checks.csv`.

| Check | Value | Note |
|---|---|---|
| Speed leaving a 1.83 m rail, a 2.44 m rail | 16.4 m/s, 19.5 m/s | counted when the forward button leaves; ask for the longer rail |
| Stability leaving the rail in a 4 m/s crosswind, 1.83 m and 2.44 m rail | 0.57 cal, 0.74 cal | angle of attack 14° and 12°; body lift moves the CP forward |
| Same in a 6 m/s crosswind | 0.15 cal, 0.34 cal | too little: fly in 2.5 m/s or less on the 1.83 m rail and 3 m/s or less on the 2.44 m rail (see the Monte Carlo flight study) |
| Speed when the charge fires with an 8 s, 10 s, 12 s delay | 23, 6, 16 m/s | 10 s is the one to drill |
| Landing energy under the parachute | 18 J | 170 J if the Chute Release stays shut |
| Parachute drag as it opens at the tumble speed | 99 N | the cord is rated 950 lb (4.2 kN) |
| Shock cord length | 4.1 body lengths | |
| Pull on the coupler joint just after burnout | 7 N | upper bound; the joint must hold this and still let go |
| Black powder for 15 psi in the 490 cm³ parachute bay | 0.23 g | 240 N on the coupler, 118 N on the motor retainer |
| Avionics bay vent area | 9.4 mm² | rule of thumb asks for 5.6 mm² |

The stability margin with body lift uses the Galejs model that OpenRocket uses, with the angle of attack set by the crosswind and the rail exit speed. Barrowman alone would show the zero-wind margin at any wind. Every subsystem is described in [docs/design.md](docs/design.md), and [docs/flight_card.md](docs/flight_card.md) has the numbers for the flight card.

![Margin leaving the rail](figures/rail_margin.png)

## 6-DOF model (in progress)

`matlab/fly6.m` flies the same rocket as a rigid body with six degrees of freedom, so the wind can come from any side and the rocket can roll. It reuses the aerodynamics, masses and thrust curve of the planar model, and adds roll from fin cant, roll damping and, as a switch, body lift during the flight. It is checked against the planar model and hand formulas only, not against a flight.

With no fin cant and the wind in the plane of the rail it reproduces the planar model: for winds of 0 to 10 m/s the two apogees differ by less than 1e-9 m.

| H100W, 1.83 m rail | Apogee | Highest roll rate | Sideways at apogee |
|---|---|---|---|
| No wind | 862 m | 0.0 Hz | 0.0 m |
| No wind, every fin canted 0.5° | 862 m | 2.4 Hz | 0.1 m |
| 4 m/s wind, body lift in the flight | 862 m | 0.0 Hz | 0.0 m |
| 4 m/s wind, body lift, every fin canted 0.5° | 862 m | 2.4 Hz | -0.2 m |
| 4 m/s wind, body lift, one fin canted 0.5° | 862 m | 0.8 Hz | 12.1 m |

- With body lift in the flight the rocket turns less into the wind. In a 4 m/s wind it reaches apogee 23 m upwind of the pad, against 50 m without body lift.
- With 0.5° of cant on every fin the roll rate stays below the pitch frequency while the rocket is faster than it left the rail, at most 0.58 of it.

Assumptions added to the planar model's:
- Roll inertia is an estimate from the part masses and radii, 0.0012 kg m² at liftoff. The CAD export does not give it.
- Roll damping is strip theory with the fin's own lift slope, 2.23 per radian. The two-dimensional slope of 2π that OpenRocket uses gives 2.8 times more damping, so the roll rates above may be 2 to 3 times too high.
- Rigid body, mass symmetric about the axis, no Magnus force, no wind on the rail and no tip-off as the rocket leaves it.

`matlab -batch "run('matlab/run_6dof.m')"` rewrites `results/compare_3dof_6dof.csv` (about 80 s), and `matlab -batch "assertSuccess(runtests('matlab/tests'))"` runs the six checks of the model (about 100 s).

## Monte Carlo flight study (in progress)

`matlab/monte_carlo.m` flies the 6-DOF model 1,000 times with the H100W on the 1.83 m rail, body lift included, and draws the inputs below at random for each flight. The seed is fixed, so a rerun gives the same flights. Every spread is normal and cut off at three standard deviations. Nothing here is checked against a flight, and the spreads marked as guesses drive the answers.

| Input | Spread (one standard deviation) | Basis |
|---|---|---|
| Thrust | 6.7% of the thrust at every instant, burn time fixed | the largest standard deviation of total impulse that certification allows ([thrustcurve.org](https://www.thrustcurve.org/info/certification.html)); most motors are tighter |
| Dry mass | 2% on the weighed and CAD parts together, and 30% on each of the epoxy, paint and hardware allowances | guess |
| Drag coefficient | 10% | guess |
| Fin misalignment | 0.5° of cant on each fin separately | guess; [Box et al.](https://eprints.soton.ac.uk/73938/1/boxetal11_20_282_29.pdf) use 0.0087 rad |
| Launch angle | 1° about the 3° downwind tilt, and 10° in direction about downwind | guess |
| Wind | 4 m/s at the pad, 2 m above the ground, growing with height by a 1/7 power law up to 300 m | guess for the profile |
| Gusts | 15% of the pad wind, along and across it, held for the whole flight | guess |

| 1,000 flights, 4 m/s at the pad | Result |
|---|---|
| Apogee | mean 851 m, standard deviation 76 m; 9 in 10 flights between 729 and 972 m |
| Max speed | mean 157 m/s, 95th percentile 174 m/s |
| Landing | 95% ellipse 334 m by 223 m, centred 441 m downwind; 95% of flights within 554 m of the pad |
| Minimum stability margin | mean 0.55 cal, 5th percentile 0.29 cal, lowest 0.07 cal; 58.5% of flights keep 0.5 cal |
| Highest safe wind, 1.83 m rail | 3.3 m/s |
| Highest safe wind, 2.44 m rail | 3.9 m/s |

The highest safe wind is the pad wind up to which at least 95% of the flights keep 0.5 calibers as they leave the rail. Both the 95% and the 0.5 calibers are choices. The minimum margin is taken while the rocket is faster than it left the rail, and in every flight it is the margin leaving the rail.

- **Wind limit.** By this rule the 1.83 m rail is good to 3.3 m/s and the 2.44 m rail to 3.9 m/s. At 4 m/s, 58.5% of the flights keep 0.5 calibers on the 1.83 m rail and 92.1% on the 2.44 m rail. The wind limit is 2.5 m/s on the 1.83 m rail and 3 m/s on the 2.44 m rail. Both are lower than these safe winds, to leave room for the centre of pressure, which the rule does not vary (see below). They stand until a CFD centre of pressure replaces that estimate.
- **What drives it.** The gust along the wind moves the margin leaving the rail by 0.15 cal for one standard deviation; no other input moves it by more than 0.03 cal. Thrust moves the apogee by 64 m and drag by 38 m; the rest move it by 13 m or less.
- **Landing.** With the wind growing with height the rocket with no spread lands 442 m downwind, against 240 m with 4 m/s at every height. The wind profile is a guess.
- **Centre of pressure.** The study does not vary it. A spread of 10 mm on its position would lower the safe wind to 2.8 m/s on the 1.83 m rail and 3.4 m/s on the 2.44 m rail, and 20 mm to 2.2 and 2.6 m/s. The 10 mm is our own estimate, not a published value, and the wind limits are set below the safe winds it gives.
- **Centre of pressure from Fluent (in progress).** `matlab/cp_table.m` reads `fluent/aoa_table.csv`, and `monte_carlo.m` can take that centre of pressure in place of the one from `aero.m`. With it the safe wind is 4.1 m/s on the 1.83 m rail and 4.8 m/s on the 2.44 m rail, with Fluent's own centre of pressure and with crossflow data on the body alike (see [Stability at angle of attack](#stability-at-angle-of-attack-in-progress)). Fluent ran up to 18°, and a flight that leaves the rail at a larger angle is counted as unsafe, so these winds are where 5% of the flights pass 18°: the range of the Fluent runs sets them, not the centre of pressure. The wind limits stay at 2.5 and 3 m/s and still use `aero.m`.
- **Enough flights.** The first 500 flights alone give a mean apogee of 854 m and a safe wind of 3.3 m/s.

![Apogee spread and landing ellipse of the 1,000 flights](figures/mc_flights.png)
![Share of flights that keep 0.5 calibers leaving the rail against the wind at the pad](figures/mc_wind_limit.png)

Assumptions added to the 6-DOF model's:
- Not varied: propellant mass, burn time, parachute and tumble drag, air density, wind direction with height, roll inertia and the centre of pressure.
- The wind does not act on the rocket while it is on the rail, and a gust keeps its value for the whole flight.
- The descent is the planar model's: tumbling at about 18 m/s down to 150 m, then under the parachute, drifting with the wind at each height.
- After the rail the time step is 5 ms instead of 1 ms, which changes the apogee by less than 0.1 m.

`matlab -batch "run('matlab/run_monte_carlo.m')"` rewrites `results/mc_flights.csv`, `mc_summary.csv`, `mc_wind_limit.csv` and `mc_sensitivity.csv` (about 26 minutes), `matlab -batch "run('matlab/run_cp_cases.m')"` rewrites `results/mc_cp_cases.csv` (about 4 minutes), and `matlab/tests/test_monte_carlo.m` holds the seven checks of the study.

## Stability at angle of attack (in progress)

Fluent on the whole rocket, with fins and base, puts the margin leaving the 1.83 m rail in a 4 m/s crosswind at 1.25 to 1.67 calibers, against 0.56 from `aero.m` at the same conditions (0.57 above, after the mass update). The range comes from the turbulence model. Nothing here is measured on the rocket, so the wind limits above still use `aero.m`.

![Stability margin against angle of attack](figures/aoa_margin.png)

*Fluent and published crossflow data both put the margin at 13.7° above the 0.56 calibers of `aero.m`.*

| 13.748°, 16.83 m/s | CN | CP | Margin |
|---|---|---|---|
| Fully turbulent (k-omega SST), 376,305 cells | 6.060 | 896.5 mm | 1.66 cal |
| Same, 512,053 cells | 6.061 | 897.3 mm | 1.67 cal |
| Same, 777,439 cells | 6.034 | 897.4 mm | 1.67 cal |
| Same, 512,053 cells, wind onto a fin | 6.027 | 899.5 mm | 1.71 cal |
| Transition SST, 512,053 cells | 6.516 | 873.3 mm | 1.25 cal |

- **Why it is above `aero.m`.** The fins agree: CN 3.94 in Fluent, 3.64 in `aero.m`, both centred near 1,015 mm. But the fins also push on the tube beside them, with 0.20 to 0.24 of their own force in the k-omega SST runs, centred near 985 mm. `aero.m` leaves that out.
- **Which turbulence model.** The k-omega SST run gives the bare tube a crossflow drag coefficient of 0.76 and the transition run 1.26. [Jorgensen, NASA TN D-6996](https://ntrs.nasa.gov/api/citations/19730006261/downloads/19730006261.pdf) gives 1.2 for laminar flow over a long cylinder, times about 0.76 for a body this slender (read off his figure 4). With his formula for the nose and tube and Fluent's fins, the margin at 13.748° is 1.27 calibers. That is close to the transition run, so the fully turbulent margins look too high.
- **Checks.** The three meshes, each 1.24 to 1.25 times finer on the surface than the last, agree within 0.9 mm on the CP, but CN does not fall or rise steadily with mesh size, so there is no formal grid-convergence figure. Forces are steady in every case. Average y+ is 0.9 to 1.4 on the nose, tube and fins, slightly over the target of 1. From 0 to 4° the normal force rises 37% faster than Barrowman, outside the 15% I had set; the force on the tube beside the fins explains most of it.
- **Not done.** A full model to check the half model (its mesh failed three times), and the transition model at other angles, meshes or inlet turbulence. It ran once, with 0.5% turbulence at the inlet, which decays to about 0.15% at the rocket by my estimate.

Setup: half model with a symmetry plane, steady, constant density 1.2077 kg/m³, second order, 1,000 iterations; no rail buttons, launch rail, motor plume or roll. The CG is 801.4 mm from the nose tip. `fluent/make_geometry_mm.py` (needs CadQuery) and `fluent/run_aoa.py` (needs PyFluent, on Windows) build the meshes and run the cases, and `fluent/aoa_body_load.py` gives the force along the tube. `python fluent/aoa_margin.py` rebuilds `aoa_margin.csv` from the Fluent forces in `aoa_table.csv` and `aoa_carryover.csv`. The case files stay on the desktop.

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

Two independent estimates for the 4.5 mm ABS fins:

- **NACA TN 4197:** 364 m/s.
- **Ansys modes and Theodorsen strip theory** on the 75% span section: 377 m/s, the lowest of six cases (two root clamps, three elastic axis positions). The first bending mode is 158 Hz and the first torsion mode 412 Hz with the root clamped at the body surface, or 136 Hz and 367 Hz clamped at the motor tube. The softer root gives the lowest speed. A finer mesh changes the frequencies by less than 0.01%.

![Flutter](figures/flutter.png)
![Modes](figures/fin_modes.png)

Both use solid ABS at room temperature (E = 2.3 GPa, the weaker print direction). Sparse infill would lower the result, so the fins need to print solid.

## Printing

F370, ABS, all three parts fit on one tray. Print the fin can standing on its aft face and the nose on its shoulder, both solid walls. Files are in `out/`.

| Part | Volume | Size |
|---|---|---|
| Nose cone | 6.2 in³ | 57 × 57 × 347 mm |
| Fin can | 14.9 in³ | 179 × 206 × 230 mm |
| Avionics sled | 1.2 in³ | 47 × 110 × 9 mm |

## Drawings (in progress)

`drawings/` holds one dimensioned A3 sheet for each part that is printed or drilled, and an A2 assembly sheet with the exploded view and parts list. SolidWorks draws them from the same parts through `macros/drawings.swb`; hole stations and materials on each sheet come from `design.json`. Check them against the real tubes and motor before cutting or drilling.

![Assembly drawing](drawings/L1R3-10_Rocket_L1_assembly.png)

## Cost

About $568 with everything, including $62 for the motor, $140 for the Chute Release and $100 for the altimeter and battery, which are not needed to certify. Prices are from 2026-12-19, before shipping, tax and club membership. See [docs/parts.csv](docs/parts.csv) and [docs/L1_certification.md](docs/L1_certification.md).

## Assumptions

- Cardboard 0.90 g/cm³, plywood 0.65 g/cm³, ABS-M30 1.04 g/cm³ (Stratasys data sheet, ASTM D792), aluminium 2.70 g/cm³ (avionics bay rods, retainer). Weigh the real parts and rerun.
- The motor, retainer, rail buttons and altimeter are envelope models from published or approximate dimensions. No vendor CAD files were found for them (searched 2026-12-26).
- The H100W case is drawn 155 mm long, from the AeroTech DMS sheet (ThrustCurve lists 153 mm). It is provisional until the motor is measured, and changes only the CAD envelope: the flight model takes the motor from `motors/`.
- The motor ships with a 14 s delay, drilled in 2 s steps to the simulated coast time (10 s here).
- Parachute drag coefficient 0.8, rail 1.83 m tilted 3° downwind, launch site at 120 m and 15 °C.
- Constant wind with height, no gusts, no roll.

## Revisions

| | Liftoff mass | Stability | Apogee | Change |
|---|---|---|---|---|
| 1 | 1182 g | 1.62 cal | 882 m | first design |
| 2 | 1199 g | 1.61 cal | 872 m | Chute Release (17.5 g), dark blue nose and fins |
| 3 | 1190 g | 1.90 cal | 862 m | fins 90 mm span and 4.5 mm thick, set 7 mm further aft; aluminium rods in the avionics bay. Margin leaving the rail in a 4 m/s crosswind 0.17 to 0.57 cal |

Revision 3 was first published at 1194 g with ABS at 1.05 g/cm³; the data sheet value of 1.04 g/cm³ takes 3.6 g off the printed parts and moves the CG 0.5 mm forward.

The cases compared for revision 3 are in `results/trade_rev3.csv`, written by `matlab/trade_rev3.m`. Only the row that matches `design.json` uses SolidWorks masses; the others are estimates.

## Layout

| Folder | Contents |
|---|---|
| `design.json` | every dimension, used by all the tools |
| `macros/` | SolidWorks macros that build the parts and the assembly |
| `matlab/` | aerodynamics, flight, flutter |
| `ansys/` | fin modes and the section flutter check |
| `fluent/` | nose meshes, solver script, drag table; rocket geometry, forces and margins at angle of attack |
| `results/` | tables behind the figures |
| `out/` | STLs, part masses |
| `drawings/` | part drawings and the assembly drawing with its parts list (PDF) |
| `docs/` | design description, flight card, parts list, certification notes |

Native SolidWorks files are not kept here.

## Reproduce

Run from a clone, in this order. Each step reads what the one before wrote, and every output is committed, so any step can be rerun on its own.

1. **CAD (Windows, SolidWorks):** `macros/rebuild.sh` runs `macros/gen_cad.py` (macros and `out/place.csv` from `design.json`), then each macro through `macros/run_sw.ps1`, which writes the STLs, part masses and views to `out/`, and `macros/shots.py` crops the views. Run `macros/run_sw.ps1 drawings` after step 2 for the drawings, which quote the flight numbers. `gen_cad.py` writes the path of your clone into the macros; `run_sw.ps1` expects SolidWorks at `D:\SOLIDWORKS`.
2. **Mass, stability and flight (MATLAB, any OS):** `matlab -batch "run('matlab/run_all.m')"` rewrites `results/*.csv` and ends with two checks (the launch mass closes, and apogee is below the drag-free bound) and prints the TN 4197 flutter speed.
3. **Fin modes and nose drag (licensed Ansys and Fluent):** `ansys/fin_modal.py` and `fluent/run_nose.py`. `python ansys/section_flutter.py` reruns the strip-theory check from the committed modes without Ansys.
4. **Figures (Python):** `python style/figures.py` redraws `figures/` from the tables.
5. **Checks:** `pip install -r requirements.txt`, then `pytest`. The tests rerun the STL and flutter checks and compare the README flight, motor, nose drag and flutter numbers with the committed results. GitHub Actions runs them on each push.

## License

MIT, see [LICENSE](LICENSE). The motor files in `motors/` come from [ThrustCurve.org](https://www.thrustcurve.org) and are not covered by it.
