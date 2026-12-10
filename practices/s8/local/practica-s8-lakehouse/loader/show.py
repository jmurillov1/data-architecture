# ============================================================
# loader/show.py · MIRAR por dentro lo que dejó cada paso (solo lee, salvo forget y register)
# Comandos:
#   source                 la fuente simulada: bucket «fuente», carpeta por carpeta
#   lake                   el data lake: bucket «lake» (landing/ y curated/)
#   table <capa.tabla>     una tabla Iceberg por dentro: sus objetos data/ y metadata/ y el resumen
#                          del metadata.json al que apunta el catálogo de tablas
#   time-travel            silver.stg_sucursales en cada snapshot, y la misma sucursal en la SCD 2 de gold
#   forget <capa.tabla>    borra SOLO la entrada del catálogo de tablas: los archivos quedan en el bucket
#   register <capa.tabla>  vuelve a registrar la carpeta con su último metadata.json
#   sql "<consulta>"       una consulta DuckDB con el catálogo de tablas conectado como «lh»
#   final                  la tabla final: qué cuesta y qué responde cada decisión, con las cifras de hoy
# Uso (dentro del loader): python show.py <comando> [argumento]
# ============================================================
import sys
import gzip
import json
from datetime import datetime, timezone
from pyarrow import fs as pafs
from common import (s3, duck, duck_catalog, catalog, money, thousands,
                    SOURCE_BUCKET, LAKE_BUCKET, LAKEHOUSE_BUCKET, WAREHOUSE_URL)


def size(n):
    """Tamaño aproximado: los metadatos cambian unos bytes en cada ejecución."""
    return f'{n / 1e6:7.1f} MB' if n >= 1e6 else f'≈ {max(1, round(n / 1e3)):>3} KB'


def listing(prefix):
    """Todos los objetos bajo un prefijo, como (ruta, bytes)."""
    infos = s3().get_file_info(pafs.FileSelector(prefix, recursive=True, allow_not_found=True))
    return sorted((i.path, i.size) for i in infos if i.type == pafs.FileType.File)


def show_tree(bucket, title):
    objs = listing(bucket)
    if not objs:
        print(f's3://{bucket}/ está vacío.')
        return
    print(f's3://{bucket}/  ({title})')
    folders = {}
    for path, n in objs:
        folder, name = path.rsplit('/', 1)
        folders.setdefault(folder, []).append((name, n))
    parts = [f for f in folders if '/event_date=' in f]
    for folder in sorted(folders):
        if folder in parts and folder not in (parts[0], parts[1], parts[-1]):
            if folder == parts[2]:
                print(f'  … y {len(parts) - 3} carpetas event_date= más')
            continue
        print(f'  {folder.split("/", 1)[1]}/')
        for name, n in folders[folder]:
            print(f'      {name:<34} {size(n)}')
    print(f'{len(objs)} archivos, {sum(n for _, n in objs) / 1e6:.0f} MB · formatos: '
          + ', '.join(sorted({p.rsplit(".", 1)[1] for p, _ in objs})))


def read_metadata(path):
    """Lee un metadata.json (Lakekeeper lo guarda comprimido: .gz.metadata.json)."""
    with s3().open_input_stream(path.replace('s3://', '')) as f:
        raw = f.read()
    return json.loads(gzip.decompress(raw) if path.endswith('.gz.metadata.json') else raw)


