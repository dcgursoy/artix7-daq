#!/bin/sh
# build.sh route.json [outdir]   copper, VREF, own check, Altium copper file (ddr.psv) and pictures from a router result
# Whole chain: python prep.py (reads the project)  ->  node tune.mjs work 4 tf=.3 (cold start, optional)
#   ->  node search.mjs route.json work 5 80 tf=.3 vref=1 (improves or repairs route.json, writes work/best.json)  ->  sh build.sh work/best.json
# After a change of floorplan.csv or of another copper file run prep.py and search.mjs again: blocked lines are taken out and put back.
cd "$(dirname "$0")" && O=${2:-.} && node finish.mjs "$1" "$O/plan_lines.txt" && node vref.mjs "$O/plan_lines.txt" "$O/plan.txt" && rm "$O/plan_lines.txt" && python check.py "$O/plan.txt" "$O/delays.csv"; R=$?
python export.py "$O/plan.txt" "$O/ddr.psv" && python plot.py "$O/plan.txt" "$O"; exit $R
