"""Utilidades compartidas por los dos DAG.

Este archivo NO define ningún DAG: es un módulo normal de Python.
Airflow lo encuentra porque está en la carpeta dags/, que Airflow agrega al
"path" de Python; por eso los DAG pueden escribir `from warehouse import ...`.
"""
import io                     # un búfer en memoria para mover las filas de una base a otra
import os                     # para leer variables de entorno (las URL de las bases)
from pathlib import Path      # para armar rutas de archivos sin pelear con "/" y "\"

import psycopg2               # el conector de Python a Postgres (ya viene en la imagen de Airflow)

# Carpeta airflow/sql del proyecto. compose.yaml la monta dentro del contenedor en esta ruta.
SQL_DIR = Path("/opt/airflow/sql")

# Las líneas del log que empiezan así son las que ./run.sh muestra en la terminal.
LOG_PREFIX = "S7 |"


def connect():
    """Abre una conexión al ALMACÉN (contenedor warehouse).

    WAREHOUSE_URL la define compose.yaml en el servicio airflow: así la contraseña
    no queda escrita en el código. (En un proyecto real se usaría una Connection de
    Airflow; aquí basta una variable de entorno.)
    autocommit = True: cada sentencia se guarda apenas termina, por eso pgweb ve
    crecer hecho_ventas mes a mes mientras la tarea sigue corriendo.
    """
    connection = psycopg2.connect(os.environ["WAREHOUSE_URL"])
    connection.autocommit = True
    return connection


def connect_source():
    """Abre una conexión al SISTEMA DE VENTAS simulado (contenedor source_db).

    SOURCE_URL también la define compose.yaml. Solo la usa la tarea extract, y solo para leer.
    """
    return psycopg2.connect(os.environ["SOURCE_URL"])


def copy_table(table):
    """La ingesta de una tabla: del sistema de ventas a staging.<tabla> en el almacén.

    COPY … TO STDOUT saca todas las filas de la fuente como texto; COPY … FROM STDIN las
    escribe en el almacén. Es la forma más rápida de mover una tabla entera entre dos Postgres.
    El texto pasa por la memoria de Airflow (un búfer): sirve para tablas de miles de filas,
    no para millones (ahí se usaría un archivo o una herramienta de ingesta, como Airbyte en S4).
    Devuelve cuántas filas copió.
    """
    buffer = io.StringIO()
    with connect_source() as source, source.cursor() as cursor:
        cursor.copy_expert(f"COPY {table} TO STDOUT", buffer)
    buffer.seek(0)
    with connect() as warehouse, warehouse.cursor() as cursor:
        cursor.copy_expert(f"COPY staging.{table} FROM STDIN", buffer)
        cursor.execute(f"SELECT count(*) FROM staging.{table}")
        return cursor.fetchone()[0]


def log(message):
    """Escribe una línea en el log de la tarea.

    Todo lo que una tarea imprime con print() aparece en Airflow, en la pestaña
    Logs de esa tarea. flush=True la escribe en el momento, sin esperar.
    """
    print(f"{LOG_PREFIX} {message}", flush=True)


def run_sql_file(relative_path, params=None):
    """Lee un archivo de airflow/sql y lo ejecuta entero en el almacén.

    params rellena los marcadores %(nombre)s del archivo (lo usa 04_load_fact_month.sql).
    Si el SQL falla o levanta una excepción (RAISE EXCEPTION), el error sube hasta
    Airflow y la tarea termina en rojo: así funcionan los controles de calidad.
    Devuelve cuántas filas tocó la última sentencia.
    """
    sql = (SQL_DIR / relative_path).read_text(encoding="utf-8")
    with connect() as connection, connection.cursor() as cursor:
        cursor.execute(sql, params)
        return cursor.rowcount


def scalar(query, params=None):
    """Ejecuta una consulta que devuelve un solo valor (por ejemplo, un count(*))."""
    with connect() as connection, connection.cursor() as cursor:
        cursor.execute(query, params)
        return cursor.fetchone()[0]


def column(query, params=None):
    """Ejecuta una consulta y devuelve su primera columna como lista."""
    with connect() as connection, connection.cursor() as cursor:
        cursor.execute(query, params)
        return [row[0] for row in cursor.fetchall()]


def show_query(query, params=None):
    """Ejecuta una consulta y la escribe en el log como una tabla legible."""
    with connect() as connection, connection.cursor() as cursor:
        cursor.execute(query, params)
        columns = [d[0] for d in cursor.description]
        rows = cursor.fetchall()
    widths = [max(len(str(v)) for v in [c] + [r[i] for r in rows]) for i, c in enumerate(columns)]
    log("  " + " | ".join(str(c).ljust(widths[i]) for i, c in enumerate(columns)))
    for row in rows:
        log("  " + " | ".join(str(v).ljust(widths[i]) for i, v in enumerate(row)))


def show_sql_file(relative_path):
    """Igual que show_query, pero la consulta viene de un archivo de airflow/sql."""
    show_query((SQL_DIR / relative_path).read_text(encoding="utf-8"))


def row_counts(schema, tables):
    """Escribe en el log cuántas filas tiene cada tabla de un esquema, en una sola consulta."""
    union = " UNION ALL ".join(f"SELECT '{t}' AS tabla, count(*) AS filas FROM {schema}.{t}" for t in tables)
    show_query(union)
