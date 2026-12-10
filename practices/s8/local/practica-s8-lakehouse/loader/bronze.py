# ============================================================
# loader/bronze.py · capa BRONZE (bronce): lo que llegó, completo, como tablas Iceberg
# Qué hace: lee los archivos de ventas de la landing y crea, en el catálogo de tablas, el namespace
# bronze con 6 tablas: facturas, factura_lineas, sucursales, clientes, productos y cambio_region.
#   - mismos datos y mismos tipos que llegaron (fecha y total siguen como texto);
#   - las dos entregas juntas (append): las facturas reenviadas el 1 de octubre quedan repetidas;
#   - dos columnas de carga: _source_file (de qué archivo vino la fila) y _loaded_at (cuándo se cargó).
# Contrato de bronze: «todo lo que llegó, sin tocar ni borrar: se puede re-procesar».
# Controles: filas en bronze = filas en la landing (pasa); factura_id único (falla, y está bien).
# Uso (dentro del loader): python bronze.py
# ============================================================
from common import duck_catalog, catalog, create_table, control, money, thousands, LANDING

con, cat = duck_catalog(), catalog()
V = f'{LANDING}/ventas'


def landed(pattern):
    """Todo lo que aterrizó con ese nombre, de todas las entregas, más las dos columnas de carga."""
    return f"""select * exclude (filename), filename as _source_file, current_timestamp as _loaded_at
               from read_parquet('{V}/*/{pattern}.parquet', filename = true)"""


create_table(con, cat, 'bronze.facturas', landed('facturas_lote_*'))
for name in ('factura_lineas', 'sucursales', 'clientes', 'productos', 'cambio_region'):
    create_table(con, cat, f'bronze.{name}', landed(name))

sent = con.execute(f"select count(*) from read_parquet('{V}/*/facturas_lote_*.parquet')").fetchall()[0][0]
rows, ids, total = con.execute("""select count(*), count(distinct factura_id), sum(cast(total as decimal(12,2)))
                                  from lh.bronze.facturas""").fetchall()[0]
control('filas en bronze = filas en la landing', rows == sent, f'{thousands(rows)} = {thousands(sent)}')
control('factura_id único en bronze', rows == ids,
        f'{thousands(rows)} filas, {thousands(ids)} factura_id distintos, {rows - ids} duplicadas · total {money(total)}')
print('S8 | (Que «factura_id único» falle aquí es correcto: bronce guarda lo que llegó; plata lo corrige.)')
