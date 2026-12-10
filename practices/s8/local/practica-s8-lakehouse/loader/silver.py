# ============================================================
# loader/silver.py · capa SILVER (plata): modelos stg_ e int_
# stg_ (staging): UNA fuente → un modelo. Renombra, tipa y deduplica. Sin uniones ni reglas del negocio.
#   stg_facturas         fecha → DATE, total → DECIMAL(12,2), una fila por factura (quita el reenvío)
#   stg_factura_lineas   las líneas, tipadas
#   stg_clientes         nombre → cliente
#   stg_productos        nombre → producto
#   stg_cambios_region   el aviso del negocio: qué sucursal cambia de región y desde cuándo
#   stg_sucursales       nombre → sucursal; se carga en DOS commits, uno por extracción:
#                        «carga 30 jun» (Santo Domingo en Sierra) y «carga 3 jul» (Costa) → 2 snapshots
# int_ (intermediate): COMBINA varios stg_ en un bloque reutilizable, todavía no para el consumidor.
#   int_ventas_por_linea = stg_factura_lineas ⋈ stg_facturas ⋈ stg_productos
# Contrato de silver: «tipos correctos, sin duplicados». Controles: factura_id único; las líneas suman
# lo mismo que las facturas.
# Uso (dentro del loader): python silver.py
# ============================================================
from common import duck_catalog, catalog, create_table, control, money, thousands

con, cat = duck_catalog(), catalog()

create_table(con, cat, 'silver.stg_facturas', """
    select distinct factura_id, cast(fecha as date) as fecha, sucursal_id, cliente_id,
           cast(total as decimal(12,2)) as total
    from lh.bronze.facturas""")
create_table(con, cat, 'silver.stg_factura_lineas', """
    select distinct factura_id, linea, producto_id, cantidad, cast(importe as decimal(12,2)) as importe
    from lh.bronze.factura_lineas""")
create_table(con, cat, 'silver.stg_clientes', "select distinct cliente_id, nombre as cliente, correo from lh.bronze.clientes")
create_table(con, cat, 'silver.stg_productos', "select distinct producto_id, nombre as producto, precio from lh.bronze.productos")
create_table(con, cat, 'silver.stg_cambios_region', """
    select distinct sucursal_id, region_anterior, region_nueva, fecha_efectiva from lh.bronze.cambio_region""")

# stg_sucursales en dos commits: primero la extracción del 30 de junio...
create_table(con, cat, 'silver.stg_sucursales', """
    select sucursal_id, nombre as sucursal, region from lh.bronze.sucursales
    where _source_file like '%/2026-06-30/%'""")
# ...y después la del 3 de julio: un UPDATE solo de lo que cambió → un snapshot nuevo
con.execute("""update lh.silver.stg_sucursales t set region = n.region, sucursal = n.nombre
               from (select * from lh.bronze.sucursales where _source_file like '%/2026-07-03/%') n
               where t.sucursal_id = n.sucursal_id and (t.region <> n.region or t.sucursal <> n.nombre)""").fetchall()
print('S8 |   silver.stg_sucursales: segunda carga («3 jul») → la sucursal 3 pasa a Costa: 2 snapshots')

create_table(con, cat, 'silver.int_ventas_por_linea', """
    select l.factura_id, l.linea, f.fecha, f.sucursal_id, f.cliente_id, l.producto_id, p.producto,
           l.cantidad, l.importe
    from lh.silver.stg_factura_lineas l
    join lh.silver.stg_facturas f using (factura_id)
    join lh.silver.stg_productos p using (producto_id)""")

rows, ids, total = con.execute('select count(*), count(distinct factura_id), sum(total) from lh.silver.stg_facturas').fetchall()[0]
lines = con.execute('select sum(importe) from lh.silver.int_ventas_por_linea').fetchall()[0][0]
control('factura_id único en silver', rows == ids, f'{thousands(rows)} filas = {thousands(ids)} factura_id · total {money(total)}')
control('las líneas suman lo mismo que las facturas', lines == total, f'{money(lines)} = {money(total)}')
