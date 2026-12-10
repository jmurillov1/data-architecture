# ============================================================
# loader/source/make_source.py · crea la FUENTE SIMULADA (no es parte del lago)
# Qué hace: deja en el bucket «fuente» lo que cada sistema exporta, como lo exporta.
# Es la zona de intercambio: en la vida real sería un SFTP, una API o la base de cada sistema.
#   ventas/   la cadena de 5 sucursales de la sesión 7 (semilla 7), una carpeta por entrega:
#             2026-06-30  catálogo de sucursales (Santo Domingo en Sierra)
#             2026-07-03  catálogo de sucursales (ya en Costa) y el aviso del cambio de región
#             2026-09-30  facturas (fecha y total como TEXTO), líneas, clientes y productos
#             2026-10-01  el lote REENVIADO: repite facturas del 29 de septiembre
#   delivery/ la app de delivery entrega noviembre en UN archivo: 6 000 000 de eventos
#   seguros/  5 PDF de siniestros (datos no estructurados)
#   apps/     logs de la app en JSON, un evento por línea (semiestructurados)
# Al final imprime una vista previa, para mirar la fuente ANTES de ingerirla.
# Uso (dentro del loader): python source/make_source.py      (≈ 30 s; EVENTS=1000000 para ir más rápido)
# ============================================================
import io
import os
import sys
import json
import random
import contextlib
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # para importar loader/common.py
from common import duck, s3, thousands, SOURCE_BUCKET, S3_KEY, S3_SECRET, S3_ENDPOINT, REGION

EVENTS = int(os.environ.get('EVENTS', '6000000'))
SRC = f's3://{SOURCE_BUCKET}'
fs3 = s3()
fs3.create_dir(SOURCE_BUCKET)                       # crea el bucket si no existe

# ---------- 1. la cadena: reutiliza tienda_s7.py (semilla 7) sin imprimir sus salidas ----------
here = os.path.dirname(os.path.abspath(__file__))
scope = {}
with contextlib.redirect_stdout(io.StringIO()):
    exec(open(os.path.join(here, 'tienda_s7.py'), encoding='utf-8').read(), scope)
src = scope['con']                                  # la conexión DuckDB que crea tienda_s7.py
src.execute('install httpfs; load httpfs')
src.execute(f"""create secret rustfs (type s3, key_id '{S3_KEY}', secret '{S3_SECRET}',
                endpoint '{S3_ENDPOINT.split('://', 1)[1]}', url_style 'path', use_ssl false, region '{REGION}')""")

V = f'{SRC}/ventas'
as_text = "factura_id, strftime(fecha, '%Y-%m-%d') as fecha, sucursal_id, cliente_id, cast(total as varchar) as total"
exports = [   # (entrega, archivo, consulta): así exporta el sistema de ventas
    ('2026-06-30', 'sucursales', 'select * from sucursal_fuente'),
    ('2026-07-03', 'sucursales', "select sucursal_id, nombre, case when sucursal_id = 3 then 'Costa' else region end as region from sucursal_fuente"),
    ('2026-07-03', 'cambio_region', "select 3 as sucursal_id, 'Sierra' as region_anterior, 'Costa' as region_nueva, date '2026-07-01' as fecha_efectiva"),
    ('2026-09-30', 'facturas_lote_principal', f"select {as_text} from factura where fecha < date '2026-09-30'"),
    ('2026-09-30', 'factura_lineas', 'select * from factura_linea'),
    ('2026-09-30', 'clientes', 'select * from cliente_fuente'),
    ('2026-09-30', 'productos', 'select * from producto'),
    ('2026-10-01', 'facturas_lote_30sep', f"select {as_text} from factura where fecha >= date '2026-09-29'"),
]
for day, name, query in exports:
    src.execute(f"copy ({query}) to '{V}/{day}/{name}.parquet'")

# ---------- 2. la app de delivery: el mes de noviembre en un solo archivo ----------
con = duck()
con.execute('select setseed(0.8)')                  # misma semilla que la pista A: mismas cifras
con.execute(f"""copy (
  select i as event_id,
         timestamp '2026-11-01' + to_seconds(cast(floor(random()*30*86400) as bigint)) as event_ts,
         (['app_open','search','add_to_cart','checkout','order_paid','rider_assigned','delivered'])[1+cast(floor(random()*7) as int)] as event_type,
         cast(floor(random()*200000) as int) as user_id,
         cast(floor(random()*1500) as int) as restaurant_id,
         (['Quito','Guayaquil','Cuenca','Manta','Loja'])[1+cast(floor(random()*5) as int)] as city,
         round(random()*40, 2) as amount,
         md5(cast(i as varchar)) as session_id
  from range({EVENTS}) t(i) order by event_id
) to '{SRC}/delivery/2026-12-01/eventos.parquet' (format parquet)""")


