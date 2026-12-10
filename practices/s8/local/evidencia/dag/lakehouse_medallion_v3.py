"""Lakehouse medallion · VERSIÓN 3 de 3 (final): de la fuente a gold, en tres tareas.

    ingest_and_bronze  →  build_silver  →  build_gold

    ingest_and_bronze  la ingesta (ingest.py) y la capa bronze (bronze.py)
    build_silver       stg_ e int_: tipos, sin duplicados, uniones (silver.py)
    build_gold         la estrella, el agregado y sus controles (gold.py)       ← NUEVO en esta versión (y los params)

Un DAG (Directed Acyclic Graph, grafo dirigido sin ciclos) es el flujo de trabajo que Airflow ejecuta:
un conjunto de tareas y el orden en que deben correr. Este archivo solo DECLARA el flujo; Airflow lo lee
cada pocos segundos, dibuja el grafo y ejecuta las tareas cuando alguien dispara el DAG.

La lógica de datos NO está aquí: está en los scripts de loader/, los mismos que usó en los pasos 9 a 15.
El DAG solo los ordena. La carpeta loader/ está montada en el contenedor de Airflow (compose.yaml).
"""
import subprocess                             # para ejecutar cada script como un programa aparte
import sys
import time                                   # para la pausa entre capas (params)

from airflow.sdk import Param, dag, task      # la API de Airflow 3 para escribir DAG con decoradores

LOADER = "/opt/airflow/loader"                # la carpeta loader/ del proyecto, montada en el contenedor


def run(script):
    """Ejecuta un script de loader/ y copia su salida al log de la tarea.
    Si el script falla, la excepción hace que la tarea termine en rojo (failed)."""
    result = subprocess.run([sys.executable, script], cwd=LOADER, capture_output=True, text=True)
    for line in result.stdout.splitlines():
        print(line)                           # cada print queda en la pestaña Logs de la tarea
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip().splitlines()[-1])


# @dag convierte la función de abajo en un DAG. Sus argumentos son la configuración del flujo.
@dag(
    # schedule=None: no corre solo con un horario; corre cuando alguien lo dispara
    # (botón Trigger, o ./run.sh dag). En producción sería, por ejemplo, "@daily".
    schedule=None,
    # catchup=False: si tuviera horario, no ejecutaría las fechas pasadas que «se perdió».
    catchup=False,
    # tags: etiquetas para filtrar en la lista de Dags de la interfaz.
    tags=["sesion8"],
    # params: valores que quien dispara puede cambiar (aparecen como formulario en Trigger).   ← NUEVO
    # Param valida el tipo y el rango antes de correr: un 90 se rechaza.
    params={"pause_seconds": Param(0, type="integer", minimum=0, maximum=30,
                                   description="Pausa antes de cada capa, para mirar el bucket en la consola")},
)
def lakehouse_medallion():   # el nombre de la función es el dag_id que se ve en Airflow

    # @task convierte una función de Python en una TAREA (un cuadro del grafo): termina en verde
    # (success) o en rojo (failed) y se puede reintentar sola, sin repetir las demás.
    @task
    def ingest_and_bronze():
        """La INGESTA (fuente → landing, ingest.py) y la capa BRONZE (landing → tablas Iceberg, bronze.py),
        en una sola tarea: las dos dejan los datos tal como llegaron. Devuelve las filas de bronze.facturas."""
        run("ingest.py")
        run("bronze.py")
        sys.path.insert(0, LOADER)
        from common import duck_catalog
        rows = duck_catalog().execute("select count(*) from lh.bronze.facturas").fetchall()[0][0]
        # return: Airflow guarda este valor PEQUEÑO como XCom («cross-communication»)
        # y se lo entrega a la tarea que lo reciba como argumento.
        return rows

    @task
    def build_silver(bronze_rows, params=None):
        """SILVER: recibe por XCom las filas de bronze y construye stg_ e int_."""
        # params=None: Airflow entrega el contexto de la ejecución y rellena los argumentos por su nombre
        time.sleep(params["pause_seconds"])
        print(f"S8 | build_silver recibió por XCom: bronze.facturas tenía {bronze_rows} filas")
        run("silver.py")

    @task
    def build_gold(params=None):
        """GOLD: la estrella, el agregado y los controles."""
        time.sleep(params["pause_seconds"])
        run("gold.py")

    # >> es una dependencia de ORDEN sin datos: build_gold empieza cuando build_silver terminó en verde.   ← NUEVO
    build_silver(ingest_and_bronze()) >> build_gold()


lakehouse_medallion()   # registra el DAG: sin esta línea, Airflow no lo ve
