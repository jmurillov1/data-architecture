#!/usr/bin/env bash
# ============================================================
# create_source.sh · crea y llena el SISTEMA DE VENTAS simulado (contenedor source_db).
#
# Qué hace, en orden:
#   1. Espera a que el contenedor source_db acepte conexiones.
#   2. Ejecuta source_system/01_schema.sql dentro de source_db: crea las 7 tablas vacías
#      (borra las anteriores si existían).
#   3. Ejecuta source_system/02_data.sql: carga las filas (1 878 facturas, 4 708 líneas…).
#   4. Cuenta las filas de cada tabla y muestra una factura de ejemplo.
#
# Es el «antes» de la práctica: la base que usan las cajas de la cadena. El almacén todavía no sabe
# nada de ella; los datos llegan al almacén recién cuando corre la tarea extract del DAG (la ingesta).
# Se puede repetir: deja la fuente siempre en el mismo estado.
# Uso: ./create_source.sh
# ============================================================
set -euo pipefail
cd "$(dirname "$0")"

PSQL="docker compose exec -T -e PGOPTIONS=-cclient_min_messages=warning source_db psql -U ventas -d ventas -q -P pager=off -v ON_ERROR_STOP=1"

echo "== Creando el sistema de ventas simulado (contenedor source_db)"
echo "1. Esperando a que source_db acepte conexiones…"
for _ in $(seq 1 30); do
  docker compose exec -T source_db pg_isready -U ventas >/dev/null 2>&1 && break
  sleep 2
done
docker compose exec -T source_db pg_isready -U ventas >/dev/null 2>&1 \
  || { echo "source_db no responde. ¿Ejecutó docker compose up -d? Mire: docker compose ps"; exit 1; }

# tr -d '\r' quita los finales de línea de Windows (CRLF): si el archivo se guardó en un editor de
# Windows, sin esto los valores quedarían con un carácter invisible al final («Sierra\r»).
echo "2. Creando las tablas (source_system/01_schema.sql)"
[ -f source_system/01_schema.sql ] || { echo "Falta source_system/01_schema.sql (paso 5 de la guía)"; exit 1; }
tr -d '\r' < source_system/01_schema.sql | $PSQL

echo "3. Cargando los datos (source_system/02_data.sql)"
[ -f source_system/02_data.sql ] || { echo "Falta source_system/02_data.sql (paso 5 de la guía)"; exit 1; }
tr -d '\r' < source_system/02_data.sql | $PSQL

echo "4. Lo que quedó en el sistema de ventas:"
$PSQL -c "
SELECT 'sucursal_fuente' AS tabla, count(*) AS filas FROM sucursal_fuente UNION ALL
SELECT 'cliente_fuente',   count(*) FROM cliente_fuente  UNION ALL
SELECT 'producto',         count(*) FROM producto        UNION ALL
SELECT 'factura',          count(*) FROM factura         UNION ALL
SELECT 'factura_linea',    count(*) FROM factura_linea   UNION ALL
SELECT 'factura_promocion',count(*) FROM factura_promocion UNION ALL
SELECT 'cambio_region',    count(*) FROM cambio_region;"
echo "Una factura de ejemplo, la 1004 (cabecera y sus 4 líneas):"
$PSQL -c "SELECT factura_id, fecha, sucursal_id, cliente_id, total FROM factura WHERE factura_id = 1004;"
$PSQL -c "SELECT factura_id, linea, producto_id, cantidad, importe FROM factura_linea WHERE factura_id = 1004 ORDER BY linea;"
echo "Listo. Véalo en http://localhost:18082 (pgweb del sistema de ventas)."
echo "El almacén (http://localhost:18081) sigue vacío hasta la ingesta: ./run.sh etl"
