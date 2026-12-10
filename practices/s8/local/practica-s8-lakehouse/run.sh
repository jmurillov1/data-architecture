#!/usr/bin/env bash
# ============================================================
# run.sh · los comandos de la práctica S8, para no escribir comandos largos de Docker en clase.
#
# Cada comando es un atajo de algo que también se puede hacer a mano:
#   - up/down levantan y apagan los contenedores de un perfil de compose.yaml;
#   - source, ingest, partition, catalog, bronze, silver, gold y warehouse ejecutan un script de
#     loader/ dentro del contenedor loader (docker compose exec loader python …);
#   - show-*, time-travel, forget, register, sql y final ejecutan loader/show.py (para mirar);
#   - dag dispara el DAG de Airflow después de esperar a que Airflow lea la versión nueva;
#   - links y credentials imprimen las direcciones y contraseñas de las interfaces web.
# Uso: ./run.sh <comando>      La lista completa: ./run.sh help
# ============================================================
# Si el archivo quedó con finales de línea de Windows (CRLF), se corrige a sí mismo y vuelve a empezar.
# (El # final de la línea siguiente hace que un \r sobrante quede dentro de un comentario.)
if grep -q $'\r' "$0" 2>/dev/null; then sed -i.bak $'s/\r$//' "$0" && rm -f "$0.bak"; exec bash "$0" "$@"; fi #
set -uo pipefail
cd "$(dirname "$0")"

LOADER="docker compose exec -T loader python"     # ejecutar un script dentro del contenedor loader
AIRFLOW="docker compose exec -T airflow airflow"  # la línea de comandos de Airflow, dentro de su contenedor

is_up() { docker compose ps --status running --services 2>/dev/null | grep -qx "$1"; }

# ¿Está encendido el loader? Si no, explica qué hacer.
require_up() { is_up loader && return 0; echo "El loader no está encendido. Primero: ./run.sh up demo"; exit 1; }

# ¿Existe el script que pide el paso? Si no, dice en qué paso se crea.
require_file() { [ -f "loader/$1" ] && return 0; echo "Falta loader/$1: créelo con la guía (paso $2)."; exit 1; }

run_script() { require_up; require_file "$1" "$2"; $LOADER "$1"; }

