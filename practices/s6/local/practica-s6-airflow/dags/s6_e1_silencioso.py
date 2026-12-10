"""Estación 1 · Fallo silencioso: extraer → cargar (borra el día y escribe lo recibido)."""
import time
from airflow.sdk import dag, task, Param
from s6_comun import cursor_almacen, extraer_todo, almacen, tablero, bitacora, log, DIA

# En producción la carga corre a las 2:00: schedule="0 2 * * *". En la práctica se dispara a mano.
@dag(schedule=None, catchup=False, tags=["s6"],
     params={"modo": Param("ok", enum=["ok", "caida"])})
def s6_e1_silencioso():
    @task
    def extraer(params=None):
        filas = extraer_todo(DIA, params["modo"])
        log(f"extraer: {len(filas)} filas leídas de la API")
        return {"filas": filas, "inicio": time.time()}

    @task
    def cargar(lote):
        with cursor_almacen() as cur:
            cur.execute("DELETE FROM ventas WHERE fecha = %s", (DIA,))
            cur.executemany("INSERT INTO ventas VALUES (%s,%s,%s,%s)", lote["filas"])
        bitacora("s6_e1_silencioso", len(lote["filas"]), len(lote["filas"]), lote["inicio"], "ÉXITO (verde)")
        tablero()

    cargar(extraer())

s6_e1_silencioso()
