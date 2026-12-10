"""Piezas comunes de la práctica S6: conexiones, API simulada, controles y aviso.
No define ningún DAG; los DAG lo importan."""
import os, time, psycopg2
from contextlib import contextmanager

DIA = "2026-11-23"
POR_PAGINA = 10

def tienda():
    return psycopg2.connect(os.environ["TIENDA_URL"])

def almacen():
    return psycopg2.connect(os.environ["ALMACEN_URL"])

@contextmanager
def cursor_almacen():
    """Autocommit = cada INSERT o DELETE queda guardado y visible al instante, sin esperar al final.
    Así trabajan muchas cargas reales, y por eso un corte a mitad deja la tabla a medias.
    (Detalle técnico: en psycopg2 2.9, `with conexion:` abriría una transacción; aquí se evita a propósito.)"""
    c = almacen(); c.autocommit = True
    try:
        with c.cursor() as cur:
            yield cur
    finally:
        c.close()

def log(msg):
    print(f"S6 | {msg}", flush=True)

# ---- La API del proveedor (simulada sobre la base de la tienda) ----
def api_facturas(dia, pagina, modo="ok"):
    """Una página (10 facturas). modo: ok | caida | parcial | corte | intermitente"""
    if modo == "caida":
        return []                                   # mantenimiento: responde vacío y SIN error
    if modo == "parcial" and pagina > 3:
        return []
    if modo == "corte" and pagina == 3:
        raise ConnectionError("se cortó la conexión en la página 3")
    with tienda() as c, c.cursor() as cur:
        if modo == "intermitente" and pagina == 3:
            cur.execute("UPDATE api_estado SET fallas_pendientes = fallas_pendientes - 1 "
                        "WHERE fallas_pendientes > 0 RETURNING 1")
            if cur.fetchone():
                c.commit()
                raise ConnectionError("tiempo de espera agotado en la página 3")
        cur.execute("SELECT id_factura, fecha::text, cliente, total::float FROM facturas "
                    "WHERE fecha = %s ORDER BY id_factura LIMIT %s OFFSET %s",
                    (dia, POR_PAGINA, (pagina - 1) * POR_PAGINA))
        return cur.fetchall()

def extraer_todo(dia, modo):
    filas, pagina = [], 1
    while True:                      # pide la página 1, 2, 3… hasta que una llegue vacía
        pag = api_facturas(dia, pagina, modo)
        if not pag:                  # página vacía = «no hay más»… ¡también si la API está caída!
            break
        filas += pag; pagina += 1
    return filas

# ---- Observabilidad mínima ----
def esperado(dia):
    with cursor_almacen() as cur:
        cur.execute("""SELECT avg(n) FROM (SELECT fecha, count(*) n FROM ventas
                       WHERE fecha BETWEEN %s::date - 7 AND %s::date - 1 GROUP BY fecha) t""", (dia, dia))
        return float(cur.fetchone()[0])

def tablero(dia=DIA):
    with cursor_almacen() as cur:
        cur.execute("SELECT count(*), coalesce(sum(total),0) FROM ventas WHERE fecha = %s", (dia,))
        n, total = cur.fetchone()
    log(f"TABLERO 8:00 · ventas del {dia}: {n} facturas · ${total}")
    return n

def bitacora(dag, leidas, escritas, inicio, estado):
    with cursor_almacen() as cur:
        cur.execute("INSERT INTO bitacora(dag, dia, leidas, escritas, segundos, estado) VALUES (%s,%s,%s,%s,%s,%s)",
                    (dag, DIA, leidas, escritas, round(time.time() - inicio, 2), estado))
    log(f"Bitácora: {dag} · leídas {leidas} · escritas {escritas} · {estado}")

# ---- Los avisos: cada aviso queda en la tabla «avisos» del almacén y en el registro ----
def registrar_aviso(dag, tarea, msg):
    with cursor_almacen() as cur:
        cur.execute("INSERT INTO avisos(dag, tarea, mensaje) VALUES (%s,%s,%s)", (dag, tarea, msg))
    log(f">>> AVISO a #datos-tienda: {msg}")

def avisar(context):
    """Airflow llama sola a esta función (on_failure_callback) cuando una tarea falla
    y ya no le quedan reintentos."""
    ti = context["task_instance"]
    registrar_aviso(ti.dag_id, ti.task_id, f"{ti.dag_id} {DIA}: '{ti.task_id}' falló: {context.get('exception')}")
