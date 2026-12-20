"""Ejecuta los controles e informa id, esperado, obtenido y estado. Sale con 1 si alguno falla.

Uso, desde final-project/:  uv run python -m checks.run [--layer bronze|silver|gold|ai] [--questions] [--lake lake]
"""
import argparse
import importlib
import re
import sys
from decimal import Decimal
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


def prepare_ai(con: duckdb.DuckDBPyConnection, lake: Path) -> None:
    con.execute('INSTALL delta; LOAD delta')
    for name in ('ai_fragments', 'fct_tax_collection', 'dim_canton', 'dim_tax'):
        delta_table(con, name, lake / 'gold' / name)


PREPARE = {'bronze': prepare_bronze, 'silver': prepare_silver, 'gold': prepare_gold, 'ai': prepare_ai}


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


def run_questions(lake: Path) -> bool:
    """Imprime la respuesta de cada pregunta y comprueba que traiga las filas esperadas."""
    con = duckdb.connect()
    con.execute('INSTALL delta; LOAD delta')
    gold_file = str(lake / 'gold.duckdb').replace("'", "''")  # ATTACH no admite parámetros
    con.execute(f"ATTACH '{gold_file}' AS gold_file (READ_ONLY)")
    delta_table(con, 'silver', lake / 'silver/collection')
    results = []
    for question_id, title, expected, query in BLOCK.findall((ROOT / 'checks/questions.sql').read_text('utf-8')):
        answer = con.execute(query)
        header = [column[0] for column in answer.description]
        rows = [[f'{v:,}' if isinstance(v, (int, float, Decimal)) else str(v) for v in row] for row in answer.fetchall()]
        widths = [max(len(value) for value in column) for column in zip(header, *rows)]
        print(f'\n{question_id} · {title}')
        for row in [header, *rows]:
            print('  ' + '  '.join(value.ljust(width) for value, width in zip(row, widths)))
        results.append(report(question_id, 'filas devueltas', expected, str(len(rows)), str(len(rows)) == expected))
    print(f'\n{sum(results)} de {len(results)} preguntas respondidas')
    return bool(results) and all(results)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument('--layer', choices=list(PREPARE), help='sin indicarlo, todas las capas')
    parser.add_argument('--questions', action='store_true')
    parser.add_argument('--lake', type=Path, default=ROOT / 'lake')
    args = parser.parse_args()
    if args.questions:
        sys.exit(0 if run_questions(args.lake) else 1)
    passed = [run_layer(layer, args.lake) for layer in ([args.layer] if args.layer else PREPARE)]
    sys.exit(0 if all(passed) else 1)


if __name__ == '__main__':
    main()
