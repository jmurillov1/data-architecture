#!/usr/bin/env bash
# Prueba de principio a fin (docente): levanta todo desde cero y corre las 4 estaciones.
set -u; cd "$(dirname "$0")"
docker compose down -v >/dev/null 2>&1
docker compose up -d
echo "Esperando a Airflow…"; until docker compose exec -T airflow airflow dags list 2>/dev/null | grep -q s6_e4_reintento; do sleep 5; done
./correr.sh reiniciar
for e in e1 e2 e3 e4; do ./correr.sh $e; echo; done
./correr.sh comparar
