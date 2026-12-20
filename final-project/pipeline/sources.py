"""Lectura de las fuentes. Todo llega como texto, tal como está en el origen.

La lectura desde Postgres se añade en el módulo orchestration con los mismos métodos que FileSource.
"""
from pathlib import Path

import duckdb
import openpyxl

from pipeline import contracts
from pipeline.config import DPA_FILE, POPULATION_FILE, SRI_FILE


class FileSource:
    """CSV del SRI (separador |, latin-1). Se lee una vez y sirve los meses que se pidan."""

    def __init__(self, path: Path = SRI_FILE):
        self.path = Path(path)
        self.name = self.path.name
        self.con = duckdb.connect()
        self._loaded = False

    def _load(self) -> None:
        if not self._loaded:
            self.con.execute("CREATE TABLE raw AS SELECT * FROM read_csv(?, delim='|', header=true, "
                             "encoding='latin-1', all_varchar=true)", [str(self.path)])
            self._loaded = True

    def columns(self) -> list[str]:
        self._load()
        return [row[0] for row in self.con.execute('DESCRIBE raw').fetchall()]

    def rows_without_month(self, allowed: list[str]) -> int:
        self._load()
        return self.con.execute('SELECT count(*) FROM raw WHERE MES IS NULL OR NOT list_contains(?, MES)',
                                [allowed]).fetchone()[0]

    def read_month(self, month: int) -> str:
        """Deja el mes en la tabla temporal month_rows de self.con y devuelve su nombre."""
        self._load()
        self.con.execute("CREATE OR REPLACE TABLE month_rows AS SELECT * FROM raw WHERE split_part(MES, ' ', 1) = ?",
                         [f'{month:02d}'])
        return 'month_rows'


def read_dpa(con: duckdb.DuckDBPyConnection, path: Path = DPA_FILE) -> str:
    """Hoja CANTONES: las cuatro columnas que siguen a la fila de encabezado."""
    contract, _ = contracts.load('dpa')
    names = [c['name'] for c in contract['columns']]
    sheet = openpyxl.load_workbook(path, read_only=True)[contract['format']['sheet']]
    start, rows = None, []
    for row in sheet.iter_rows(values_only=True):
        cells = [str(v).strip() if v is not None and str(v).strip() else None for v in row]
        if start is None:
            if names[0] in cells:
                start = cells.index(names[0])
                contracts.check_columns([c for c in cells if c], contract)
            continue
        record = cells[start:start + len(names)]
        if any(record):
            rows.append(record)
    if start is None:
        raise contracts.ContractError(f'dpa: no se encontró el encabezado {names[0]}')
    con.execute('CREATE OR REPLACE TABLE dpa_rows (' + ', '.join(f'{contracts.quote(n)} VARCHAR' for n in names) + ')')
    con.executemany('INSERT INTO dpa_rows VALUES (?, ?, ?, ?)', rows)
    return 'dpa_rows'


def read_population(con: duckdb.DuckDBPyConnection, path: Path = POPULATION_FILE) -> str:
    con.execute('CREATE OR REPLACE TABLE population_rows AS SELECT * FROM read_csv(?, header=true, all_varchar=true)',
                [str(path)])
    return 'population_rows'
