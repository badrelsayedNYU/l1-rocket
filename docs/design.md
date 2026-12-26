# Design description, revision 3

What every part of the rocket is, how it is held, and the check behind it. Numbers come from `design.json`, `results/` and `ansys/`; nothing has been built or flown.

## Mass budget

| Group | Mass |
|---|---|
| Nose cone | 106 g |
| Payload tube | 61 g |
| Avionics bay | 117 g |
| Recovery | 146 g |
| Booster tube | 86 g |
| Motor mount and retainer | 73 g |
| Fin can with fins | 254 g |
| Rail buttons | 2 g |
| Epoxy, paint and small hardware (allowances) | 85 g |
| **Dry, without motor** | **929 g** |
| AeroTech H100W, loaded | 261 g |
| **Liftoff** | **1190 g** |

Part by part with stations: `results/mass_table.csv`. The CG is 804 mm from the nose tip at liftoff and 777 mm at burnout; the CP is at 913 mm.

## Airframe

- LOC 54 mm cardboard tube, 57.4 mm outside and 54.4 mm inside: a 254 mm payload tube, a 25.4 mm switch band and a 355.6 mm booster tube.
- The 139.7 mm coupler of the avionics bay joins the two tubes, with 57 mm (one body diameter) inside each.
- Three plastic rivets hold the nose in the payload tube and three hold the avionics bay in it, so the top half comes apart for the battery. The booster slides off the coupler: that is the one joint that separates in flight.
- One 3 mm vent hole in each tube lets the pressure inside follow the outside on the way up.

## Nose cone

- Von Karman, 287 mm long (5:1), 2.4 mm wall, printed in ABS with a 60 mm shoulder. 106 g.
- Fluent runs of this shape and two others are in the README. At this rocket's speed the nose drag is nearly all skin friction.

## Fins and fin can

- One printed ABS part, 254 g: a 185 mm tube with a 2.4 mm wall, a 45 mm shoulder that glues into the booster tube, and three rings inside that centre the motor tube.
- Three fins, root 150 mm, tip 60 mm, span 90 mm, leading edge swept back 100 mm, 4.5 mm thick with rounded edges. Each fin carries on through the wall as a web to the motor tube.
- Revision 3 made the fins larger and thicker and moved them 7 mm aft. The reason is the crosswind case: body lift moves the CP forward at angle of attack, and revision 2 kept only 0.17 calibers leaving the rail in a 4 m/s crosswind. Revision 3 keeps 0.57.
- Flutter: 364 m/s by NACA TN 4197 and 377 m/s by Ansys modes with strip theory, against a top speed of 158 m/s. Margin 2.31 on the lower one. First bending and torsion modes are 136 Hz and 367 Hz with the softer root.
- The fins must print solid. The flutter numbers use room-temperature ABS.
- SolidWorks finds no interference in the 24-part assembly, and the STL is closed and fits the F370 tray (`out/stl_check.py`).

## Motor mount and retention

- A 279.4 mm LOC 38 mm motor tube runs through the three printed rings and one plywood centering ring ahead of the fin can. It is long enough for the 38 mm I motors.
- An Aero Pack RA38P retainer is bonded to the 10 mm of motor tube that sticks out behind the fin can. Use the adhesive its instructions ask for.
- Thrust path: motor thrust ring, retainer and motor tube, the glued rings, the fin can, its shoulder step, the booster tube. Peak thrust is 130 N and peak acceleration 10.2 g.
- The ejection charge pushes the motor aft with about 118 N at 15 psi. The retainer cap takes that, so it must be screwed fully on.
- The 29 mm motors in the README table need a 29 to 38 mm adapter, which is not in the parts list.

## Recovery

- Single deployment by the motor's own charge at apogee, through the motor tube into the parachute bay (211 mm long, 490 cm³ empty).
- 36 in parachute with a 106 mm spill hole, wrapped in a flame-resistant blanket and held shut by a Jolly Logic Chute Release down to 150 m. Descent is about 18 m/s tumbling (estimate), then 5.8 m/s under the parachute, which lands with 18 J.
- 15 ft of 950 lb Kevlar cord, 4.1 body lengths. Parachute drag as it opens at the tumble speed is about 99 N.
- Forward anchor: the 10-24 eyebolt in the aft lid of the avionics bay. The load goes through the two threaded rods to the forward lid and the coupler.
- Aft anchor: the cord is looped around the motor tube behind the plywood centering ring, through a notch filed in the ring, and epoxied. **This loop is not in the CAD model.**
- Delay: apogee comes 10.3 s after burnout, so drill the 14 s delay to 10 s. At 10 s the rocket is moving at 6 m/s when the charge fires; at 8 s it is 23 m/s and at 12 s 16 m/s.
- Charge: 0.23 g of black powder gives 15 psi in the empty bay, which is 240 N on the coupler. The motor comes with its own charge; its size is not checked here.
- Joint fit: just after burnout drag pulls the booster back from the top half with up to 7 N. The coupler must hold that and still slide off under the charge. Test: lift the rocket by the nose, and the booster (about 0.9 kg with motor) must not slide off.

## Avionics bay

- LOC 2.14 in bay: coupler, switch band, two plywood lids, two 10-24 rods. From revision 3 the rods are aluminium, 33 g lighter than the steel pair.
- A printed sled on the rods carries a Featherweight Blue Jay altimeter and a 400 mAh LiPo. The altimeter only records the flight. It fires nothing, and the flight certifies without it.
- Three 2 mm vent holes in the switch band, 9.4 mm² for a 292 cm³ bay. The usual rule (one 1/4 in hole per 100 in³) asks for 5.6 mm².

## Rail buttons and launch

- Two 1010 buttons at 900 mm and 1085 mm from the nose tip, each screwed into a boss printed inside the fin can.
- Speed leaving a 1.83 m rail is 16.3 m/s, counted when the forward button leaves. A 2.44 m rail gives 19.5 m/s.
- In a 4 m/s crosswind the angle of attack leaving the rail is 14° and the margin 0.57 calibers (0.74 on the longer rail). At 6 m/s it is 0.15. Fly in 2.5 m/s or less on the 1.83 m rail and 3 m/s or less on the 2.44 m rail, and ask for the longer rail: with the spreads of the Monte Carlo flight study (in progress), 95% of the flights keep 0.5 calibers only up to 3.3 m/s on the 1.83 m rail and 3.9 m/s on the 2.44 m rail, and up to 2.8 and 3.4 m/s with our own estimate of 10 mm for the uncertainty of the centre of pressure.

## A person must check before flight

- Balance the finished rocket with the motor in. The balance point must be at 804 mm from the nose tip or further forward. Weigh it and rerun `matlab/run_all.m` if it is more than about 50 g off.
- Retainer bonded and its cap tight. Pull on the motor by hand.
- Coupler fit, by the lift test above. Parachute and cord slide out of the booster freely.
- Chute Release charged, set to 500 ft, and tested on the ground with the packed parachute.
- Delay drilled to 10 s with the AeroTech tool.
- Flight card ([flight_card.md](flight_card.md)) and the rocket shown to the range safety officer.

## Not done

- Landing loads on the printed fins and can are not analysed.
- The aft cord anchor is not modelled.
- The motor's own ejection charge has not been compared with the 0.23 g above.
- NAR or Tripoli, the launch site and the date are still open.
