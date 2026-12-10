# ============================================================
# loader/partition.py · PARTICIÓN: los eventos de delivery, una carpeta por día
# Qué hace:
#   1. lee landing/delivery/2026-12-01/eventos.parquet (el mes entero, en un archivo) y lo escribe
#      en s3://lake/curated/delivery/events/event_date=2026-11-01/ … event_date=2026-11-30/
#      (curated = reordenado para leer; siguen siendo archivos, sin catálogo);
#   2. responde la misma pregunta tres veces y mide cuánto hay que leer:
#      «¿cuántos eventos y cuánto dinero hubo el 30 de noviembre?»
#        a) el archivo único, todas las columnas (select *)
#        b) el archivo único, solo las 2 columnas que usa la pregunta (event_ts, amount)
#        c) la carpeta del 30 de noviembre, las mismas 2 columnas
# Los MB se miden con parquet_metadata: el pie de cada Parquet dice cuánto pesa cada bloque de columna.
# Uso (dentro del loader): python partition.py
# ============================================================
import time
from common import duck, money, thousands, LAKE_BUCKET

SINGLE = f's3://{LAKE_BUCKET}/landing/delivery/2026-12-01/eventos.parquet'
PARTS = f's3://{LAKE_BUCKET}/curated/delivery/events'
con = duck()

# 1. escribir una carpeta por día (estilo Hive: columna=valor en el nombre de la carpeta)
con.execute(f"""copy (select *, cast(event_ts as date) as event_date from read_parquet('{SINGLE}'))
                to '{PARTS}' (format parquet, partition_by (event_date), overwrite_or_ignore true)""").fetchall()
days = con.execute(f"select count(distinct event_date) from read_parquet('{PARTS}/*/*.parquet', hive_partitioning = true)").fetchall()[0][0]
print(f'S8 | {thousands(days)} carpetas escritas en curated/delivery/events/event_date=…/')


def mb(pattern, columns=None):
    """MB comprimidos que hay que leer: las columnas pedidas (o todas) de los archivos del patrón."""
    where = '' if not columns else 'where path_in_schema in (' + ','.join(f"'{c}'" for c in columns) + ')'
    m, files = con.execute(f"""select sum(total_compressed_size) / 1e6, count(distinct file_name)
                               from parquet_metadata('{pattern}') {where}""").fetchall()[0]
    return m, files


def answer(query):
    t0 = time.time()
    n, total = con.execute(query).fetchall()[0]
    return n, total, time.time() - t0


cases = [
    ('a) archivo único, select *', mb(SINGLE),
     f"select count(*), sum(amount) from (select * from read_parquet('{SINGLE}') where cast(event_ts as date) = date '2026-11-30')"),
    ('b) archivo único, 2 columnas', mb(SINGLE, ['event_ts', 'amount']),
     f"select count(*), sum(amount) from read_parquet('{SINGLE}') where cast(event_ts as date) = date '2026-11-30'"),
    ('c) partición del 30, 2 columnas', mb(f'{PARTS}/event_date=2026-11-30/*.parquet', ['event_ts', 'amount']),
     f"select count(*), sum(amount) from read_parquet('{PARTS}/*/*.parquet', hive_partitioning = true) where event_date = date '2026-11-30'"),
]
print('S8 | «¿Cuántos eventos y cuánto dinero el 30 de noviembre?»')
print(f"S8 |   {'forma de leer':<32} {'MB leídos':>10} {'archivos':>9}   respuesta")
for label, (m, files), query in cases:
    n, total, secs = answer(query)
    print(f"S8 |   {label:<32} {f'{m:.2f}'.replace('.', ','):>10} {files:>9}   {thousands(n)} eventos · {money(total)}")
whole = mb(f'{PARTS}/event_date=2026-11-30/*.parquet')[0]
print(f"S8 | La carpeta del 30 con todas sus columnas pesa {f'{whole:.1f}'.replace('.', ',')} MB; las otras 29 carpetas no se abren.")
