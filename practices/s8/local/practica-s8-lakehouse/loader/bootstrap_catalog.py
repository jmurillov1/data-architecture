# ============================================================
# loader/bootstrap_catalog.py · prepara el CATÁLOGO DE TABLAS (table catalog), una sola vez
# Qué hace:
#   1. crea el bucket «lakehouse» en RustFS, donde vivirán las tablas Iceberg;
#   2. inicializa Lakekeeper (bootstrap: acepta los términos de uso; en la práctica no hay usuarios);
#   3. crea en Lakekeeper el warehouse «lakehouse», que apunta a ese bucket.
#      El catálogo de tablas guarda DÓNDE están las tablas (y con qué credenciales), nunca los datos.
# Si algo ya existe, lo deja como está (se puede ejecutar varias veces).
# Uso (dentro del loader): python bootstrap_catalog.py
# ============================================================
import json
import urllib.request
import urllib.error
from common import s3, CATALOG_URL, S3_ENDPOINT, S3_KEY, S3_SECRET, REGION, LAKEHOUSE_BUCKET, WAREHOUSE_NAME

MANAGEMENT = CATALOG_URL.rsplit('/catalog', 1)[0] + '/management/v1'   # la API de administración


def call(method, url, body=None):
    """Llamada HTTP con JSON a la API de administración de Lakekeeper."""
    req = urllib.request.Request(url, method=method, data=json.dumps(body).encode() if body else None,
                                 headers={'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req) as r:
            text = r.read().decode()
            return r.status, json.loads(text) if text else {}
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


# 1. el bucket de las tablas
s3().create_dir(LAKEHOUSE_BUCKET)
print(f'S8 | bucket s3://{LAKEHOUSE_BUCKET}/ listo')

# 2. bootstrap: la primera vez que arranca, Lakekeeper pide aceptar los términos
code, _ = call('POST', f'{MANAGEMENT}/bootstrap', {'accept-terms-of-use': True})
print('S8 | catálogo de tablas inicializado' if code < 300 else 'S8 | catálogo de tablas ya estaba inicializado')

# 3. el warehouse de Iceberg: un nombre lógico que apunta a un bucket (no es el data warehouse de Postgres)
code, existing = call('GET', f'{MANAGEMENT}/warehouse')
names = [w['name'] for w in existing.get('warehouses', [])] if isinstance(existing, dict) else []
if WAREHOUSE_NAME in names:
    print(f'S8 | warehouse «{WAREHOUSE_NAME}» ya existe en el catálogo')
else:
    body = {
        'warehouse-name': WAREHOUSE_NAME,
        'storage-profile': {                     # DÓNDE están los archivos
            'type': 's3',
            'bucket': LAKEHOUSE_BUCKET,
            'endpoint': S3_ENDPOINT,              # http://storage:9000: dirección DENTRO de la red de Compose
            'region': REGION,
            'path-style-access': True,            # http://storage:9000/lakehouse/... (no lakehouse.storage)
            'flavor': 's3-compat',                # no es AWS: es un S3 compatible (RustFS)
            'sts-enabled': False,                 # STS: credenciales temporales que el catálogo daría a cada lector; aquí, no
        },
        'delete-profile': {'type': 'hard'},     # al borrar una tabla, se borra ya (sin papelera de 7 días)
        'storage-credential': {                  # CON QUÉ credenciales los lee y escribe
            'type': 's3', 'credential-type': 'access-key',
            'aws-access-key-id': S3_KEY, 'aws-secret-access-key': S3_SECRET,
        },
    }
    code, resp = call('POST', f'{MANAGEMENT}/warehouse', body)
    if code >= 300:
        raise SystemExit(f'S8 | ✗ no se pudo crear el warehouse: {code} {resp}')
    print(f'S8 | warehouse «{WAREHOUSE_NAME}» creado → s3://{LAKEHOUSE_BUCKET}/')
