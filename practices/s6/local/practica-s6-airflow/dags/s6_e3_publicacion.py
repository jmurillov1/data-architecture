"""Estación 3 · Publicación atómica. diseno=directo: borra y escribe página por página.
diseno=wap: escribir en staging → auditar → publicar en una transacción."""
import time
from airflow.sdk import dag, task, Param
from airflow.sdk.exceptions import AirflowSkipException
from s6_comun import cursor_almacen, api_facturas, almacen, tablero, bitacora, esperado, avisar, log, DIA

# En producción la carga corre a las 2:00: schedule="0 2 * * *". En la práctica se dispara a mano.
@dag(schedule=None, catchup=False, tags=["s6"],
     default_args={"on_failure_callback": avisar},
     params={"diseno": Param("directo", enum=["directo", "wap"]),
             "modo": Param("corte", enum=["ok", "corte"])})
def s6_e3_publicacion():
    @task
    def extraer_y_cargar(params=None):
        if params["diseno"] != "directo":
            raise AirflowSkipException("este diseño usa staging")
        inicio, escritas, pagina = time.time(), 0, 1
        with cursor_almacen() as cur:
            cur.execute("DELETE FROM ventas WHERE fecha = %s", (DIA,))
            try:
                while True:
                    pag = api_facturas(DIA, pagina, params["modo"])
                    if not pag:
                        break
                    cur.executemany("INSERT INTO ventas VALUES (%s,%s,%s,%s)", pag)
                    escritas += len(pag); pagina += 1
            except Exception:
                bitacora("s6_e3_publicacion", escritas, escritas, inicio, "FALLÓ (rojo)"); tablero()
                raise
        bitacora("s6_e3_publicacion", escritas, escritas, inicio, "ÉXITO (verde)"); tablero()

    @task
    def escribir_staging(params=None):
        if params["diseno"] != "wap":
            raise AirflowSkipException("este diseño escribe directo")
        inicio, leidas, pagina = time.time(), 0, 1
        with cursor_almacen() as cur:
            cur.execute("DROP TABLE IF EXISTS staging_ventas")
            cur.execute("CREATE TABLE staging_ventas (LIKE ventas)")
            try:
                while True:
                    pag = api_facturas(DIA, pagina, params["modo"])
                    if not pag:
                        break
                    cur.executemany("INSERT INTO staging_ventas VALUES (%s,%s,%s,%s)", pag)
                    leidas += len(pag); pagina += 1
            except Exception:
                bitacora("s6_e3_publicacion", leidas, 0, inicio, "FALLÓ (rojo)"); tablero()
                raise
        return {"leidas": leidas, "inicio": inicio}

    @task
    def auditar(info):
        with cursor_almacen() as cur:
            cur.execute("""SELECT count(*), count(*) - count(DISTINCT id_factura),
                           count(*) FILTER (WHERE total <= 0 OR fecha <> %s) FROM staging_ventas""", (DIA,))
            filas, dup, malos = cur.fetchone()
        log(f"auditoría: {filas} filas · {dup} duplicadas · {malos} inválidas")
        if filas < 0.5 * esperado(DIA) or dup or malos:
            raise ValueError("la auditoría no pasó: no se publica")
        return info

    @task
    def publicar(info):
        c = almacen(); c.autocommit = False          # todo o nada
        with c, c.cursor() as cur:
            cur.execute("DELETE FROM ventas WHERE fecha = %s", (DIA,))
            cur.execute("INSERT INTO ventas SELECT * FROM staging_ventas")
            escritas = cur.rowcount
        bitacora("s6_e3_publicacion", info["leidas"], escritas, info["inicio"], "ÉXITO (verde)")
        tablero()

    extraer_y_cargar()
    publicar(auditar(escribir_staging()))

s6_e3_publicacion()
