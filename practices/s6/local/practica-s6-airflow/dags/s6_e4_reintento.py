"""Estación 4 · Reintento e idempotencia. La API falla una vez en la página 3; la tarea tiene retries=1.
carga=agregar: INSERT de lo que llega. carga=clave: upsert por id_factura (la carga por clave de S5)."""
import time
from datetime import timedelta
from airflow.sdk import dag, task, Param
from s6_comun import cursor_almacen, api_facturas, almacen, tablero, bitacora, avisar, log, DIA

SQL = {
    "agregar": "INSERT INTO ventas VALUES (%s,%s,%s,%s)",
    # upsert = INSERT … ON CONFLICT: si la factura ya existe, la actualiza en vez de duplicarla (lo mismo que MERGE)
    "clave": """INSERT INTO ventas AS v VALUES (%s,%s,%s,%s)
                ON CONFLICT (id_factura) DO UPDATE SET fecha = EXCLUDED.fecha,
                cliente = EXCLUDED.cliente, total = EXCLUDED.total""",
}

# En producción la carga corre a las 2:00: schedule="0 2 * * *". En la práctica se dispara a mano.
# El aviso (on_failure_callback) solo salta si fallan TODOS los intentos. Aquí el reintento funciona, así que no hay aviso:
# la ejecución termina en verde… y el dato puede quedar duplicado. Por eso el aviso no reemplaza a la carga por clave.
@dag(schedule=None, catchup=False, tags=["s6"],
     default_args={"on_failure_callback": avisar},
     params={"carga": Param("agregar", enum=["agregar", "clave"])})
def s6_e4_reintento():
    @task(retries=1, retry_delay=timedelta(seconds=5))
    def extraer_y_cargar(params=None, ti=None):
        log(f"intento {ti.try_number} · carga = {params['carga']}")
        inicio, escritas, pagina = time.time(), 0, 1
        with cursor_almacen() as cur:
            if params["carga"] == "clave":   # ON CONFLICT necesita una restricción única
                cur.execute("CREATE UNIQUE INDEX IF NOT EXISTS ventas_id ON ventas(id_factura)")
            while True:
                pag = api_facturas(DIA, pagina, "intermitente")   # en la página 3 falla una sola vez; Airflow reintenta en 5 s
                if not pag:
                    break
                cur.executemany(SQL[params["carga"]], pag)
                escritas += len(pag); pagina += 1
                log(f"página {pagina - 1} escrita ({escritas} filas en este intento)")
        bitacora("s6_e4_reintento", escritas, escritas, inicio, f"ÉXITO (verde) en el intento {ti.try_number}")
        tablero()

    extraer_y_cargar()

s6_e4_reintento()