def show_table(ident):
    table = catalog().load_table(ident)
    ns, name = ident.split('.')
    loc = table.metadata_location            # lo único que guarda el catálogo de tablas para esta tabla
    print(f'Tabla {ident} · el catálogo de tablas apunta a:\n  {loc}\n')
    for sub in ('data', 'metadata'):
        objs = listing(f'{LAKEHOUSE_BUCKET}/{ns}/{name}/{sub}')
        print(f's3://{LAKEHOUSE_BUCKET}/{ns}/{name}/{sub}/   ({len(objs)} archivos)')
        for path, n in objs:
            mark = '   ← actual' if 's3://' + path == loc else ''
            print(f'    {path.rsplit("/", 1)[1]:<72} {size(n)}{mark}')
        print()
    md = read_metadata(loc)
    schema = next(s for s in md['schemas'] if s['schema-id'] == md['current-schema-id'])
    print('Resumen del metadata.json actual:')
    print(f"  format-version      {md['format-version']}")
    print(f"  location            {md['location']}")
    print('  columnas            ' + ', '.join(f"{f['name']} ({f['type']})" for f in schema['fields']))
    print(f"  current-snapshot-id {md.get('current-snapshot-id')}")
    print('  snapshots:')
    for s in sorted(md.get('snapshots', []), key=lambda s: s.get('sequence-number', 0)):
        ts = datetime.fromtimestamp(s['timestamp-ms'] / 1000, tz=timezone.utc).strftime('%Y-%m-%d %H:%M:%S UTC')
        sm = s['summary']
        print(f"    {s['snapshot-id']}  {ts}  {sm['operation']:<9} filas agregadas {sm.get('added-records', '0'):>5}"
              f" · archivos de datos {sm.get('total-data-files', '?')} · de borrado {sm.get('total-delete-files', '0')}")


def time_travel():
    con = duck_catalog()
    snaps = con.execute("""select sequence_number, snapshot_id from iceberg_snapshots(lh.silver.stg_sucursales)
                           order by sequence_number""").fetchall()
    labels = ['carga 30 jun', 'carga 3 jul']
    print('Snapshots de silver.stg_sucursales (iceberg_snapshots):')
    for (seq, sid), label in zip(snaps, labels):
        print(f'  versión {seq} · snapshot {sid} · {label}')
    print('\nTime travel: ¿qué decía la TABLA sobre la sucursal 3 en cada versión?')
    for (seq, sid), label in zip(snaps, labels):
        region = con.execute(f"""select region from lh.silver.stg_sucursales at (version => {sid})
                                 where sucursal_id = 3""").fetchall()[0][0]
        print(f'  ... at (version => {sid})   «{label}»: {region}')
    now = con.execute('select region from lh.silver.stg_sucursales where sucursal_id = 3').fetchall()[0][0]
    print(f'  sin AT (versión actual): {now}')
    print('\nSCD 2: ¿qué era VERDAD en el negocio? gold.dim_sucursal, una fila por versión del negocio:')
    for r in con.execute("""select sucursal_sk, sucursal, region, vigente_desde, vigente_hasta
                            from lh.gold.dim_sucursal where sucursal_id = 3 order by sucursal_sk""").fetchall():
        print(f'  sucursal_sk {r[0]} · {r[1]} · {r[2]:<6} · vigente del {r[3]} al {r[4]}')
    jun = con.execute("""select d.region, sum(f.importe) from lh.gold.fct_ventas f join lh.gold.dim_sucursal d using (sucursal_sk)
                         where d.sucursal_id = 3 and f.fecha between date '2026-06-01' and date '2026-06-30' group by 1""").fetchall()
    print(f'  las ventas de junio de 2026 de Santo Domingo van con: {jun[0][0]} ({money(jun[0][1])})')


def forget(ident):
    cat = catalog()
    loc = cat.load_table(ident).metadata_location
    cat.drop_table(ident)            # sin purge: borra la ENTRADA del catálogo de tablas, no los archivos
    ns, name = ident.split('.')
    print(f'Se borró la entrada «{ident}» del catálogo de tablas. Apuntaba a: {loc}')
    print(f'¿Sigue la tabla en el catálogo? {cat.table_exists(ident)}')
    objs = listing(f'{LAKEHOUSE_BUCKET}/{ns}/{name}')
    print(f'¿Siguen los archivos en s3://{LAKEHOUSE_BUCKET}/{ns}/{name}/? Sí: {len(objs)} archivos')
    con = duck_catalog()
    try:
        con.execute(f'select count(*) from lh.{ident}').fetchall()
    except Exception as e:
        print(f'select count(*) from lh.{ident} → ERROR: {str(e).splitlines()[0][:80]}')
    n = con.execute(f"select count(*) from read_parquet('s3://{LAKEHOUSE_BUCKET}/{ns}/{name}/data/*.parquet')").fetchall()[0][0]
    print(f'Leyendo los Parquet de la carpeta a mano: {thousands(n)} filas, pero sin nombre, sin snapshots '
          'y sin saber qué archivos valen: la tabla volvió a ser una carpeta.')
    print(f'Para devolverla al catálogo: ./run.sh register {ident}')