case "${1:-help}" in
  up)
    profile="${2:-demo}"
    case "$profile" in demo|airflow) ;; *) echo "Perfil desconocido: $profile (use demo o airflow)"; exit 1;; esac
    docker compose --profile "$profile" up -d || exit 1          # la primera vez descarga las imágenes y construye el loader
    if [ "$profile" = "airflow" ]; then
      # la primera vez se construye la imagen de Airflow (airflow/Dockerfile); su interfaz responde 1 a 2 minutos después
      echo "S8 | esperando a que Airflow responda en http://localhost:19080 (1 a 2 minutos)…"
      for _ in $(seq 1 90); do
        curl -s -o /dev/null http://localhost:19080/api/v2/version && break
        sleep 4
      done
      curl -s -o /dev/null http://localhost:19080/api/v2/version \
        || { echo "S8 | ✗ Airflow no respondió. Mire: docker compose logs airflow --tail 30"; exit 1; }
    fi
    echo "S8 | perfil «$profile» encendido. Direcciones: ./run.sh links · contraseñas: ./run.sh credentials"
    ;;
  links)
    echo "Almacenamiento S3 (RustFS)       http://localhost:19001/rustfs/console/   admin_s8 / secreto_s8"
    echo "Catálogo de tablas (Lakekeeper)  http://localhost:19181/ui                sin usuario (modo práctica)"
    echo "Almacén de datos (pgweb)         http://localhost:19081                   ya conectado a Postgres"
    if is_up airflow; then
      echo "Airflow                          http://localhost:19080                   admin / ./run.sh credentials"
    fi
    ;;
  credentials)
    echo "RustFS (consola y API S3)  usuario admin_s8   contraseña secreto_s8"
    echo "Postgres del almacén        usuario almacen    contraseña almacen     base almacen   puerto 19432"
    echo "Lakekeeper                  sin usuario: modo práctica, sin autenticación"
    if is_up airflow; then
      echo "Airflow                     usuario admin      contraseña $(docker compose exec -T airflow cat /opt/airflow/simple_auth_manager_passwords.json.generated 2>/dev/null | sed -E 's/.*"admin": *"([^"]+)".*/\1/')"
    fi
    ;;
  source)      run_script source/make_source.py 8 ;;    # la fuente simulada
  show-source) require_up; $LOADER show.py source ;;
  ingest)      run_script ingest.py 9 ;;                # fuente → landing
  show-lake)   require_up; $LOADER show.py lake ;;
  partition)   run_script partition.py 10 ;;            # landing → curated, una carpeta por día
  catalog)     run_script bootstrap_catalog.py 11 ;;    # el catálogo de tablas
  bronze)      run_script bronze.py 12 ;;
  silver)      run_script silver.py 14 ;;
  gold)        run_script gold.py 15 ;;
  warehouse)   run_script load_warehouse.py 18 ;;       # el almacén clásico, para comparar
  show-warehouse)
    # El almacén por dentro: esquemas → tablas, con sus filas (psql dentro del contenedor warehouse)
    docker compose exec -T warehouse psql -U almacen -d almacen -P pager=off -c "
      SELECT table_schema AS esquema, table_name AS tabla,
             (xpath('/row/n/text()', query_to_xml(format('SELECT count(*) AS n FROM %I.%I', table_schema, table_name), false, true, '')))[1]::text::int AS filas
      FROM information_schema.tables WHERE table_schema IN ('staging', 'marts') ORDER BY 1, 2" ;;
  show-table)  require_up; $LOADER show.py table "${2:-bronze.facturas}" ;;
  time-travel) require_up; $LOADER show.py time-travel ;;
  forget)      require_up; $LOADER show.py forget "${2:-bronze.facturas}" ;;
  register)    require_up; $LOADER show.py register "${2:-bronze.facturas}" ;;
  sql)         require_up; $LOADER show.py sql "${2:-select 1}" ;;
  final)       require_up; $LOADER show.py final ;;
  seed)
    # Todo de una vez (para el docente antes de la clase): los pasos de construcción 8 a 18 seguidos
    require_up
    for s in source/make_source.py ingest.py partition.py bootstrap_catalog.py bronze.py silver.py gold.py load_warehouse.py; do
      $LOADER "$s" || exit 1
    done
    echo; echo "S8 | listo. Abra las interfaces: ./run.sh links"
    ;;
  dag)
    # Dispara el DAG lakehouse_medallion (como el botón Trigger), después de que Airflow lea la versión actual
    for f in airflow/dags/lakehouse_medallion.py airflow/tools/wait_for_dag.py airflow/tools/wait_and_show.py; do
      [ -f "$f" ] || { echo "Falta $f: el DAG se crea en el paso 20; las dos ayudas de airflow/tools/ están en el paso 19 (y en el paquete de inicio)."; exit 1; }
    done
    is_up airflow || { echo "Airflow no está encendido. Primero: ./run.sh up airflow"; exit 1; }
    # 1. esperar a que Airflow haya leído la versión actual del archivo (si no, podría correr la anterior)
    waited=$(docker compose exec -T airflow python /opt/airflow/tools/wait_for_dag.py lakehouse_medallion 2>&1); ok=$?
    echo "$waited" | grep "^S8 |"
    if [ $ok -ne 0 ]; then echo "$waited" | grep -v "^S8 |" | grep -v "^\s*$" | tail -5; exit 1; fi
    # 2. disparar: airflow dags trigger <dag_id> crea una ejecución (DagRun); -c pasa los params; -r le pone nombre
    run_id="manual__$(date +%Y%m%d%H%M%S)"
    conf="${2:-}"; [ -n "$conf" ] || conf='{}'     # los params de esta ejecución, en JSON
    trig=$($AIRFLOW dags trigger lakehouse_medallion -r "$run_id" -c "$conf" 2>&1); ok=$?
    if [ $ok -ne 0 ]; then
      if echo "$trig" | grep -qi "param"; then
        echo "S8 | ✗ Airflow rechazó los params $conf: $(echo "$trig" | grep -i "invalid input for param" | tail -1 | sed 's/.*Error: //')"
      else
        echo "S8 | ✗ No se pudo disparar el DAG:"; echo "$trig" | tail -3
      fi
      exit 1
    fi
    # 3. seguir la ejecución y mostrar sus líneas «S8 |»
    echo "   Véalo en Airflow: http://localhost:19080/dags/lakehouse_medallion/runs/$run_id"
    docker compose exec -T airflow python /opt/airflow/tools/wait_and_show.py lakehouse_medallion "$run_id"
    ;;
  down)
    if [ "${2:-}" = "-v" ]; then
      docker compose --profile demo --profile airflow down -v
      echo "S8 | apagado y BORRADO: fuente, lago, catálogo y almacén vuelven a nacer vacíos."
    else
      docker compose --profile demo --profile airflow down
      echo "S8 | apagado. Los datos quedan en los volúmenes: ./run.sh up demo los recupera."
    fi
    ;;
  *)
    cat <<'EOF'
Uso: ./run.sh <comando>
  up [demo|airflow]        levantar el perfil (airflow = demo + Airflow) y esperar a que responda
  links · credentials      las direcciones de las interfaces · usuarios y contraseñas
  source · show-source     crear la fuente simulada (paso 8) · mirarla
  ingest · show-lake       copiar la fuente a la landing del lago (paso 9) · mirar el lago
  partition                eventos de delivery en una carpeta por día, y medir (paso 10)
  catalog                  preparar el catálogo de tablas (paso 11)
  bronze · silver · gold   construir cada capa como tablas Iceberg (pasos 12, 14 y 15)
  warehouse                cargar el almacén Postgres para comparar (paso 18)
  show-warehouse           esquemas y tablas del almacén, con sus filas
  show-table <capa.tabla>  data/ y metadata/ de una tabla Iceberg (por omisión bronze.facturas)
  time-travel              stg_sucursales en cada snapshot y la SCD 2 de gold (paso 16)
  forget · register        quitar y devolver la entrada del catálogo de tablas (paso 17)
  sql "<consulta>"         una consulta DuckDB con el catálogo conectado como lh
  final                    la tabla final (paso 23)
  seed                     los pasos 8 a 18 de una vez (para preparar la demo)
  dag ['{"param": valor}'] disparar el DAG lakehouse_medallion (pasos 20 a 22)
  down · down -v           apagar y conservar los datos · apagar y borrarlos
EOF
    ;;
esac
