"""Sesión 7 · datos de la cadena (semilla 7) y las cifras de las cinco estaciones.
Ejecutar: python3 tienda_s7.py  -> imprime todas las salidas usadas en documento y láminas."""
import random, datetime as dt, duckdb

random.seed(7)
con = duckdb.connect()

# ---------- fuente ----------
sucursales = [(1, 'Quito Norte', 'Sierra'), (2, 'Quito Sur', 'Sierra'),
              (3, 'Santo Domingo', 'Sierra'), (4, 'Guayaquil', 'Costa'), (5, 'Manta', 'Costa')]
productos = [(1, 'Arroz 5 kg', 6.80), (2, 'Aceite 1 L', 3.45), (3, 'Atún x3', 4.90),
             (4, 'Café 250 g', 5.25), (5, 'Leche 1 L', 1.10), (6, 'Detergente 2 kg', 7.95)]
nombres = ['Ana', 'Luis', 'María', 'Jorge', 'Carmen', 'Pedro', 'Lucía', 'Diego', 'Sofía', 'Andrés',
           'Paola', 'Raúl', 'Elena', 'Marco', 'Rosa', 'Iván', 'Gabriela', 'Hugo', 'Daniela', 'Óscar',
           'Valeria', 'Fernando', 'Isabel', 'Tomás', 'Patricia', 'Javier', 'Mónica', 'Samuel', 'Inés', 'Rafael']
clientes = [(i + 1, n, f"{n.lower().replace('í','i').replace('é','e').replace('ó','o').replace('á','a')}{i+1}@correo.ec")
            for i, n in enumerate(nombres)]

con.execute("create table sucursal_fuente(sucursal_id int, nombre text, region text)")
con.executemany("insert into sucursal_fuente values (?,?,?)", sucursales)
con.execute("create table cliente_fuente(cliente_id int, nombre text, correo text)")
con.executemany("insert into cliente_fuente values (?,?,?)", clientes)
con.execute("create table producto(producto_id int, nombre text, precio decimal(10,2))")
con.executemany("insert into producto values (?,?,?)", productos)

facturas, lineas, puente = [], [], []
d, fin, fid = dt.date(2025, 1, 1), dt.date(2026, 9, 30), 1000
while d <= fin:
    for _ in range(random.randint(2, 4)):
        fid += 1
        suc = random.choices([1, 2, 3, 4, 5], weights=[3, 2, 2, 3, 1])[0]
        cli = random.randint(1, 30)
        tot = 0
        for ln in range(1, random.randint(1, 4) + 1):
            p = random.choice(productos)
            q = random.randint(1, 5)
            imp = round(p[2] * q, 2)
            tot += imp
            lineas.append((fid, ln, p[0], q, imp))
        facturas.append((fid, d, suc, cli, round(tot, 2)))
        r = random.random()
        if r < 0.15:
            puente.append((fid, 'TARJ10'))
        elif r < 0.22:
            puente.append((fid, 'TARJ10')); puente.append((fid, 'FIDEL'))
    d += dt.timedelta(days=1)

con.execute("create table factura(factura_id int, fecha date, sucursal_id int, cliente_id int, total decimal(12,2))")
con.executemany("insert into factura values (?,?,?,?,?)", facturas)
con.execute("create table factura_linea(factura_id int, linea int, producto_id int, cantidad int, importe decimal(12,2))")
con.executemany("insert into factura_linea values (?,?,?,?,?)", lineas)
con.execute("create table factura_promocion(factura_id int, promocion text)")
con.executemany("insert into factura_promocion values (?,?)", puente)

q = lambda s: con.execute(s).fetchall()
def show(t, s):
    print(f"\n--- {t}"); r = con.execute(s); cols = [c[0] for c in r.description]
    print(" | ".join(cols)); [print(" | ".join(str(x) for x in row)) for row in r.fetchall()]

show("Volumen", """select (select count(*) from factura) facturas, (select count(*) from factura_linea) lineas,
 (select count(*) from factura_promocion) filas_puente, (select count(distinct factura_id) from factura_promocion) facturas_con_promo,
 (select sum(total) from factura) total_general""")
show("Ventas 2025 (cifra correcta)", "select count(*) facturas, sum(total) total from factura where year(fecha)=2025")

# ---------- E1 grano ----------
con.execute("""create table hecho_linea_mal as select l.*, f.fecha, f.sucursal_id, f.cliente_id, f.total as total_factura
               from factura_linea l join factura f using(factura_id)""")
show("E1 · grano: total 2025 sumando total_factura sobre filas de línea",
     """select count(*) filas, sum(total_factura) total_mal, sum(importe) total_bien from hecho_linea_mal where year(fecha)=2025""")
show("E1 · factura 1001 a la vista", "select factura_id, linea, producto_id, cantidad, importe, total_factura from hecho_linea_mal where factura_id=1001 order by linea")
show("E1 · factura con 4 líneas (primera)", """select factura_id, linea, importe, total_factura from hecho_linea_mal
     where factura_id=(select min(factura_id) from factura_linea group by factura_id having count(*)=4 order by 1 limit 1) order by linea""")
