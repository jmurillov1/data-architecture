"""Estación 2 · Control de filas: extraer → controlar → cargar, con aviso si algo falla."""
import time
from airflow.sdk import dag, task, Param
from s6_comun import cursor_almacen, extraer_todo, almacen, tablero, bitacora, esperado, avisar, registrar_aviso, log, DIA

# En producción la carga corre a las 2:00: schedule="0 2 * * *". En la práctica se dispara a mano.
@dag(schedule=None, catchup=False, tags=["s6"],
     default_args={"on_failure_callback": avisar},
     params={"modo": Param("caida", enum=["ok", "caida", "parcial"])})
def s6_e2_control():
    @task
    def extraer(params=None):
        filas = extraer_todo(DIA, params["modo"])
        log(f"extraer: {len(filas)} filas leídas de la API")
        return {"filas": filas, "inicio": time.time()}

    @task
    def controlar(lote):
        leidas, exp = len(lote["filas"]), esperado(DIA)
        log(f"control: leídas {leidas} · esperadas ≈ {exp:.1f} · {leidas / exp:.0%}")
        if leidas < 0.5 * exp:
            bitacora("s6_e2_control", leidas, 0, lote["inicio"], "FALLÓ (rojo)")
            tablero()
            raise ValueError(f"solo {leidas} filas, menos del 50 % de lo esperado: se detiene la carga")
        if leidas < 0.8 * exp:
            registrar_aviso("s6_e2_control", "controlar",
                            f"s6_e2_control {DIA}: llegaron {leidas} filas ({leidas / exp:.0%} de lo esperado); se publica y se revisa")
        return lote

    @task
    def cargar(lote):
        with cursor_almacen() as cur:
            cur.execute("DELETE FROM ventas WHERE fecha = %s", (DIA,))
            cur.executemany("INSERT INTO ventas VALUES (%s,%s,%s,%s)", lote["filas"])
        bitacora("s6_e2_control", len(lote["filas"]), len(lote["filas"]), lote["inicio"], "ÉXITO (verde)")
        tablero()

    cargar(controlar(extraer()))

s6_e2_control()
