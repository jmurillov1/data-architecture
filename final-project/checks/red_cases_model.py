"""Provoca el caso que rompe cada control de plata y oro: todos deben salir en FALLA.

Los daños se hacen sobre tablas en memoria o sobre una copia temporal del lago.
Requiere haber ejecutado el pipeline. Uso, desde final-project/:  uv run python -m checks.red_cases_model
"""
import shutil
import sys
import tempfile
from pathlib import Path
from unittest import mock

from deltalake import DeltaTable

from checks import gold as gold_checks
from checks import run
from pipeline import gold, silver, time_travel
from pipeline.config import LAKE

SQL_CASES = [
    ('silver', 'M1', 'plata pierde diciembre', 'DELETE FROM silver WHERE month = 12'),
    ('gold', 'M2', 'un join pierde los hechos de diciembre', 'DELETE FROM fct_tax_collection WHERE month = 12'),
    ('gold', 'M3', 'las dos versiones quedan vigentes', 'UPDATE dim_canton SET is_current = true'),
    ('gold', 'M4', 'se duplica una fila de hechos',
     'INSERT INTO fct_tax_collection SELECT * FROM fct_tax_collection LIMIT 1'),
    ('gold', 'M6', 'falta un cantón en la dimensión', "DELETE FROM dim_canton WHERE canton_code = '0101'"),
    ('gold', 'M7', 'gold.duckdb queda atrasado respecto de Delta',
     'DELETE FROM fct_tax_collection WHERE month = 4'),
    ('gold', 'M9', 'la población suma también la fila Total', 'UPDATE dim_canton SET population = population * 2'),
]


def query_of(layer: str, check_id: str) -> tuple[str, str]:
    blocks = run.BLOCK.findall((run.ROOT / f'checks/{layer}.sql').read_text('utf-8'))
    return next((expected, query) for found, _, expected, query in blocks if found == check_id)


def sql_case(layer: str, check_id: str, cause: str, damage: str, lake: Path = LAKE) -> bool:
    print(f'\nSe provoca: {cause}')
    con = run.duckdb.connect()
    run.PREPARE[layer](con, lake)
    if damage:
        con.execute(damage)
    expected, query = query_of(layer, check_id)
    obtained = str(con.execute(query).fetchone()[0])
    return not run.report(check_id, cause, expected, obtained, obtained == expected)


def without_quito_alias() -> bool:
    """M5: reconstruye en una copia del lago sin el alias de QUITO."""
    with tempfile.TemporaryDirectory() as tmp:
        lake = Path(tmp) / 'lake'
        shutil.copytree(LAKE, lake)
        aliases = Path(tmp) / 'canton_aliases.csv'
        rows = silver.ALIASES.read_text('utf-8').splitlines(keepends=True)
        aliases.write_text(''.join(r for r in rows if not r.startswith('QUITO,')), encoding='utf-8')
        with mock.patch.object(silver, 'ALIASES', aliases):
            for month in range(1, 13):
                silver.build(month, lake)
        gold.build_dimensions(lake)
        for month in range(1, 13):
            gold.build_fact(month, lake)
        gold.export(lake)
        return sql_case('gold', 'M5', 'falta el alias de QUITO', '', lake)


def wrong_correction() -> bool:
    """M8: una corrección que además toca abril."""
    def demonstrate(lake: Path) -> dict:
        path = str(lake / 'gold/fct_tax_collection')
        before = DeltaTable(path).version()
        DeltaTable(path).delete('month IN (3, 4)')
        return {'before': before, 'after': DeltaTable(path).version()}

    print('\nSe provoca: la corrección cambia marzo y abril y no restaura el original')
    with mock.patch.object(time_travel, 'demonstrate', demonstrate):
        expected, obtained = gold_checks.check_previous_version()
    return not run.report('M8', 'entre las dos versiones solo cambia marzo', expected, obtained, expected == obtained)


def main() -> None:
    results = [sql_case(*case) for case in SQL_CASES] + [without_quito_alias(), wrong_correction()]
    ok = all(results)
    print('\nTodos los controles se pusieron en rojo' if ok else '\nHAY UN CONTROL QUE NO PUEDE FALLAR')
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
