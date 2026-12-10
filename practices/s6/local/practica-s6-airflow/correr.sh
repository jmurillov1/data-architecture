#!/usr/bin/env bash
# Práctica S6 · pista B. Uso: ./correr.sh <estación> [opción]   (ver ./correr.sh ayuda)
set -uo pipefail
cd "$(dirname "$0")"
AF="docker compose exec -T airflow airflow"
PSQL="docker compose exec -T pg_almacen psql -U almacen -d almacen -q -P pager=off"

dag() {   # dispara un DAG (como el botón Trigger de la interfaz), espera y muestra las líneas de la práctica
  local rid="s6__$(date +%Y%m%d%H%M%S%N)"
  $AF dags trigger "$1" -c "$2" -r "$rid" >/dev/null 2>&1
  docker compose exec -T airflow python /opt/airflow/herramientas/esperar_y_mostrar.py "$1" "$rid" 2>/dev/null
}
anotar() {   # guarda lo que ve el tablero en la tabla de comparar (si repite una estación, reemplaza la fila anterior)
  $PSQL -c "UPDATE resultados SET facturas = (SELECT count(*) FROM ventas WHERE fecha = '2026-11-23') WHERE escenario = '$1' AND diseno = '$2';
             INSERT INTO resultados(escenario, diseno, facturas) SELECT '$1', '$2', (SELECT count(*) FROM ventas WHERE fecha = '2026-11-23')
             WHERE NOT EXISTS (SELECT 1 FROM resultados WHERE escenario = '$1' AND diseno = '$2');"; }
preparar() { echo "-- preparado: 23 nov $1 (s6_preparar con dia_23=$1)"; dag s6_preparar "{\"dia_23\":\"$1\"}" >/dev/null; }

case "${1:-ayuda}" in
  e1)  echo "== E1a: noche normal"; preparar vacio
                  dag s6_e1_silencioso '{"modo":"ok"}'
       echo; echo "== E1b: la API está en mantenimiento"; dag s6_e1_silencioso '{"modo":"caida"}'
       anotar "API caída (responde vacío)" "sin controles" ;;
  e2)  preparar cargado
       echo "== E2a: API caída, ahora con control"; dag s6_e2_control '{"modo":"caida"}' || true
       anotar "API caída (responde vacío)" "con control de filas"
       preparar vacio
       echo; echo "== E2b: el proveedor entrega solo una parte"; dag s6_e2_control '{"modo":"parcial"}' ;;
  e3)  preparar cargado
       echo "== E3a: reproceso del 23, la conexión se corta en la página 3"; dag s6_e3_publicacion '{"diseno":"directo","modo":"corte"}' || true
       anotar "Corte a mitad de la carga" "sin controles"
       preparar cargado
       echo; echo "== E3b: el mismo corte, con escribir → auditar → publicar"; dag s6_e3_publicacion '{"diseno":"wap","modo":"corte"}' || true
       anotar "Corte a mitad de la carga" "con staging y publicación atómica"
       echo; echo "== E3c: noche normal con el patrón completo"; dag s6_e3_publicacion '{"diseno":"wap","modo":"ok"}' ;;
  e4)  preparar vacio
       echo "== E4a: la API falla una vez en la página 3; un reintento; carga que agrega"; dag s6_e4_reintento '{"carga":"agregar"}'
       anotar "Falla pasajera + reintento" "carga que agrega sin clave"
       preparar vacio
       echo; echo "== E4b: la misma falla y el mismo reintento; carga por clave"; dag s6_e4_reintento '{"carga":"clave"}'
       anotar "Falla pasajera + reintento" "carga por clave (idempotente)" ;;
  preparar) dag s6_preparar "{\"dia_23\":\"${2:-cargado}\"}" ;;
  tablero)  $PSQL -c "SELECT count(*) AS facturas, sum(total) AS total FROM ventas WHERE fecha = '2026-11-23';" ;;
  comparar) echo "== Qué ve el consumidor (correcto: 40 facturas)"
            $PSQL -c "SELECT escenario, diseno, facturas FROM resultados ORDER BY orden;"
            echo "== Avisos";   $PSQL -c "SELECT tarea, mensaje FROM avisos ORDER BY hora;"
            echo "== Bitácora"; $PSQL -c "SELECT dag, leidas, escritas, round(segundos, 1) AS segundos, to_char(hora, 'HH24:MI:SS') AS hora, estado FROM bitacora ORDER BY bitacora.hora;" ;;
  reiniciar) $PSQL -c "TRUNCATE resultados, avisos, bitacora;" && echo "Resultados, avisos y bitácora vacíos." ;;
  *) cat <<'AYUDA'
Uso: ./correr.sh <opción>
  e1         Estación 1 · fallo silencioso (la API responde vacío)
  e2         Estación 2 · control de filas: qué detiene y qué alerta
  e3         Estación 3 · publicación atómica (corte a mitad de la carga)
  e4         Estación 4 · reintento con y sin clave
  comparar   Tabla final, avisos y bitácora
  tablero    Lo que ve el tablero ahora para el 23 nov
  preparar cargado|vacio   Deja el 23 nov con sus 40 facturas o vacío
  reiniciar  Vacía la tabla de comparar, los avisos y la bitácora
AYUDA
  ;;
esac
