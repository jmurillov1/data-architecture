# ============================================================
# loader/partition_city.py · PARTICIÓN POR CIUDAD: cuándo la partición por día no ayuda
# Qué hace:
#   1. lee landing/delivery/2026-12-01/eventos.parquet y lo escribe en
#      s3://lake/curated/delivery/events_by_city/city=…/ (una carpeta por ciudad, estilo Hive);
#   2. responde «¿cuántos eventos y cuánto dinero hubo en Cuenca durante todo noviembre?» de tres
#      formas y mide cuánto hay que leer:
#        a) el archivo único, las 2 columnas que usa la pregunta (city, amount)
#        b) la partición por día (las 30 carpetas que dejó partition.py), las mismas 2 columnas
#        c) solo la carpeta city=Cuenca: la ciudad va en la ruta y se lee amount
# Antes necesita ./run.sh ingest y ./run.sh partition. Se puede repetir.
# Uso: docker compose exec loader python partition_city.py
# ============================================================
from common import duck, s3, money, thousands, LAKE_BUCKET

SINGLE = f's3://{LAKE_BUCKET}/landing/delivery/2026-12-01/eventos.parquet'
BY_DAY = f's3://{LAKE_BUCKET}/curated/delivery/events'
BY_CITY = f's3://{LAKE_BUCKET}/curated/delivery/events_by_city'
con = duck()

# 1. escribir una carpeta por ciudad; primero se vacía, para que repetir no deje archivos viejos
s3().delete_dir_contents(f'{LAKE_BUCKET}/curated/delivery/events_by_city', missing_dir_ok=True)
con.execute(f"""copy (select * from read_parquet('{SINGLE}'))
                to '{BY_CITY}' (format parquet, partition_by (city), overwrite_or_ignore true)""").fetchall()
cities = con.execute(f"select count(distinct city) from read_parquet('{BY_CITY}/*/*.parquet', hive_partitioning = true)").fetchall()[0][0]
print(f'S8 | {thousands(cities)} carpetas escritas en curated/delivery/events_by_city/city=…/')

def mb(pattern, columns):
    """MB comprimidos que hay que leer: las columnas pedidas de los archivos del patrón."""
    names = ','.join(f"'{c}'" for c in columns)
    m, files = con.execute(f"""select sum(total_compressed_size) / 1e6, count(distinct file_name)
                               from parquet_metadata('{pattern}') where path_in_schema in ({names})""").fetchall()[0]
    return m, files

def answer(query):
    n, total = con.execute(query).fetchall()[0]
    return n, total

# La pregunta cubre todo noviembre, que es todo el contenido del conjunto: no hace falta filtrar por fecha.
cases = [
    ('a) archivo único, 2 columnas', mb(SINGLE, ['city', 'amount']),
     f"select count(*), sum(amount) from read_parquet('{SINGLE}') where city = 'Cuenca'"),
    ('b) partición por día, 30 carpetas', mb(f'{BY_DAY}/*/*.parquet', ['city', 'amount']),
     f"select count(*), sum(amount) from read_parquet('{BY_DAY}/*/*.parquet', hive_partitioning = true) where city = 'Cuenca'"),
    ('c) partición city=Cuenca', mb(f'{BY_CITY}/city=Cuenca/*.parquet', ['amount']),
     f"select count(*), sum(amount) from read_parquet('{BY_CITY}/*/*.parquet', hive_partitioning = true) where city = 'Cuenca'"),
]
print('S8 | «¿Cuántos eventos y cuánto dinero en Cuenca durante noviembre?»')
print(f"S8 |   {'forma de leer':<34} {'MB leídos':>10} {'archivos':>9}   respuesta")
answers = []
for label, (m, files), query in cases:
    n, total = answer(query)
    answers.append((n, round(float(total), 2)))
    print(f"S8 |   {label:<34} {f'{m:.2f}'.replace('.', ','):>10} {files:>9}   {thousands(n)} eventos · {money(total)}")
same = len(set(answers)) == 1
print(f"S8 | La respuesta es {'la misma' if same else 'DISTINTA'} en las tres formas.")
