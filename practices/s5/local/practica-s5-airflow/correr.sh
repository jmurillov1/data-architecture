#!/usr/bin/env bash
# Ejecuta un DAG de la práctica de punta a punta y muestra solo las líneas que importan.
#   ./correr.sh s5_copia_completa
#   ./correr.sh s5_watermark '{"modo": "insert"}'
#   ./correr.sh s5_ventana   '{"dia": "2026-11-26", "ventana": 3}'
#   ./correr.sh comparar                      (tabla comparativa de la estación 6)
#   ./correr.sh s5_cdc '{}' --todo            (con el log completo de Airflow)
set -euo pipefail
cd "$(dirname "$0")"

if [ "${1:-}" = "" ]; then
  echo "Uso: ./correr.sh <dag_id> ['{\"parametro\": valor}'] [--todo]   |   ./correr.sh comparar"
  exit 1
fi

if [ "$1" = "comparar" ]; then
  docker compose exec -T airflow python /opt/airflow/scripts/comparar.py
  exit 0
fi

DAG="$1"
CONF="${2:-}"
[ -z "$CONF" ] && CONF='{}'

# airflow dags test: un DagRun completo en un solo proceso, sin esperar al scheduler
if [ "${3:-}" = "--todo" ]; then
  docker compose exec -T airflow airflow dags test "$DAG" -c "$CONF"
else
  docker compose exec -T airflow airflow dags test "$DAG" -c "$CONF" 2>&1 | sed -nE \
    -e 's/.*\[DAG TEST\] starting task_id=([^ ]+).*/· tarea \1/p' \
    -e 's/^.*(S5 \|)/  \1/p' \
    -e 's/.*DagRun Finished: dag_id=([^,]+),.*run_duration=([0-9.]+),.*state=([a-z]+),.*/DagRun \1: \3 (\2 s)/p' \
    -e '/ERROR|Traceback|Error:/p'
fi
