"""Deja el 23 nov como lo pide cada estación: vacío o cargado con sus 40 facturas."""
from airflow.sdk import dag, task, Param
from s6_comun import cursor_almacen, almacen, tienda, tablero, log, DIA

@dag(schedule=None, catchup=False, tags=["s6"],
     params={"dia_23": Param("cargado", enum=["cargado", "vacio"])})
def s6_preparar():
    @task
    def preparar(params=None):
        with tienda() as t, t.cursor() as ct:
            ct.execute("UPDATE api_estado SET fallas_pendientes = 1")
            ct.execute("SELECT id_factura, fecha, cliente, total FROM facturas WHERE fecha = %s", (DIA,))
            buenas = ct.fetchall()
        with cursor_almacen() as ca:
            ca.execute("DELETE FROM ventas WHERE fecha = %s", (DIA,))
            ca.execute("DROP TABLE IF EXISTS staging_ventas")
            ca.execute("DROP INDEX IF EXISTS ventas_id")
            if params["dia_23"] == "cargado":
                ca.executemany("INSERT INTO ventas VALUES (%s,%s,%s,%s)", buenas)
        log(f"Preparado: 23 nov {params['dia_23']}")
        tablero()
    preparar()

s6_preparar()
