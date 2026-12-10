# ============================================================
# loader/gold.py · capa GOLD (oro): la estrella de la sesión 7 y un agregado, desde silver
#   dim_fecha       un día por fila, de la primera a la última factura
#   dim_cliente     tipo 1, con la fila -1 «Desconocido» para ventas sin cliente
#   dim_producto    el catálogo de productos
#   dim_sucursal    SCD 2: la región cambia con FECHA EFECTIVA del negocio (stg_cambios_region):
#                   la versión 3 (Sierra) se cierra el 30 de junio y la 6 (Costa) rige desde el 1 de julio
#   fct_ventas      una fila por línea de factura, con la versión de sucursal vigente ese día
#   agg_ventas_region  un mart agregado: ventas por año, trimestre y región (lo que lee un tablero)
#   agg_ventas_producto  un mart agregado: unidades y ventas por año, trimestre y producto
# Contrato de gold: «respuestas del negocio, con grano declarado y totales que cuadran con silver».
# Si un control falla, el script termina con error (detiene el DAG).
# Uso (dentro del loader): python gold.py
# ============================================================
from common import duck_catalog, catalog, create_table, control, money, thousands

con, cat = duck_catalog(), catalog()

create_table(con, cat, 'gold.dim_fecha', """
    select cast(d as date) as fecha, year(d) as anio, quarter(d) as trimestre, month(d) as mes, isodow(d) as dia_semana
    from range((select min(fecha) from lh.silver.stg_facturas),
               (select max(fecha) from lh.silver.stg_facturas) + interval 1 day, interval 1 day) t(d)""")
create_table(con, cat, 'gold.dim_cliente', """
    select -1 as cliente_sk, null::int as cliente_id, 'Desconocido' as cliente, null::varchar as correo
    union all select cliente_id, cliente_id, cliente, correo from lh.silver.stg_clientes""")
create_table(con, cat, 'gold.dim_producto', 'select producto_id, producto, precio from lh.silver.stg_productos')
# SCD 2 desde el aviso del negocio (fecha efectiva), NO desde el time travel de stg_sucursales
create_table(con, cat, 'gold.dim_sucursal', """
    select s.sucursal_id as sucursal_sk, s.sucursal_id, s.sucursal, coalesce(c.region_anterior, s.region) as region,
           date '2020-01-01' as vigente_desde, coalesce(c.fecha_efectiva - 1, date '9999-12-31') as vigente_hasta,
           c.sucursal_id is null as es_vigente
    from lh.silver.stg_sucursales s left join lh.silver.stg_cambios_region c using (sucursal_id)
    union all
    select 5 + row_number() over (order by c.sucursal_id), c.sucursal_id, s.sucursal, c.region_nueva,
           c.fecha_efectiva, date '9999-12-31', true
    from lh.silver.stg_cambios_region c join lh.silver.stg_sucursales s using (sucursal_id)""")
create_table(con, cat, 'gold.fct_ventas', """
    select v.factura_id, v.linea, v.fecha, d.sucursal_sk, coalesce(v.cliente_id, -1) as cliente_sk,
           v.producto_id, v.cantidad, v.importe
    from lh.silver.int_ventas_por_linea v
    join lh.gold.dim_sucursal d on d.sucursal_id = v.sucursal_id and v.fecha between d.vigente_desde and d.vigente_hasta""")
create_table(con, cat, 'gold.agg_ventas_region', """
    select year(f.fecha) as anio, quarter(f.fecha) as trimestre, d.region,
           count(distinct f.factura_id) as facturas, sum(f.importe) as ventas
    from lh.gold.fct_ventas f join lh.gold.dim_sucursal d using (sucursal_sk)
    group by all order by all""")
create_table(con, cat, 'gold.agg_ventas_producto', """
    select year(f.fecha) as anio, quarter(f.fecha) as trimestre, p.producto,
           sum(f.cantidad) as unidades, sum(f.importe) as ventas
    from lh.gold.fct_ventas f join lh.gold.dim_producto p using (producto_id)
    group by all order by all""")

dup = con.execute('select count(*) from (select 1 from lh.gold.fct_ventas group by factura_id, linea having count(*) > 1)').fetchall()[0][0]
n_int, n_fct = [con.execute(f'select count(*) from lh.{t}').fetchall()[0][0] for t in ('silver.int_ventas_por_linea', 'gold.fct_ventas')]
t_fct, t_stg = [con.execute(q).fetchall()[0][0] for q in ('select sum(importe) from lh.gold.fct_ventas', 'select sum(total) from lh.silver.stg_facturas')]
current = con.execute('select max(c) from (select count(*) c from lh.gold.dim_sucursal where es_vigente group by sucursal_id)').fetchall()[0][0]
dup_prod = con.execute('select count(*) from (select 1 from lh.gold.agg_ventas_producto group by anio, trimestre, producto having count(*) > 1)').fetchall()[0][0]
t_prod = con.execute('select sum(ventas) from lh.gold.agg_ventas_producto').fetchall()[0][0]

# Los seis controles se imprimen todos y, si alguno falla, la carga se detiene con una excepción:
# el script termina con error y la tarea build_gold queda en rojo. Las tablas ya están escritas.
checks = [
    control('grano (factura_id, linea) único', dup == 0, f'{dup} claves repetidas'),
    control('ninguna línea perdida', n_int == n_fct, f'{thousands(n_int)} en silver = {thousands(n_fct)} en fct_ventas'),
    control('el total cuadra con silver', t_fct == t_stg, f'{money(t_fct)} = {money(t_stg)}'),
    control('una versión vigente por sucursal', current == 1, f'máximo {current}'),
    control('grano (anio, trimestre, producto) único', dup_prod == 0, f'{dup_prod} claves repetidas'),
    control('el mart por producto cuadra con fct_ventas', t_prod == t_fct, f'{money(t_prod)} = {money(t_fct)}'),
]
if not all(checks):
    raise SystemExit(f'S8 | ✗ {checks.count(False)} control(es) de gold en [FALLA]: se detiene la carga.')

inv, sales = con.execute('select count(distinct factura_id), sum(importe) from lh.gold.fct_ventas where year(fecha) = 2025').fetchall()[0]
print(f'S8 | Pregunta de control · ventas 2025: {money(sales)} en {thousands(inv)} facturas')
for label, where in (('2025', 'anio = 2025'), ('jul–sep 2026', 'anio = 2026 and trimestre = 3')):
    by = dict(con.execute(f'select region, sum(ventas) from lh.gold.agg_ventas_region where {where} group by 1').fetchall())
    print(f"S8 |   agg_ventas_region {label:<12} Sierra {money(by['Sierra'])} · Costa {money(by['Costa'])}")