show("E1 · distribución de líneas por factura", "select n_lineas, count(*) facturas from (select factura_id, count(*) n_lineas from factura_linea group by 1) group by 1 order by 1")

# ---------- E2 fan-out ----------
show("E2 · filas antes y después de unir con la tabla puente (2025, grano factura)",
     """select (select count(*) from factura where year(fecha)=2025) antes,
       (select count(*) from factura f left join factura_promocion p using(factura_id) where year(f.fecha)=2025) despues,
       (select sum(total) from factura where year(fecha)=2025) total_antes,
       (select sum(f.total) from factura f left join factura_promocion p using(factura_id) where year(f.fecha)=2025) total_despues""")
show("E2 · con líneas además del puente (2025)",
     """select count(*) filas, sum(l.importe) total from factura f join factura_linea l using(factura_id)
        left join factura_promocion p using(factura_id) where year(f.fecha)=2025""")
show("E2 · una factura con dos promociones", """select f.factura_id, f.total, p.promocion from factura f join factura_promocion p using(factura_id)
     where f.factura_id=(select min(factura_id) from factura_promocion group by factura_id having count(*)=2 order by 1 limit 1)""")
show("E2 · corrección: promoción como marca (exists) — ventas 2025 con TARJ10",
     """select count(*) facturas, sum(total) total from factura f where year(fecha)=2025
        and exists(select 1 from factura_promocion p where p.factura_id=f.factura_id and p.promocion='TARJ10')""")

# ---------- E3 SCD1 vs SCD2 ----------
show("Ventas 2025 por sucursal", "select sucursal_id, count(*) facturas, sum(total) total from factura where year(fecha)=2025 group by 1 order by 1")
# cifra aprobada: región vigente en enero 2026
show("Cifra aprobada (enero 2026) · ventas 2025 por región",
     """select s.region, sum(f.total) total from factura f join sucursal_fuente s using(sucursal_id) where year(f.fecha)=2025 group by 1 order by 1""")
# SCD1: sobrescribe
con.execute("create table dim_sucursal_t1 as select * from sucursal_fuente")
con.execute("update dim_sucursal_t1 set region='Costa' where sucursal_id=3")
show("SCD 1 (octubre 2026) · ventas 2025 por región",
     """select s.region, sum(f.total) total from factura f join dim_sucursal_t1 s using(sucursal_id) where year(f.fecha)=2025 group by 1 order by 1""")
# SCD2
con.execute("""create table dim_sucursal(sucursal_sk int, sucursal_id int, nombre text, region text,
               vigente_desde date, vigente_hasta date, es_vigente boolean)""")
con.execute("""insert into dim_sucursal select sucursal_id, sucursal_id, nombre, region, date '2020-01-01', date '9999-12-31', true from sucursal_fuente""")
con.execute("update dim_sucursal set vigente_hasta=date '2026-06-30', es_vigente=false where sucursal_id=3 and es_vigente")
con.execute("insert into dim_sucursal values (6, 3, 'Santo Domingo', 'Costa', date '2026-07-01', date '9999-12-31', true)")
show("dim_sucursal SCD 2", "select * from dim_sucursal order by sucursal_id, vigente_desde")
show("SCD 2 · ventas 2025 por región",
     """select s.region, sum(f.total) total from factura f join dim_sucursal s on s.sucursal_id=f.sucursal_id
        and f.fecha between s.vigente_desde and s.vigente_hasta where year(f.fecha)=2025 group by 1 order by 1""")
show("SCD 2 · ventas jul-sep 2026 por región",
     """select s.region, sum(f.total) total from factura f join dim_sucursal s on s.sucursal_id=f.sucursal_id
        and f.fecha between s.vigente_desde and s.vigente_hasta where f.fecha>=date '2026-07-01' group by 1 order by 1""")
show("SCD 2 · control: filas del hecho antes y después de unir con la dimensión versionada",
     """select (select count(*) from factura) antes, (select count(*) from factura f join dim_sucursal s on s.sucursal_id=f.sucursal_id
        and f.fecha between s.vigente_desde and s.vigente_hasta) despues,
        (select count(*) from factura f join dim_sucursal s on s.sucursal_id=f.sucursal_id) despues_sin_fecha""")
show("Sucursal 3 · ventas 2025 (las que cambian de región con tipo 1)", "select count(*) facturas, sum(total) total from factura where year(fecha)=2025 and sucursal_id=3")

# correo tipo 1
show("Cliente 7 antes", "select * from cliente_fuente where cliente_id=7")

# ---------- E4 carga SCD 2 que no se repite igual ----------
cambios = [(3, 'Santo Domingo', 'Costa')]
def staging(run_ts):
    con.execute("drop table if exists stg_sucursal")
    con.execute(f"""create table stg_sucursal as select s.sucursal_id, s.nombre,
        case when s.sucursal_id=3 then 'Costa' else s.region end region, timestamp '{run_ts}' cargado_en from sucursal_fuente s""")

