"""Estación 7 · Llegada tardía: recalcula ventas por día reabriendo los últimos N días."""
import datetime as dt

import pendulum
from airflow.sdk import Param, dag, get_current_context, task

from s5_comun import almacen, registrar, tienda


@dag(
    dag_id="s5_ventana",
    schedule=None,              # en producción: "@daily", con dia = el día que termina
    start_date=pendulum.datetime(2026, 11, 1, tz="America/Guayaquil"),
    catchup=False,
    tags=["sesion5"],
    params={
        "dia": Param("2026-11-23", type="string", description="día que se carga (AAAA-MM-DD)"),
        "ventana": Param(0, type="integer", minimum=0, description="días anteriores que se reabren"),
    },
    doc_md="Borra del tablero los días [dia - ventana, dia] y los vuelve a calcular desde la tienda.",
)
def s5_ventana():
    @task
    def recalcular_dias():
        p = get_current_context()["params"]
        dia = dt.date.fromisoformat(p["dia"])
        desde = dia - dt.timedelta(days=int(p["ventana"]))
        lote = tienda().get_records(
            "SELECT fecha, count(*), sum(total) FROM facturas "
            "WHERE fecha BETWEEN %s AND %s GROUP BY fecha ORDER BY fecha",
            parameters=(desde, dia),
        )
        conn = almacen().get_conn()
        with conn, conn.cursor() as cur:
            cur.execute("DELETE FROM tablero.ventas_dia WHERE fecha BETWEEN %s AND %s", (desde, dia))  # reabre
            cur.executemany("INSERT INTO tablero.ventas_dia VALUES (%s, %s, %s)", lote)                # recalcula
            registrar(cur, "tablero.ventas_dia", len(lote), f"(del {desde} al {dia}, ventana {p['ventana']})", unidad="día")
        conn.close()

    recalcular_dias()


s5_ventana()
