# ============================================================
# loader/common.py · utilidades que comparten todos los scripts del loader
#   s3()            el almacenamiento de objetos (RustFS) visto como sistema de archivos: buckets y rutas
#   duck()          DuckDB con un «secreto» S3: entiende rutas s3://bucket/carpeta/archivo.parquet
#   duck_catalog()  DuckDB conectada además al CATÁLOGO DE TABLAS (Lakekeeper) como «lh»
#   catalog()       el mismo catálogo de tablas, visto desde pyiceberg (para crear y registrar tablas)
#   create_table()  crea una tabla Iceberg con una ruta legible y la llena con una consulta (repetible)
#   control()       imprime un control de calidad: [PASA] o [FALLA]
#   money(), thousands()   formatos como en las láminas: $68 382,20 y 1 882
# Las direcciones y credenciales llegan como variables de entorno desde compose.yaml.
# ============================================================
import os
import time
import duckdb
from pyarrow import fs

# --- direcciones DENTRO de la red de Compose (el nombre del servicio funciona como nombre de host)
S3_ENDPOINT = os.environ.get('S3_ENDPOINT', 'http://storage:9000')        # la API S3 de RustFS
S3_KEY = os.environ.get('S3_ACCESS_KEY', 'admin_s8')                       # usuario S3 (solo práctica)
S3_SECRET = os.environ.get('S3_SECRET_KEY', 'secreto_s8')                  # contraseña S3 (solo práctica)
CATALOG_URL = os.environ.get('CATALOG_URL', 'http://catalog:8181/catalog') # la API Iceberg REST de Lakekeeper
WAREHOUSE_URL = os.environ.get('WAREHOUSE_URL', 'postgresql://almacen:almacen@warehouse:5432/almacen')
REGION = 'us-east-1'            # RustFS no usa regiones, pero los clientes S3 piden una: la de omisión

SOURCE_BUCKET = 'fuente'        # la fuente simulada: donde cada sistema deja sus exportaciones
LAKE_BUCKET = 'lake'            # el data lake: landing/ (como llega) y curated/ (reordenado para leer)
LAKEHOUSE_BUCKET = 'lakehouse'  # donde el catálogo de tablas guarda las tablas Iceberg
WAREHOUSE_NAME = 'lakehouse'    # el nombre del «warehouse» de Iceberg dentro de Lakekeeper
LANDING = f's3://{LAKE_BUCKET}/landing'


def s3():
    """El almacenamiento de objetos como sistema de archivos (pyarrow): crear buckets, copiar, listar."""
    host = S3_ENDPOINT.split('://', 1)[1]                  # storage:9000, sin http://
    return fs.S3FileSystem(access_key=S3_KEY, secret_key=S3_SECRET, endpoint_override=host,
                           scheme='http',                   # sin TLS: es la red interna de la práctica
                           region=REGION, allow_bucket_creation=True, allow_bucket_deletion=True)


def duck():
    """DuckDB que lee y escribe en el almacenamiento S3."""
    con = duckdb.connect()
    con.execute('install httpfs; load httpfs')              # la extensión que habla HTTP y S3
    host = S3_ENDPOINT.split('://', 1)[1]
    # Un «secreto» es la credencial que DuckDB usa para cada ruta s3://
    #   url_style 'path': la URL es http://storage:9000/lake/… (path-style), no http://lake.storage:9000/…
    #   (virtual-hosted). Los S3 compatibles, como RustFS, piden path-style.
    con.execute(f"""create secret rustfs (type s3, key_id '{S3_KEY}', secret '{S3_SECRET}',
                    endpoint '{host}', url_style 'path', use_ssl false, region '{REGION}')""")
    return con


def duck_catalog():
    """DuckDB conectada al catálogo de tablas: una tabla Iceberg se escribe lh.<capa>.<tabla>."""
    con = duck()
    con.execute('install iceberg; load iceberg; install avro; load avro')   # Iceberg lee manifiestos Avro
    # ATTACH a un catálogo Iceberg REST: DuckDB le pregunta al catálogo por cada nombre de tabla
    # y el catálogo responde con la ruta del metadata.json actual.
    #   authorization_type 'none': Lakekeeper corre sin usuarios en la práctica
    #   access_delegation_mode 'none': DuckDB usa su propio secreto S3 (no pide credenciales al catálogo)
    con.execute(f"""attach '{WAREHOUSE_NAME}' as lh (type iceberg, endpoint '{CATALOG_URL}',
                    authorization_type 'none', access_delegation_mode 'none')""")
    return con


def catalog():
    """El catálogo de tablas desde pyiceberg: crear, borrar y registrar tablas por su nombre."""
    from pyiceberg.catalog import load_catalog
    return load_catalog('lakekeeper', type='rest', uri=CATALOG_URL, warehouse=WAREHOUSE_NAME,
                        **{'s3.endpoint': S3_ENDPOINT, 's3.access-key-id': S3_KEY,
                           's3.secret-access-key': S3_SECRET, 's3.path-style-access': 'true',
                           's3.region': REGION})


def create_table(con, cat, ident, query):
    """Crea <capa>.<tabla> en el catálogo con la ruta s3://lakehouse/<capa>/<tabla>/ y la llena.
    Si ya existía, la borra con sus archivos y la crea de nuevo: el script se puede repetir.
    purge = borrar la entrada del catálogo de tablas Y los archivos (drop sin purge deja los archivos)."""
    from pyiceberg.exceptions import TableAlreadyExistsError, BadRequestError
    ns, name = ident.split('.')
    if ns not in [n[0] for n in cat.list_namespaces()]:
        cat.create_namespace(ns)                       # un namespace por capa: bronze, silver, gold
    if cat.table_exists(ident):
        cat.purge_table(ident)                         # borra la entrada del catálogo y, con una tarea aparte, sus archivos
    schema = con.sql(f'select * from ({query}) limit 0').to_arrow_table().schema
    for _ in range(120):                               # hasta que esa tarea termine, la ruta está ocupada: esperar
        try:
            cat.create_table(ident, schema=schema, location=f's3://{LAKEHOUSE_BUCKET}/{ns}/{name}')
            break
        except (TableAlreadyExistsError, BadRequestError):
            time.sleep(1)
    else:
        raise SystemExit(f'S8 | ✗ La ruta de {ident} sigue ocupada después de 2 minutos: repita el comando.')
    # La tabla nace vacía (metadata 00000, sin snapshot). El INSERT es un commit: escribe los Parquet
    # en data/, un manifiesto y un snapshot en metadata/, y un metadata.json nuevo al que apunta el catálogo.
    con.execute(f'insert into lh.{ident} {query}').fetchall()
    n = con.execute(f'select count(*) from lh.{ident}').fetchall()[0][0]
    print(f'S8 | {ident:<28} {thousands(n):>6} filas → s3://{LAKEHOUSE_BUCKET}/{ns}/{name}/')
    return n


def control(label, ok, detail):
    """Un control de calidad, como en S6: se imprime y se puede leer en el log."""
    print(f"S8 | [{'PASA ' if ok else 'FALLA'}] {label}: {detail}")
    return ok


def money(x):
    """$68 382,20: miles con espacio y decimales con coma, como en las láminas."""
    return '$' + f'{float(x):,.2f}'.replace(',', ' ').replace('.', ',')


def thousands(n):
    return f'{int(n):,}'.replace(',', ' ')
