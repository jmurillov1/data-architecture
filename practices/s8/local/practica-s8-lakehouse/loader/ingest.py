# ============================================================
# loader/ingest.py · la INGESTA: de la fuente a la landing (zona de aterrizaje) del lago
# Qué hace: copia cada archivo del bucket «fuente» a s3://lake/landing/<sistema>/<entrega>/,
# byte por byte: no cambia tipos, no quita duplicados, no filtra. La landing guarda cómo llegó.
# Se puede repetir: copiar dos veces el mismo archivo deja el mismo resultado (idempotente, S5).
# Al final lista lo que aterrizó, carpeta por carpeta.
# Uso (dentro del loader): python ingest.py
# ============================================================
from pyarrow import fs as pafs
from common import s3, SOURCE_BUCKET, LAKE_BUCKET

fs3 = s3()
fs3.create_dir(LAKE_BUCKET)                                       # el bucket del lago, si no existe
infos = fs3.get_file_info(pafs.FileSelector(SOURCE_BUCKET, recursive=True))
files = sorted(i.path for i in infos if i.type == pafs.FileType.File)
if not files:
    raise SystemExit('S8 | ✗ La fuente está vacía. Primero: ./run.sh source')

total = 0
for path in files:                                                # fuente/ventas/2026-09-30/x.parquet
    relative = path.split('/', 1)[1]                              #        ventas/2026-09-30/x.parquet
    fs3.copy_file(path, f'{LAKE_BUCKET}/landing/{relative}')      # copia exacta, dentro del mismo RustFS
    total += fs3.get_file_info(path).size

print(f'S8 | INGESTA: {len(files)} archivos copiados de s3://{SOURCE_BUCKET}/ a s3://{LAKE_BUCKET}/landing/ ({total / 1e6:.0f} MB)')
folders = {}
for path in files:
    folder = path.split('/', 1)[1].rsplit('/', 1)[0]
    folders.setdefault(folder, []).append(path.rsplit('/', 1)[1])
for folder, names in folders.items():
    print(f'S8 |   landing/{folder + "/":<24} ' + ', '.join(names))
