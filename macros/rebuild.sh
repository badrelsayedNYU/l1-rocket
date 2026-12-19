#!/bin/sh
# full CAD rebuild: parts, assembly (mass, interference, views), exploded layout
cd "/d/SOILDWORKS HUB/Rocket" && python macros/gen_cad.py && rm -f out/part_mass.csv
for m in parts asm asm_exploded; do powershell -NoProfile -ExecutionPolicy Bypass -File macros/run_sw.ps1 $m 520 | tee out/log_$m.txt; done
python macros/shots.py
