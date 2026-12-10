# ============================================================
# loader/load_warehouse.py · el DATA WAREHOUSE (almacén) clásico, para comparar: esquemas → tablas
# Qué hace: lee las mismas entregas de ventas de la landing y las carga en Postgres:
#   staging  stg_facturas, stg_factura_lineas, stg_clientes, stg_productos, stg_sucursales
#   marts    la estrella de la sesión 7: dim_fecha, dim_cliente, dim_sucursal (SCD 2), dim_producto, fct_ventas
# Esquema al escribir (schema-on-write): cada tabla se crea con sus tipos y Postgres rechaza lo que no
# cumple. En el almacén no se ven archivos: el motor y el almacenamiento vienen juntos y solo se llega a
# los datos con SQL, a través de Postgres.
# Uso (dentro del loader): python load_warehouse.py
# ============================================================
from common import duck, money, thousands, WAREHOUSE_URL, LANDING

V = f'{LANDING}/ventas'
con = duck()
con.execute('install postgres_scanner; load postgres_scanner')
con.execute(f"attach '{WAREHOUSE_URL}' as wh (type postgres)")       # Postgres se ve como la base «wh»
for schema in ('staging', 'marts'):                                  # empezar de cero: se puede repetir
    con.execute(f"call postgres_execute('wh', 'drop schema if exists {schema} cascade')").fetchall()
    con.execute(f"call postgres_execute('wh', 'create schema {schema}')").fetchall()

# ---------- staging: cada fuente, tipada (lo mismo que los stg_ de silver) ----------
con.execute(f"""create table wh.staging.stg_facturas as
    select distinct factura_id, cast(fecha as date) as fecha, sucursal_id, cliente_id, cast(total as decimal(12,2)) as total
    from read_parquet('{V}/*/facturas_lote_*.parquet')""")
con.execute(f"create table wh.staging.stg_factura_lineas as select * from '{V}/2026-09-30/factura_lineas.parquet'")
con.execute(f"create table wh.staging.stg_clientes as select cliente_id, nombre as cliente, correo from '{V}/2026-09-30/clientes.parquet'")
con.execute(f"create table wh.staging.stg_productos as select producto_id, nombre as producto, precio from '{V}/2026-09-30/productos.parquet'")
con.execute(f"create table wh.staging.stg_sucursales as select sucursal_id, nombre as sucursal, region from '{V}/2026-07-03/sucursales.parquet'")

# ---------- marts: la estrella ----------
con.execute("""create table wh.marts.dim_fecha as
    select cast(d as date) as fecha, year(d) as anio, quarter(d) as trimestre, month(d) as mes, isodow(d) as dia_semana
    from range((select min(fecha) from wh.staging.stg_facturas),
               (select max(fecha) from wh.staging.stg_facturas) + interval 1 day, interval 1 day) t(d)""")
con.execute("""create table wh.marts.dim_cliente as
    select -1 as cliente_sk, null::int as cliente_id, 'Desconocido' as cliente, null::varchar as correo
    union all select cliente_id, cliente_id, cliente, correo from wh.staging.stg_clientes""")
con.execute("create table wh.marts.dim_producto as select producto_id, producto, precio from wh.staging.stg_productos")
con.execute(f"""create table wh.marts.dim_sucursal as
    select s.sucursal_id as sucursal_sk, s.sucursal_id, s.sucursal, coalesce(c.region_anterior, s.region) as region,
           date '2020-01-01' as vigente_desde, coalesce(c.fecha_efectiva - 1, date '9999-12-31') as vigente_hasta,
           c.sucursal_id is null as es_vigente
    from wh.staging.stg_sucursales s left join '{V}/2026-07-03/cambio_region.parquet' c using (sucursal_id)
    union all
    select 5 + row_number() over (order by c.sucursal_id), c.sucursal_id, s.sucursal, c.region_nueva,
           c.fecha_efectiva, date '9999-12-31', true
    from '{V}/2026-07-03/cambio_region.parquet' c join wh.staging.stg_sucursales s using (sucursal_id)""")
con.execute("""create table wh.marts.fct_ventas as
    select l.factura_id, l.linea, f.fecha, d.sucursal_sk, coalesce(f.cliente_id, -1) as cliente_sk,
           l.producto_id, l.cantidad, l.importe
    from wh.staging.stg_factura_lineas l
    join wh.staging.stg_facturas f using (factura_id)
    join wh.marts.dim_sucursal d on d.sucursal_id = f.sucursal_id and f.fecha between d.vigente_desde and d.vigente_hasta""")
con.execute("call postgres_execute('wh', 'alter table marts.fct_ventas add primary key (factura_id, linea)')").fetchall()

counts = [con.execute(f'select count(*) from wh.marts.{t}').fetchall()[0][0]
          for t in ('dim_fecha', 'dim_cliente', 'dim_sucursal', 'dim_producto', 'fct_ventas')]
print('S8 | ALMACÉN (Postgres) · staging: 5 tablas · marts: dim_fecha, dim_cliente, dim_sucursal, dim_producto, fct_ventas')
print('S8 |   filas de la estrella: ' + ' · '.join(thousands(c) for c in counts))
sales = con.execute('select sum(importe) from wh.marts.fct_ventas where year(fecha) = 2025').fetchall()[0][0]
print(f'S8 |   ventas 2025 en marts.fct_ventas: {money(sales)}')
