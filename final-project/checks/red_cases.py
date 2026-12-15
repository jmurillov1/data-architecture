"""Provoca el caso que rompe cada control de bronce: todos deben salir en FALLA.

Trabaja sobre una copia temporal del lago y desactiva reglas solo en memoria; no cambia nada en disco.
Requiere haber cargado el lago. Uso, desde final-project/:  uv run python -m checks.red_cases
"""
import shutil
import sys
import tempfile
from pathlib import Path
from unittest import mock

from deltalake import DeltaTable

from checks import bronze as checks
from checks import run
from pipeline import bronze, contracts
from pipeline.config import LAKE


def missing_month() -> bool:
    """I1 e I2 con un mes borrado en una copia del lago."""
    with tempfile.TemporaryDirectory() as tmp:
        lake = Path(tmp) / 'lake'
        shutil.copytree(LAKE, lake)
        DeltaTable(str(lake / 'bronze/sri_collection')).delete('_month = 12')
        con = run.duckdb.connect()
        run.prepare_bronze(con, lake)
        went_red = True
        for check_id, title, expected, query in run.BLOCK.findall((run.ROOT / 'checks/bronze.sql').read_text('utf-8')):
            obtained = str(con.execute(query).fetchone()[0])
            went_red &= not run.report(check_id, title, expected, obtained, obtained == expected)
    return went_red


def broken(check_id: str, cause: str, check, target, name: str, replacement) -> bool:
    print(f'\nSe provoca: {cause}')
    with mock.patch.object(target, name, replacement):
        try:
            expected, obtained = check()
            passed = expected == obtained
        except Exception as error:
            expected, obtained, passed = 'el control se ejecuta', run.reason(error), False
    return not run.report(check_id, cause, expected, obtained, passed)


def main() -> None:
    print('Se provoca: falta un mes en bronce')
    results = [
        missing_month(),
        broken('I3', 'sin comparación de huella', checks.check_second_load,
               bronze, '_stored_fingerprint', lambda *args: None),
        broken('I4', 'sin reglas de contrato por fila', checks.check_rejected_row,
               contracts, 'reason_expression', lambda contract: ('NULL::VARCHAR', [])),
        broken('I5', 'sin revisión de columnas', checks.check_extra_column,
               contracts, 'check_columns', lambda *args: None),
    ]
    ok = all(results)
    print('\nTodos los controles se pusieron en rojo' if ok else '\nHAY UN CONTROL QUE NO PUEDE FALLAR')
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main()
