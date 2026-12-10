#!/usr/bin/env bash
# ============================================================
# run.sh · los comandos de la práctica, para no escribir comandos largos de Docker en clase.
#
# Cada comando es un atajo de algo que también se puede hacer a mano:
#   - los ejercicios ejecutan un archivo de exercises/ con psql dentro del contenedor warehouse;
#   - etl y scd-airflow disparan un DAG (como el botón Trigger de Airflow) y muestran su avance;
#   - links y airflow-password ayudan a abrir las interfaces.
# Uso: ./run.sh <comando>      La lista completa: ./run.sh help
# ============================================================
set -uo pipefail
cd "$(dirname "$0")"

# psql dentro del contenedor del almacén (-T: sin terminal interactiva; ON_ERROR_STOP: se detiene en el primer error)
PSQL="docker compose exec -T -e PGOPTIONS=-cclient_min_messages=warning warehouse psql -U almacen -d almacen -q -P pager=off -v ON_ERROR_STOP=1"
# la línea de comandos de Airflow, dentro de su contenedor
AIRFLOW="docker compose exec -T airflow airflow"

# Los ejercicios trabajan sobre los datos ya ingeridos (esquema staging del almacén).
require_ingestion() {
  [ "$($PSQL -tAc "SELECT to_regclass('staging.factura') IS NOT NULL" 2>/dev/null)" = "t" ] && return 0
  echo "Todavía no hay datos en el almacén. Primero:"
  echo "  ./create_source.sh   (paso 8: crea el sistema de ventas)"
  echo "  ./run.sh etl         (paso 11: la ingesta)"
  exit 1
}

run_exercise() {
  [ -f "exercises/$1.sql" ] || { echo "Falta exercises/$1.sql: créelo con la guía paso a paso (pasos 12 a 17)."; return 1; }
  $PSQL -f "/exercises/$1.sql"
}

# Dispara un DAG (como el botón Trigger de la interfaz), espera a que termine y muestra sus líneas «S7 |».
#   airflow dags trigger <dag_id>   crea una ejecución (DagRun) del DAG
#     -c '<json>'                   la configuración de esa ejecución: llega a las tareas como params
#     -r <run_id>                   el nombre de la ejecución; lo usamos después para leer sus logs
trigger_dag() {
  local run_id="manual__$(date +%Y%m%d%H%M%S%N)"
  # Si acaba de guardar una versión nueva del DAG, espera a que Airflow la haya leído.
  local waited; waited=$(docker compose exec -T airflow python /opt/airflow/tools/wait_for_dag.py "$1" 2>/dev/null); local ok=$?
  echo "$waited" | grep "^S7 |"
  [ $ok -eq 0 ] || return 1
  $AIRFLOW dags trigger "$1" -c "$2" -r "$run_id" >/dev/null 2>&1 \
    || { echo "No se pudo disparar $1. ¿Ya terminó de arrancar Airflow (1-2 min)? Compruebe con ./run.sh dags"; return 1; }
  echo "   Véalo en Airflow: http://localhost:18080/dags/$1/runs/$run_id"
  docker compose exec -T airflow python /opt/airflow/tools/wait_and_show.py "$1" "$run_id" 2>/dev/null
}

# Pausa para predecir antes de ver la salida. NO_PAUSE=1 la desactiva (para comprobar la instalación).
wait_for_prediction() {
  if [ "${NO_PAUSE:-0}" != "1" ]; then
    echo; read -r -p ">> Escriba su predicción (en el chat de la clase o en un papel), con «porque…», y presione Enter para ver la salida real " _; echo
  fi
}

predict_and_reveal() { run_exercise "$1_predict"; wait_for_prediction; run_exercise "$1_reveal"; }