def register(ident):
    cat = catalog()
    ns, name = ident.split('.')
    metas = [p for p, _ in listing(f'{LAKEHOUSE_BUCKET}/{ns}/{name}/metadata') if p.endswith('metadata.json')]
    last = 's3://' + max(metas, key=lambda p: int(p.rsplit('/', 1)[1].split('-', 1)[0]))
    cat.register_table(ident, last)  # el catálogo vuelve a apuntar al último metadata.json
    n = duck_catalog().execute(f'select count(*) from lh.{ident}').fetchall()[0][0]
    print(f'Se registró {ident} → {last}\nselect count(*) from lh.{ident}: {thousands(n)} filas. Volvió a ser una tabla.')


def final():
    con = duck_catalog()
    single = f's3://{LAKE_BUCKET}/landing/delivery/2026-12-01/eventos.parquet'
    day30 = f's3://{LAKE_BUCKET}/curated/delivery/events/event_date=2026-11-30/*.parquet'

    def mb(pattern, cols=None):
        where = '' if not cols else 'where path_in_schema in (' + ','.join(f"'{c}'" for c in cols) + ')'
        return con.execute(f"select sum(total_compressed_size)/1e6 from parquet_metadata('{pattern}') {where}").fetchall()[0][0]

    b_rows, b_ids, b_tot = con.execute('select count(*), count(distinct factura_id), sum(cast(total as decimal(12,2))) from lh.bronze.facturas').fetchall()[0]
    s_rows, s_tot = con.execute('select count(*), sum(total) from lh.silver.stg_facturas').fetchall()[0]
    gold25 = con.execute('select sum(importe) from lh.gold.fct_ventas where year(fecha) = 2025').fetchall()[0][0]
    con.execute('install postgres_scanner; load postgres_scanner')
    con.execute(f"attach '{WAREHOUSE_URL}' as wh (type postgres, read_only)")
    wh25 = con.execute('select sum(importe) from wh.marts.fct_ventas where year(fecha) = 2025').fetchall()[0][0]
    rows = [
        ('Partición por día + 2 columnas', f'{mb(single):.0f} MB por consulta (select *)',
         f'{mb(day30, ["event_ts", "amount"]):.2f}'.replace('.', ',') + ' MB por consulta'),
        ('Capas con contrato', f'bronze {money(b_tot)}, {b_rows - b_ids} duplicadas', f'silver {money(s_tot)}, factura_id único'),
        ('Time travel', '«¿qué decía la tabla?»: Sierra, luego Costa', 'caduca al expirar snapshots'),
        ('Estrella con SCD 2', '«¿qué era verdad en el negocio?»', 'junio con Sierra; se conserva'),
        ('Lakehouse y almacén', f'gold.fct_ventas 2025: {money(gold25)}', f'marts.fct_ventas 2025: {money(wh25)}'),
    ]
    print(f"{'Decisión':<32} {'Sin ella / qué responde':<46} Con ella / qué cuesta")
    for a, b, c in rows:
        print(f'{a:<32} {b:<46} {c}')


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'lake'
    arg = sys.argv[2] if len(sys.argv) > 2 else 'bronze.facturas'
    if cmd == 'source':
        show_tree(SOURCE_BUCKET, 'la fuente simulada: lo que exporta cada sistema')
    elif cmd == 'lake':
        show_tree(LAKE_BUCKET, 'el data lake: archivos; nadie declaró un esquema')
    elif cmd == 'table':
        show_table(arg)
    elif cmd == 'time-travel':
        time_travel()
    elif cmd == 'forget':
        forget(arg)
    elif cmd == 'register':
        register(arg)
    elif cmd == 'sql':
        try:
            con = duck_catalog()          # con el catálogo de tablas, si ya existe (paso 11)…
        except Exception:
            con = duck()                  # …si no, solo con el almacenamiento S3 (pasos 8 a 10)
        try:
            print(con.sql(arg).df().to_string(index=False))
        except Exception as e:            # un error de SQL se muestra como mensaje, sin traza de Python
            print('ERROR · ' + str(e).splitlines()[0])
    elif cmd == 'final':
        final()
    else:
        print(__doc__ or 'Comandos: source, lake, table, time-travel, forget, register, sql, final')
