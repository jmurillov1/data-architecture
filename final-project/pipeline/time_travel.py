"""Versión anterior en Delta, con una corrección SIMULADA de marzo.

El SRI no publicó esta corrección: se fabrica subiendo un 10 % el IVA de Cuenca de marzo.
Sirve para demostrar que un mes se reprocesa solo y que la versión anterior se puede consultar.

Uso, desde final-project/:  uv run python -m pipeline.time_travel [--lake lake]
"""
import argparse
import gzip
from pathlib import Path

import duckdb
from deltalake import DeltaTable

from pipeline import bronze, delta, gold, silver, sources
from pipeline.config import LAKE, ROOT, SRI_FILE

MONTH = 3
CORRECTION = ROOT / 'data/simulated/sri_2025_03_correction.csv.gz'


def make_correction(target: Path = CORRECTION) -> None:
    """Genera el archivo simulado: marzo completo, con el IVA de Cuenca multiplicado por 1,10."""
    with gzip.open(SRI_FILE, 'rt', encoding='latin-1', newline='') as source:
        header = next(source)
        columns = header.rstrip('\r\n').split('|')
        month, canton, group, value = (columns.index(c) for c in ('MES', 'CANTON', 'GRUPO_IMPUESTO', 'VALOR_RECAUDADO'))
        lines = [header]
        for line in source:
            fields = line.rstrip('\r\n').split('|')
            if not fields[month].startswith(f'{MONTH:02d} '):
                continue
            if fields[canton] == 'CUENCA' and fields[group] == 'IMPUESTO AL VALOR AGREGADO':
                number = duckdb.execute("SELECT CAST(CAST(replace(?, ',', '.') AS DECIMAL(18,4)) * 1.10 "
                                        'AS DECIMAL(18,4))', [fields[value]]).fetchone()[0]
                fields[value] = str(number).replace('.', ',')
                line = '|'.join(fields) + line[len(line.rstrip('\r\n')):]
            lines.append(line)
    target.parent.mkdir(parents=True, exist_ok=True)
    with open(target, 'wb') as raw, gzip.GzipFile(filename='', mode='wb', fileobj=raw, mtime=0) as out:
        out.write(''.join(lines).encode('latin-1'))


def _reload_march(source: sources.FileSource, lake: Path) -> None:
    bronze.load_month(MONTH, source, lake)
    silver.build(MONTH, lake)
    gold.build_dimensions(lake)
    gold.build_fact(MONTH, lake)


def demonstrate(lake: Path = LAKE) -> dict:
    """Carga la corrección y vuelve al original. Devuelve las versiones de antes y después."""
    lake = Path(lake)
    fact = str(lake / 'gold/fct_tax_collection')
    if not CORRECTION.exists():
        make_correction()
    before = DeltaTable(fact).version()
    _reload_march(sources.FileSource(CORRECTION), lake)
    after = DeltaTable(fact).version()
    _reload_march(sources.FileSource(), lake)
    gold.export(lake)
    return {'before': before, 'after': after}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--lake', type=Path, default=LAKE)
    lake = parser.parse_args().lake
    versions = demonstrate(lake)
    con = delta.connect()
    fact = str(lake / 'gold/fct_tax_collection')
    print('CORRECCIÓN SIMULADA de marzo (IVA de Cuenca +10 %)')
    for label, version in (('antes', versions['before']), ('corregida', versions['after'])):
        total = con.execute('SELECT sum(amount) FROM delta_scan(?, version=?) WHERE month = ?',
                            [fact, version, MONTH]).fetchone()[0]
        print(f'  versión {version} ({label}): marzo = {total:,.2f}')
    total = con.execute('SELECT sum(amount) FROM delta_scan(?) WHERE month = ?', [fact, MONTH]).fetchone()[0]
    print(f'  versión vigente, ya con el original: marzo = {total:,.2f}')


if __name__ == '__main__':
    main()
