"""Estaciones 5 y 6 · CDC por log: lee la bitácora de Postgres (WAL) a través del slot s5_slot.

Primero mira los cambios sin consumirlos (peek), los aplica por clave en el almacén y solo
después mueve el slot. Si algo falla en medio, la próxima ejecución vuelve a leer los mismos
cambios: llegan al menos una vez (at-least-once) y la carga por clave los absorbe.
"""
import re

import pendulum
from airflow.sdk import Param, dag, get_current_context, task

from s5_comun import almacen, registrar, tienda

SLOT = "s5_slot"
LINEA = re.compile(r"^table public\.facturas: (INSERT|UPDATE|DELETE): (.*)$")
COLUMNA = re.compile(r"(\w+)\[[^\]]+\]:('(?:[^']|'')*'|\S+)")


def columnas(texto):
    """id_factura[integer]:12 total[numeric]:11.88 ...  ->  {'id_factura': '12', 'total': '11.88', ...}"""
    salida = {}
    for nombre, valor in COLUMNA.findall(texto):
        if valor.startswith("'"):
            valor = valor[1:-1].replace("''", "'")
        elif valor == "null":
            valor = None
        salida[nombre] = valor
    return salida


@dag(
    dag_id="s5_cdc",
    schedule=None,              # en producción: "@hourly" (ADR-001: facturas por CDC cada hora)
    start_date=pendulum.datetime(2026, 11, 1, tz="America/Guayaquil"),
    catchup=False,
    tags=["sesion5"],
    params={"carga_inicial": Param(False, type="boolean", description="true solo la primera vez")},
    doc_md="CDC por log: foto inicial (una vez), leer cambios del slot, aplicarlos por clave, mover el slot.",
)
def s5_cdc():
    @task
    def foto_inicial():
        if not get_current_context()["params"]["carga_inicial"]:
            print("S5 | cdc.facturas: sin foto inicial (ya existe)")
            return
        filas = tienda().get_records("SELECT id_factura, id_cliente, fecha, total, fecha_modif FROM facturas")
        conn = almacen().get_conn()
        with conn, conn.cursor() as cur:
            cur.execute("TRUNCATE cdc.facturas")
            cur.executemany("INSERT INTO cdc.facturas VALUES (%s, %s, %s, %s, %s)", filas)
            registrar(cur, "cdc.foto", len(filas), "(foto inicial)")
        conn.close()

    @task
    def leer_cambios():
        filas = tienda().get_records(
            f"SELECT lsn::text, xid::text, data FROM pg_logical_slot_peek_changes('{SLOT}', NULL, NULL)"
        )
        cambios = []
        for lsn, _xid, data in filas:
            m = LINEA.match(data)
            if not m:
                continue                      # BEGIN, COMMIT y cambios de otras tablas
            op, resto = m.groups()
            if op == "UPDATE" and "new-tuple:" in resto:
                resto = resto.split("new-tuple:", 1)[1]
            cambios.append({"op": op[0], "lsn": lsn, **columnas(resto)})
        hasta = filas[-1][0] if filas else None
        print(f"S5 | bitácora: {len(filas)} líneas, {len(cambios)} cambios de facturas, hasta {hasta}")
        return {"cambios": cambios, "hasta": hasta}

    @task
    def aplicar_cambios(lote: dict):
        cambios = lote["cambios"]
        conn = almacen().get_conn()
        with conn, conn.cursor() as cur:            # todos los cambios del lote en una transacción
            for c in cambios:                       # en orden: si una factura cambió dos veces, gana la última
                if c["op"] == "D":
                    cur.execute("DELETE FROM cdc.facturas WHERE id_factura = %s", (c["id_factura"],))
                else:
                    cur.execute(
                        "INSERT INTO cdc.facturas VALUES (%s, %s, %s, %s, %s) "
                        "ON CONFLICT (id_factura) DO UPDATE SET id_cliente = EXCLUDED.id_cliente, "
                        "fecha = EXCLUDED.fecha, total = EXCLUDED.total, fecha_modif = EXCLUDED.fecha_modif",
                        (c["id_factura"], c["id_cliente"], c["fecha"], c["total"], c["fecha_modif"]),
                    )
            resumen = ", ".join(f'{c["op"]} {c["id_factura"]}' for c in cambios) or "ninguno"
            registrar(cur, "cdc.facturas", len(cambios), f"({resumen})", unidad="cambio")
        conn.close()

    @task
    def mover_slot(lote: dict):
        if lote["hasta"] is None:
            print("S5 | slot: nada que confirmar")
            return
        tienda().run(f"SELECT pg_replication_slot_advance('{SLOT}', %s::pg_lsn)", parameters=(lote["hasta"],))
        print(f"S5 | slot {SLOT}: confirmado hasta {lote['hasta']}")

    lote = leer_cambios()
    foto_inicial() >> lote
    aplicar_cambios(lote) >> mover_slot(lote)


s5_cdc()
