"""Ejecuta los controles e informa id, esperado, obtenido y estado. Sale con 1 si alguno falla.

Uso, desde final-project/:  uv run python -m checks.run --layer bronze [--lake lake]
"""
import argparse
import importlib
import re
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[1]
BLOCK = re.compile(r'-- id: (\S+)\n-- title: ([^\n]+)\n-- expected: (\S+)\n(.*?);', re.S)


def prepare_bronze(con: duckdb.DuckDBPyConnection, lake: Path) -> None:
    con.execute('INSTALL delta; LOAD delta')
    con.execute("CREATE TABLE source_sri AS SELECT MES FROM read_csv(?, delim='|', header=true, "
                "encoding='latin-1', all_varchar=true)", [str(ROOT / 'data/backup/sri_2025.csv.gz')])
    con.execute('CREATE TABLE bronze_sri AS SELECT _month FROM delta_scan(?)', [str(lake / 'bronze/sri_collection')])
    rejected = lake / 'bronze/rejected_rows'
    if rejected.exists():
        con.execute('CREATE TABLE rejected AS SELECT _month FROM delta_scan(?)', [str(rejected)])
    else:
        con.execute('CREATE TABLE rejected (_month INTEGER)')


def delta_table(con: duckdb.DuckDBPyConnection, name: str, path: Path) -> None:
    con.execute(f'CREATE TABLE {name} AS SELECT * FROM delta_scan(?)', [str(path)])


def prepare_silver(con: duckdb.DuckDBPyConnection, lake: Path) -> None:
    con.execute('INSTALL delta; LOAD delta')
    con.execute('CREATE TABLE bronze_sri AS SELECT _month FROM delta_scan(?)', [str(lake / 'bronze/sri_collection')])
    delta_table(con, 'silver', lake / 'silver/collection')


def prepare_gold(con: duckdb.DuckDBPyConnection, lake: Path) -> None:
    con.execute('INSTALL delta; LOAD delta')
    delta_table(con, 'silver', lake / 'silver/collection')
    for name in ('fct_tax_collection', 'dim_canton', 'dim_tax', 'dim_taxpayer', 'dim_month'):
        delta_table(con, name, lake / 'gold' / name)
    gold_file = str(lake / 'gold.duckdb').replace("'", "''")  # ATTACH no admite parámetros
    con.execute(f"ATTACH '{gold_file}' AS gold_file (READ_ONLY)")
    con.execute('CREATE TABLE source_population AS SELECT * FROM read_csv(?, header=true, all_varchar=true)',
                [str(ROOT / 'data/backup/inec_population.csv.gz')])


PREPARE = {'bronze': prepare_bronze, 'silver': prepare_silver, 'gold': prepare_gold}


def report(check_id: str, title: str, expected, obtained, passed: bool) -> bool:
    print(f"{'OK   ' if passed else 'FALLA'} {check_id}  {title}\n      esperado: {expected}  obtenido: {obtained}")
    return passed


def reason(error: Exception) -> str:
    return f'{type(error).__name__}: {str(error).strip().splitlines()[0]}'


def run_layer(layer: str, lake: Path) -> bool:
    results = []
    con = duckdb.connect()
    queries = BLOCK.findall((ROOT / f'checks/{layer}.sql').read_text(encoding='utf-8'))
    try:
        PREPARE[layer](con, lake)
        setup_error = None
    except Exception as error:  # sin las tablas, el control no puede pasar
        setup_error = reason(error)
    for check_id, title, expected, query in queries:
        if setup_error:
            results.append(report(check_id, title, expected, setup_error, False))
            continue
        try:
            obtained = str(con.execute(query).fetchone()[0])
        except Exception as error:
            obtained = reason(error)
        results.append(report(check_id, title, expected, obtained, obtained == expected))
    for check_id, title, check in importlib.import_module(f'checks.{layer}').CHECKS:
        try:
            expected, obtained = check()
            passed = expected == obtained
        except Exception as error:
            expected, obtained, passed = 'la carga se ejecuta', reason(error), False
        results.append(report(check_id, title, expected, obtained, passed))
    print(f'\n{sum(results)} de {len(results)} controles en verde')
    return bool(results) and all(results)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--layer', choices=sorted(PREPARE), default='bronze')
    parser.add_argument('--lake', type=Path, default=ROOT / 'lake')
    args = parser.parse_args()
    sys.exit(0 if run_layer(args.layer, args.lake) else 1)


if __name__ == '__main__':
    main()