case "${1:-help}" in
  links)
    echo "Airflow (el orquestador)          http://localhost:18080   usuario admin · contraseña: ./run.sh airflow-password"
    echo "pgweb · almacén (warehouse)       http://localhost:18081"
    echo "pgweb · sistema de ventas (source) http://localhost:18082"
    echo
    docker compose ps --format '{{.Service}}\t{{.State}} {{.Health}}' ;;
  airflow-password)
    # Airflow standalone genera la contraseña de «admin» al arrancar y la guarda en este archivo
    pw=$(docker compose exec -T airflow cat /opt/airflow/simple_auth_manager_passwords.json.generated 2>/dev/null)
    [ -n "$pw" ] || { echo "Airflow aún no termina de arrancar (1-2 min). Repita en un momento."; exit 1; }
    echo "Usuario y contraseña de Airflow: $pw"
    echo "Entre en http://localhost:18080" ;;
  dags)
    listed=$($AIRFLOW dags list 2>&1)
    if echo "$listed" | grep -qE "sales_star_etl|branch_region_scd"; then echo "$listed" | grep -E "dag_id|sales_star_etl|branch_region_scd"
    elif echo "$listed" | grep -q "No data found"; then echo "Airflow está listo pero todavía no leyó ningún DAG de airflow/dags/. Espere 10 segundos y repita."
    else echo "Airflow aún no termina de arrancar (1-2 min). Repita en un momento."; fi ;;
  etl)
    echo "== DAG sales_star_etl (con las tareas que tenga su versión del archivo: extract, transform, load)"
    echo "   Abra http://localhost:18081 (pgweb del almacén) y refresque mientras corre."
    trigger_dag sales_star_etl "{\"seconds_per_month\":${2:-2}}" ;;
  grain)      require_ingestion; predict_and_reveal grain ;;
  scd)        require_ingestion; predict_and_reveal scd ;;
  scd-airflow)
    require_ingestion
    echo "== El cambio de región en Airflow (DAG branch_region_scd), como tipo 1 y como tipo 2"
    echo "PREDIGA: ¿cuánto vende Sierra en 2025 con cada tipo? ¿termina en verde?"; wait_for_prediction
    echo "-- tipo 1"; trigger_dag branch_region_scd '{"scd_type":1}'
    echo; echo "-- tipo 2"; trigger_dag branch_region_scd '{"scd_type":2}' ;;
  questions)  require_ingestion; run_exercise business_questions ;;
  red-demo)   # control de calidad en rojo: rompe el grano en staging y vuelve a ejecutar solo la tarea load
    require_ingestion
    [ "$($PSQL -tAc "SELECT to_regclass('public.hecho_ventas') IS NOT NULL")" = "t" ] \
      || { echo "Todavía no hay estrella publicada: termine el paso 16 (la tarea load) y ejecute ./run.sh etl"; exit 1; }
    echo "== Un control de calidad en rojo (después de ./run.sh etl)"
    echo "   1. Se duplica la línea 1 de la factura 1004 en staging.hecho_ventas"
    $PSQL -c "INSERT INTO staging.hecho_ventas SELECT * FROM staging.hecho_ventas WHERE factura_id = 1004 AND linea = 1;" \
      || { echo "No existe staging.hecho_ventas: ejecute primero ./run.sh etl"; exit 1; }
    echo "   2. Clear de la tarea load en la última ejecución (igual que el botón Clear de la interfaz)"
    run_id=$($AIRFLOW dags list-runs sales_star_etl -o plain 2>/dev/null | awk 'NR==2{print $2}')
    $AIRFLOW tasks clear sales_star_etl -t '^load$' -y >/dev/null 2>&1
    echo "   Véalo en Airflow: http://localhost:18080/dags/sales_star_etl/runs/$run_id"
    echo "PREDIGA: ¿verde o rojo? ¿cuántas filas quedan en public.hecho_ventas?"; wait_for_prediction
    sleep 3; docker compose exec -T airflow python /opt/airflow/tools/wait_and_show.py sales_star_etl "$run_id" load 2>/dev/null
    echo "public.hecho_ventas sigue con $($PSQL -tAc 'SELECT count(*) FROM public.hecho_ventas') filas: la gerencia no vio una cifra mala."
    echo "Para dejarlo como estaba: ./run.sh etl" ;;
  compare)    run_exercise compare ;;
  all)        # todo sin pausas, para comprobar la instalación
    ./create_source.sh >/dev/null && echo "Sistema de ventas creado."
    trigger_dag sales_star_etl '{"seconds_per_month":0}'; echo
    NO_PAUSE=1 predict_and_reveal grain; echo
    NO_PAUSE=1 predict_and_reveal scd; echo
    run_exercise business_questions; echo
    run_exercise compare ;;
  verify)     # comprueba el SQL que escribió el asistente: ./run.sh verify assistant/mi_consulta.sql
    [ -n "${2:-}" ] || { echo "Indique el archivo: ./run.sh verify assistant/mi_consulta.sql"; exit 1; }
    [ -f "$2" ] || { echo "No existe $2: guarde primero ahí el SQL que le dio el asistente (o pruebe con assistant/reference.sql)."; exit 1; }
    [ "$(cd "$(dirname "$2")" && pwd)" = "$(pwd)/assistant" ] \
      || { echo "El archivo debe estar dentro de la carpeta assistant/ (solo esa carpeta la ve el almacén). Muévalo allí y repita."; exit 1; }
    $PSQL -f /assistant/verify.sql -v file="/assistant/$(basename "$2")" ;;
  psql)       docker compose exec warehouse psql -U almacen -d almacen ;;
  psql-source) docker compose exec source_db psql -U ventas -d ventas ;;
  reset)      $PSQL -c "TRUNCATE exercises.results;" && echo "Tabla de resultados vacía." ;;
  *) cat <<'HELP'
Uso: ./run.sh <comando>        (en el orden de la guía)

  Preparar
    links            Enlaces de Airflow y de los dos pgweb, y el estado de los contenedores
    airflow-password Usuario y contraseña para entrar en Airflow
    dags             Lista los dos DAG de la práctica (si no salen, Airflow aún arranca)

  Mover los datos (antes: ./create_source.sh crea el sistema de ventas)
    etl [seg]        DAG sales_star_etl: extract (ingesta) → transform → load; el hecho se carga
                     mes a mes (pausa por mes, 2 s por defecto) para verlo crecer en pgweb

  Ejercicios de clase (necesitan la ingesta)
    grain            Ejercicio 1 · el grano (sumar una medida de otro grano)
    scd              Ejercicio 2 · SCD tipo 1 y tipo 2 sobre la región
    scd-airflow      El mismo cambio en Airflow (DAG branch_region_scd), con tipo 1 y con tipo 2
    questions        Ejercicio 3 · la estrella responde las preguntas del negocio
    red-demo         Un control de calidad en rojo: rompe el grano y repite solo la tarea load
    compare          Tabla final: qué cifra ve la gerencia con cada error

  Otros
    all              Todo sin pausas (para comprobar la instalación)
    verify <archivo> Comprueba el SQL que le dio el asistente (paso opcional)
    psql             Abre psql en el almacén · psql-source: en el sistema de ventas
    reset            Vacía la tabla de resultados
HELP
  ;;
esac
