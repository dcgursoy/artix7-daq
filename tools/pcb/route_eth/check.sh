#!/bin/bash
# check.sh DIR : clear.py, delays.py, pairs.py, vias.py on DIR/ethernet.psv together with the other blocks
D=$1; H=$(cd "$(dirname "$0")" && pwd); C=$H/../checks; P="uv run --no-project --with numpy --with shapely python"
F=$(ls $H/../copper/*.psv | grep -v ethernet.psv)
$P $C/merge.py $F $D/ethernet.psv -o $D/merged.psv | grep -v "^  PROBLEM.*README"
$P $C/clear.py $D/merged.psv --only ethernet --json $D/clear.json > $D/clear.txt; tail -${2:-60} $D/clear.txt
$P $H/nets.py $D/merged.psv
