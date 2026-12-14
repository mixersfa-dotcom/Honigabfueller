#!/usr/bin/env bash
# Kompletter Durchlauf: Bibliothek -> Platine -> Autorouter (Freerouting) -> Flächen -> DRC -> Fertigungsdaten
set -euo pipefail
cd "$(dirname "$0")"
python3 make_lib.py
python3 make_sch.py
python3 check_netlist.py
kicad-cli sch export pdf -o schaltplan_platine.pdf honigabfueller.kicad_sch
python3 make_pcb.py
python3 make_pro.py
python3 route_prep.py honigabfueller.kicad_pcb
JAR=${FREEROUTING_JAR:-freerouting.jar}
timeout 1200 xvfb-run -a java -jar "$JAR" -de honigabfueller.dsn -do honigabfueller.ses -mp 100 -inc GNDPLANE --gui.enabled=false --router.max_passes=100 --router.optimizer.max_passes=30 || true
test -s honigabfueller.ses
python3 route_import.py honigabfueller.kicad_pcb honigabfueller.ses
python3 fab.py