def dim_base():
    con.execute("drop table if exists d2")
    con.execute("""create table d2 as select sucursal_id sucursal_sk, sucursal_id, nombre, region, timestamp '2026-06-01 02:00' cargado_en,
                 date '2020-01-01' vigente_desde, date '9999-12-31' vigente_hasta, true es_vigente from sucursal_fuente""")

def cargar(fecha, compara_todo):
    cond = "(d.nombre<>s.nombre or d.region<>s.region" + (" or d.cargado_en<>s.cargado_en)" if compara_todo else ")")
    cambiados = [r[0] for r in q(f"select s.sucursal_id from stg_sucursal s join d2 d on d.sucursal_id=s.sucursal_id and d.es_vigente where {cond}")]
    for sid in cambiados:
        con.execute(f"update d2 set vigente_hasta=date '{fecha}' - 1, es_vigente=false where sucursal_id={sid} and es_vigente")
        con.execute(f"""insert into d2 select (select max(sucursal_sk)+1 from d2), sucursal_id, nombre, region, cargado_en,
                     date '{fecha}', date '9999-12-31', true from stg_sucursal where sucursal_id={sid}""")
    return len(cambiados)

for compara_todo in (True, False):
    dim_base()
    etiqueta = "MAL (compara todas las columnas, incluida cargado_en)" if compara_todo else "BIEN (compara solo atributos del negocio)"
    staging('2026-07-03 02:00'); n1 = cargar('2026-07-03', compara_todo)
    staging('2026-07-04 02:00'); n2 = cargar('2026-07-04', compara_todo)
    staging('2026-07-05 02:00'); n3 = cargar('2026-07-05', compara_todo)
    tot = q("select count(*) from d2")[0][0]
    print(f"\n--- E4 · {etiqueta}: versiones nuevas por ejecución = {n1}, {n2}, {n3}; filas en la dimensión = {tot}")
    if compara_todo:
        show("E4 · sucursal 1 con la carga mala", "select sucursal_sk, sucursal_id, region, cargado_en, vigente_desde, vigente_hasta, es_vigente from d2 where sucursal_id=1 order by vigente_desde")

# fecha efectiva vs detección
show("Fecha efectiva (1 jul) vs detección (3 jul): ventas de la sucursal 3 los días 1 y 2 de julio",
     "select count(*) facturas, sum(total) total from factura where sucursal_id=3 and fecha between date '2026-07-01' and date '2026-07-02'")
show("Ventas jul-sep 2026 por región si la vigencia arranca en la fecha de detección (3 jul)",
     """with d as (select * from dim_sucursal) select case when f.sucursal_id=3 and f.fecha<date '2026-07-03' then 'Sierra'
        else s.region end region, sum(f.total) total from factura f join dim_sucursal s on s.sucursal_id=f.sucursal_id and s.es_vigente
        where f.fecha>=date '2026-07-01' group by 1 order by 1""")

# ---------- ficha: preguntas de negocio ----------
show("Q · ventas 2025 por región (SCD 2)", """select s.region, count(*) facturas, sum(f.total) total from factura f join dim_sucursal s on s.sucursal_id=f.sucursal_id
        and f.fecha between s.vigente_desde and s.vigente_hasta where year(f.fecha)=2025 group by 1 order by 1""")
show("Q · ticket promedio 2025", "select round(avg(total),2) ticket from factura where year(fecha)=2025")
show("Q · unidades 2025 por producto (grano línea)", """select p.nombre, sum(l.cantidad) unidades, sum(l.importe) importe from factura_linea l join factura f using(factura_id)
        join producto p using(producto_id) where year(f.fecha)=2025 group by 1 order by 3 desc""")

show("Factura 1004 completa", """select f.factura_id, f.fecha, s.nombre sucursal, c.cliente_id, c.nombre cliente, l.linea, p.nombre producto, l.cantidad, l.importe
  from factura f join factura_linea l using(factura_id) join producto p using(producto_id) join sucursal_fuente s using(sucursal_id)
  join cliente_fuente c using(cliente_id) where factura_id=1004 order by linea""")
show("Factura 1012 (dos promociones) líneas", "select factura_id, count(*) lineas, sum(importe) from factura_linea where factura_id=1012 group by 1")
show("Unir la factura 1004 con puente", "select count(*) from factura_promocion where factura_id=1004")
show("Promos: facturas con 1 y 2 promos en 2025", """select n, count(*) from (select p.factura_id, count(*) n from factura_promocion p join factura f using(factura_id) where year(f.fecha)=2025 group by 1) group by 1""")
show("dim_fecha filas 2025-01-01..2026-09-30", "select count(*) from range(date '2025-01-01', date '2026-10-01', interval 1 day)")
show("E1 · distribución de líneas por factura, solo 2025", """select n_lineas, count(*) facturas from (select l.factura_id, count(*) n_lineas from factura_linea l
     join factura f using(factura_id) where year(f.fecha)=2025 group by 1) group by 1 order by 1""")
