"""Estaciones 3 y 4 · Incremental por marca (watermark).

modo = "insert": agrega sin revisar (estación 3) en inc.facturas_sin_clave.
modo = "merge":  carga por clave con ON CONFLICT (estación 4) en inc.facturas.
"""
import pendulum
from airflow.sdk import Param, dag, get_current_context, task

from s5_comun import almacen, registrar, tienda

MARCA_INICIAL = "1900-01-01 00:00:00-05"


def copia_de(modo):
    return "inc.facturas_sin_clave" if modo == "insert" else "inc.facturas"


@dag(
    dag_id="s5_watermark",
    schedule=None,              # en producción: "@hourly" (matriz: frescura 1 hora)
    start_date=pendulum.datetime(2026, 11, 1, tz="America/Guayaquil"),
    catchup=False,
    tags=["sesion5"],
    params={"modo": Param("merge", enum=["insert", "merge"], description="insert: sin clave · merge: por clave")},
    doc_md="Trae solo las facturas con fecha_modif >= marca y mueve la marca al mayor fecha_modif leído.",
)
def s5_watermark():
    @task
    def leer_marca():
        copia = copia_de(get_current_context()["params"]["modo"])
        fila = almacen().get_first("SELECT valor FROM control.marcas WHERE copia = %s", parameters=(copia,))
        marca = fila[0] if fila else MARCA_INICIAL
        print(f"S5 | {copia}: marca actual {marca}")
        return marca

    @task
    def cargar_y_mover_marca(marca: str):
        modo = get_current_context()["params"]["modo"]
        copia = copia_de(modo)
        lote = tienda().get_records(
            "SELECT id_factura, id_cliente, fecha, total, fecha_modif FROM facturas "
            "WHERE fecha_modif >= %s::timestamptz ORDER BY fecha_modif, id_factura",
            parameters=(marca,),
        )
        if modo == "insert":
            sql = "INSERT INTO inc.facturas_sin_clave VALUES (%s, %s, %s, %s, %s)"   # agrega sin revisar
        else:
            sql = (
                "INSERT INTO inc.facturas VALUES (%s, %s, %s, %s, %s) "
                "ON CONFLICT (id_factura) DO UPDATE SET "                         # la clave: el número de factura
                "id_cliente = EXCLUDED.id_cliente, fecha = EXCLUDED.fecha, "
                "total = EXCLUDED.total, fecha_modif = EXCLUDED.fecha_modif"
            )
        conn = almacen().get_conn()
        with conn, conn.cursor() as cur:            # carga y marca nueva en la MISMA transacción
            if lote:
                cur.executemany(sql, lote)
                nueva = max(f[4] for f in lote).isoformat(sep=" ")
                cur.execute(
                    "INSERT INTO control.marcas VALUES (%s, %s) "
                    "ON CONFLICT (copia) DO UPDATE SET valor = EXCLUDED.valor",
                    (copia, nueva),
                )
            else:
                nueva = marca
            ids = ", ".join(str(f[0]) for f in lote[-3:])
            registrar(cur, copia, len(lote), f"(últimas: {ids}); nueva marca {nueva}")
        conn.close()

    cargar_y_mover_marca(leer_marca())


s5_watermark()