# ---------- 3. la aseguradora: PDF de siniestros ----------
def tiny_pdf(lines):
    """Un PDF mínimo de una página con texto."""
    text = 'BT /F1 12 Tf 60 760 Td 16 TL ' + ' '.join(f'({l}) Tj T*' for l in lines) + ' ET'
    objs = ['<< /Type /Catalog /Pages 2 0 R >>', '<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
            '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>',
            f'<< /Length {len(text)} >>\nstream\n{text}\nendstream', '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>']
    out, offsets = io.BytesIO(), []
    out.write(b'%PDF-1.4\n')
    for i, o in enumerate(objs, 1):
        offsets.append(out.tell())
        out.write(f'{i} 0 obj\n{o}\nendobj\n'.encode('latin-1'))
    xref = out.tell()
    out.write(f'xref\n0 {len(objs)+1}\n0000000000 65535 f \n'.encode() + b''.join(f'{o:010d} 00000 n \n'.encode() for o in offsets))
    out.write(f'trailer\n<< /Size {len(objs)+1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n'.encode())
    return out.getvalue()


random.seed(8)
claims = [('Choque leve en estacionamiento', 'Quito'), ('Robo de celular', 'Guayaquil'),
          ('Granizo sobre vehiculo', 'Cuenca'), ('Inundacion en bodega', 'Manta'), ('Rotura de parabrisas', 'Loja')]
for i, (desc, city) in enumerate(claims, 1):
    with fs3.open_output_stream(f'{SOURCE_BUCKET}/seguros/2026-11-30/siniestro_2026-{i:04d}.pdf') as f:
        f.write(tiny_pdf([f'Aseguradora del Sur - Informe de siniestro N. 2026-{i:04d}', f'Ciudad: {city}',
                          f'Descripcion: {desc}', f'Monto reclamado: ${random.randint(200, 9000)},00',
                          'Estado: en revision', 'Documento de ejemplo generado para la practica S8']))

# ---------- 4. la app: logs en JSON, un evento por línea ----------
for day in ('2026-11-29', '2026-11-30'):
    lines = [json.dumps({'ts': f'{day}T{h:02d}:{random.randint(0, 59):02d}:00',
                         'level': random.choice(['INFO'] * 8 + ['WARN', 'ERROR']),
                         'service': random.choice(['api', 'pagos', 'rider']),
                         'msg': random.choice(['pedido creado', 'pago aprobado', 'timeout al asignar rider', 'reintento de pago'])})
             for h in range(24) for _ in range(5)]
    with fs3.open_output_stream(f'{SOURCE_BUCKET}/apps/{day}/app.json') as f:
        f.write(('\n'.join(lines) + '\n').encode())

# ---------- 5. vista previa: mirar la fuente antes de ingerirla ----------
print(f'S8 | FUENTE creada en s3://{SOURCE_BUCKET}/ · ventas (una carpeta por entrega):')
for day, name, _ in exports:
    n = con.execute(f"select count(*) from '{V}/{day}/{name}.parquet'").fetchall()[0][0]
    print(f'S8 |   ventas/{day}/{name + ".parquet":<30} {thousands(n):>6} filas')
print('S8 | facturas_lote_principal.parquet, primeras 3 filas:')
for r in con.execute(f"select * from '{V}/2026-09-30/facturas_lote_principal.parquet' order by factura_id limit 3").fetchall():
    print(f'S8 |   {r}')
types = con.execute(f"describe select * from '{V}/2026-09-30/facturas_lote_principal.parquet'").fetchall()
print('S8 | tipos tal como llegan: ' + ', '.join(f'{c[0]} {c[1]}' for c in types))
size = fs3.get_file_info(f'{SOURCE_BUCKET}/delivery/2026-12-01/eventos.parquet').size
print(f'S8 | delivery/2026-12-01/eventos.parquet  {thousands(EVENTS)} eventos en 1 archivo de {size / 1e6:.0f} MB')
print(f'S8 | seguros/2026-11-30/  {len(claims)} PDF · apps/2026-11-29 y 2026-11-30/  app.json (120 líneas cada uno)')
