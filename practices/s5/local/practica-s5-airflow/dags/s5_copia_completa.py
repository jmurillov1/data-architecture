"""Estación 2 · Copia completa: traer todo y reemplazar."""
import pendulum
from airflow.sdk import dag, task

from s5_comun import almacen, enmascarar_email, enmascarar_tel, registrar, tienda


@dag(
    dag_id="s5_copia_completa",
    schedule=None,              # en producción: "@daily" para clientes (matriz: frescura 1 día)
    start_date=pendulum.datetime(2026, 11, 1, tz="America/Guayaquil"),
    catchup=False,
    tags=["sesion5"],
    doc_md="Copia completa de clientes y facturas: lee todo y reemplaza la copia del almacén.",
)
def s5_copia_completa():
    @task
    def copiar_clientes():
        filas = tienda().get_records(
            "SELECT id_cliente, nombre, apellido, email, telefono, ciudad, pais, fecha_modif "
            "FROM clientes ORDER BY id_cliente"
        )
        # Datos personales: se enmascaran ANTES de guardar en el almacén
        filas = [(i, n, a, enmascarar_email(e), enmascarar_tel(t), c, p, f) for (i, n, a, e, t, c, p, f) in filas]
        conn = almacen().get_conn()
        with conn, conn.cursor() as cur:            # una sola transacción: se reemplaza todo o nada
            cur.execute("TRUNCATE cc.clientes")
            cur.executemany("INSERT INTO cc.clientes VALUES (%s, %s, %s, %s, %s, %s, %s, %s)", filas)
            registrar(cur, "cc.clientes", len(filas))
        conn.close()

    @task
    def copiar_facturas():
        filas = tienda().get_records(
            "SELECT id_factura, id_cliente, fecha, total, fecha_modif FROM facturas ORDER BY id_factura"
        )
        conn = almacen().get_conn()
        with conn, conn.cursor() as cur:
            cur.execute("TRUNCATE cc.facturas")
            cur.executemany("INSERT INTO cc.facturas VALUES (%s, %s, %s, %s, %s)", filas)
            registrar(cur, "cc.facturas", len(filas))
        conn.close()

    copiar_clientes()
    copiar_facturas()


s5_copia_completa()
