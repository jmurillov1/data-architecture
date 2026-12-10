"""ETL de ventas · VERSIÓN 3 de 3 (final): de la fuente a la estrella en tres tareas.

    extract  →  transform  →  load

    extract   la INGESTA: lee el sistema de ventas (contenedor source_db) y escribe staging (contenedor warehouse)
    transform construye dimensiones y hecho dentro de staging
    load      controla la calidad y publica la estrella en public   ← NUEVO en esta versión

Un DAG (Directed Acyclic Graph, grafo dirigido sin ciclos) es el flujo de trabajo
que Airflow ejecuta: un conjunto de tareas y el orden en que deben correr.
Este archivo solo DECLARA el flujo; Airflow lo lee cada pocos segundos, dibuja
el grafo en la interfaz y ejecuta las tareas cuando alguien dispara el DAG.

La lógica de datos NO está aquí: está en los scripts de airflow/sql/etl,
numerados en el orden en que se ejecutan y comentados paso a paso.

¿Se usa XCom? No. XCom ("cross-communication") es el mecanismo de Airflow para
pasar un valor PEQUEÑO de una tarea a otra (un número, una fecha, una ruta).
Aquí las tareas no se pasan nada: cada una deja su resultado en el almacén
(staging, luego public) y la siguiente lo lee de ahí. Los datos viajan por la
base de datos, no por Airflow. Ver el recuadro al final de este archivo.
"""
import time                                   # para la pausa entre meses

from airflow.sdk import Param, dag, task      # la API de Airflow 3 para escribir DAG con decoradores

from warehouse import column, copy_table, log, row_counts, run_sql_file, scalar   # nuestras utilidades

SOURCE_TABLES = ["factura", "factura_linea", "sucursal_fuente", "cliente_fuente", "producto", "cambio_region"]
STAR_TABLES = ["dim_fecha", "dim_cliente", "dim_producto", "dim_sucursal", "hecho_ventas"]


# @dag convierte la función de abajo en un DAG. Sus argumentos son la configuración del flujo.
@dag(
    # schedule=None: no corre solo con un horario; corre cuando alguien lo dispara
    # (botón Trigger, o ./run.sh etl). En producción sería, por ejemplo, "@daily".
    schedule=None,
    # catchup=False: si el DAG tuviera horario, no intentaría "ponerse al día"
    # ejecutando todas las fechas pasadas que no corrió.
    catchup=False,
    # tags: etiquetas para filtrar en la lista de DAG de la interfaz.
    tags=["sesion7"],
    # params: parámetros que quien dispara el DAG puede cambiar (aparecen como formulario en Trigger).
    # Param valida el tipo y el rango: si alguien escribe 50, Airflow lo rechaza antes de correr.
    params={"seconds_per_month": Param(2, type="integer", minimum=0, maximum=10,
                                       description="Pausa entre un mes y el siguiente al cargar el hecho (para verlo en pgweb)")},
)
def sales_star_etl():   # el nombre de la función es el dag_id que se ve en Airflow

    # @task convierte una función de Python en una TAREA del DAG (un cuadro del grafo).
    # Cada tarea corre por separado, puede terminar en verde (success) o en rojo (failed),
    # y se puede reintentar sola sin repetir las demás.
    @task
    def extract():
        """LA INGESTA: copia las tablas del sistema de ventas (source_db) a staging en el almacén."""
        run_sql_file("etl/01_extract.sql")                  # 1. staging con las tablas vacías
        log("Ingesta: del sistema de ventas (source_db) al almacén (warehouse, esquema staging)")
        for table in SOURCE_TABLES:                         # 2. tabla por tabla, de una base a la otra
            rows = copy_table(table)
            log(f"  {table:<16} {rows:>5} filas")
        # No hay return: la tarea no le pasa nada a la siguiente (no hay XCom).

    @task
    def transform():
        """Construye las dimensiones y el hecho en staging, según la ficha de modelado."""
        run_sql_file("etl/02_transform.sql")
        log("Transformado en staging: primero las dimensiones, al final el hecho")
        row_counts("staging", STAR_TABLES)

    # params=None: al ejecutar la tarea, Airflow le entrega el "contexto" de la ejecución
    # (fecha lógica, run_id, params…) y rellena los argumentos cuyo nombre coincide.
    # Por eso basta con declarar `params` para recibir los parámetros del Trigger.
    @task
    def load(params=None):                                  # NUEVO
        """Controla la calidad, publica las dimensiones y carga el hecho mes a mes en public."""
        # Si un control de 03 falla, el SQL levanta una excepción: la tarea queda en rojo
        # y nada de lo que sigue se ejecuta. La estrella anterior en public no se toca.
        run_sql_file("etl/03_load_dimensions.sql")
        log("Controles superados (grano, líneas, total, una versión vigente): dimensiones publicadas")

        months = column("SELECT DISTINCT date_trunc('month', fecha)::date FROM staging.hecho_ventas ORDER BY 1")
        log(f"Cargando hecho_ventas: {len(months)} meses, {params['seconds_per_month']} s entre uno y otro")
        for month in months:
            inserted = run_sql_file("etl/04_load_fact_month.sql", {"month": month})
            total = scalar("SELECT count(*) FROM public.hecho_ventas")
            log(f"  {month:%Y-%m}: +{inserted} líneas · total {total}")
            time.sleep(params["seconds_per_month"])
        row_counts("public", STAR_TABLES)

    # Llamar a una función @task dentro del DAG no la ejecuta: crea la tarea en el grafo.
    # >> declara la dependencia: "transform empieza solo cuando extract terminó en verde".
    # Es una flecha de ORDEN, no de datos.
    extract() >> transform() >> load()


# Llamar a la función decorada registra el DAG. Sin esta línea, Airflow no lo vería.
sales_star_etl()


# ─────────────────────────────────────────────────────────────────────────────
# Recuadro · ¿cómo se vería CON XCom? (solo para leer; no forma parte del DAG)
#
#     @task
#     def extract():
#         run_sql_file("etl/01_extract.sql")
#         return scalar("SELECT count(*) FROM staging.factura_linea")   # Airflow guarda 4708 como XCom
#
#     @task
#     def load(source_lines):                                            # y se lo entrega aquí
#         ...
#
#     lines = extract()          # `lines` no es 4708 todavía: es una referencia al XCom futuro
#     load(lines)                # pasar la referencia crea la dependencia extract → load
#
# Regla práctica: XCom para valores pequeños (conteos, fechas, nombres de archivo);
# nunca para tablas o archivos grandes: esos van en la base de datos o en un almacenamiento.
# ─────────────────────────────────────────────────────────────────────────────
