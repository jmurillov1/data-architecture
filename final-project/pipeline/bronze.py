"""Capa bronce: el archivo tal como llegó, en texto, más columnas de control.

Recargar un mes reemplaza su partición. Si el contenido y el contrato no cambiaron, no se escribe.
"""
import hashlib
from dataclasses import dataclass
from pathlib import Path

import duckdb
from deltalake import DeltaTable, write_deltalake

from pipeline import contracts, sources
from pipeline.config import LAKE


@dataclass
class LoadResult:
    table: str
    received: int
    accepted: int
    rejected: int
    written: bool


def _exists(path: Path) -> bool:
    return (path / '_delta_log').is_dir()


def _fingerprint(con: duckdb.DuckDBPyConnection, table: str, contract_bytes: bytes) -> str:
    """Hash del contenido, sin depender del orden de las filas, más el contrato aplicado."""
    rows_hash = con.execute(
        f"SELECT sha256(coalesce(string_agg(line, chr(10) ORDER BY line), '')) "
        f'FROM (SELECT CAST(to_json(t) AS VARCHAR) AS line FROM {table} AS t)').fetchone()[0]
    return hashlib.sha256(contract_bytes + rows_hash.encode()).hexdigest()


def _stored_fingerprint(con: duckdb.DuckDBPyConnection, path: Path, month: int | None) -> str | None:
    if not _exists(path):
        return None
    con.execute('INSTALL delta; LOAD delta')
    query = 'SELECT DISTINCT _content_sha256 FROM delta_scan(?)'
    params = [str(path)]
    if month is not None:
        query += ' WHERE _month = ?'
        params.append(month)
    found = con.execute(query, params).fetchall()
    return found[0][0] if len(found) == 1 else None


def _split(con: duckdb.DuckDBPyConnection, table: str, contract: dict) -> tuple[int, int]:
    """Crea judged (cada fila con su motivo) y devuelve cuántas cumplen y cuántas no."""
    expression, params = contracts.reason_expression(contract)
    con.execute(f'CREATE OR REPLACE TABLE judged AS SELECT *, {expression} AS _reason FROM {table}', params)
    return con.execute('SELECT count(*) FILTER (WHERE _reason IS NULL), count(_reason) FROM judged').fetchone()


def _save_rejected(con: duckdb.DuckDBPyConnection, lake: Path, source: str, month: int | None, count: int) -> None:
    """Sustituye los rechazos de esta fuente (y mes) por los de la carga actual."""
    path = lake / 'bronze/rejected_rows'
    if _exists(path):
        predicate = f"source = '{source}'" + (f' AND _month = {int(month)}' if month is not None else '')
        DeltaTable(str(path)).delete(predicate)
    if not count:
        return
    con.execute('CREATE OR REPLACE TABLE refused AS SELECT ?::VARCHAR AS source, ?::INTEGER AS _month, '
                'CAST(to_json(t) AS VARCHAR) AS raw_row, t._reason AS reason FROM judged AS t WHERE _reason IS NOT NULL',
                [source, month])
    write_deltalake(str(path), con.table('refused'), mode='append')


def load_month(month: int, source: sources.FileSource | None = None, lake: Path = LAKE) -> LoadResult:
    if month not in range(1, 13):
        raise ValueError(f'mes fuera de rango: {month}')
    source = source or sources.FileSource()
    contract, contract_bytes = contracts.load('sri')
    contracts.check_columns(source.columns(), contract)
    allowed = next(c['values'] for c in contract['columns'] if c['name'] == 'MES')
    lost = source.rows_without_month(allowed)
    if lost:
        raise contracts.ContractError(f'sri: {lost} filas sin un MES admitido; no se pueden asignar a ningún mes')

    con = source.con
    rows = source.read_month(month)
    received = con.execute(f'SELECT count(*) FROM {rows}').fetchone()[0]
    if not received:
        raise contracts.ContractError(f'sri: el mes {month} no trae filas')
    fingerprint = _fingerprint(con, rows, contract_bytes)
    accepted, rejected = _split(con, rows, contract)
    if not accepted:
        raise contracts.ContractError(f'sri: las {received} filas del mes {month} incumplen el contrato')

    path = Path(lake) / 'bronze/sri_collection'
    if _stored_fingerprint(con, path, month) == fingerprint:
        return LoadResult('sri_collection', received, accepted, rejected, written=False)

    # Primero los rechazos: si algo falla a medias, la huella del mes no cambia y se vuelve a cargar.
    _save_rejected(con, Path(lake), 'sri', month, rejected)
    con.execute('CREATE OR REPLACE TABLE accepted AS SELECT * EXCLUDE (_reason), ?::VARCHAR AS _source_file, '
                '?::INTEGER AS _month, current_timestamp AS _loaded_at, ?::VARCHAR AS _content_sha256 '
                'FROM judged WHERE _reason IS NULL', [source.name, month, fingerprint])
    if _exists(path):
        write_deltalake(str(path), con.table('accepted'), mode='overwrite', predicate=f'_month = {int(month)}')
    else:
        write_deltalake(str(path), con.table('accepted'), partition_by=['_month'])
    return LoadResult('sri_collection', received, accepted, rejected, written=True)


def _load_full(con: duckdb.DuckDBPyConnection, lake: Path, source: str, table: str, rows: str,
               source_file: str) -> LoadResult:
    contract, contract_bytes = contracts.load(source)
    contracts.check_columns([r[0] for r in con.execute(f'DESCRIBE {rows}').fetchall()], contract)
    received = con.execute(f'SELECT count(*) FROM {rows}').fetchone()[0]
    fingerprint = _fingerprint(con, rows, contract_bytes)
    accepted, rejected = _split(con, rows, contract)
    if not accepted:
        raise contracts.ContractError(f'{source}: ninguna fila cumple el contrato')

    path = lake / 'bronze' / table
    if _stored_fingerprint(con, path, None) == fingerprint:
        return LoadResult(table, received, accepted, rejected, written=False)
    _save_rejected(con, lake, source, None, rejected)
    con.execute('CREATE OR REPLACE TABLE accepted AS SELECT * EXCLUDE (_reason), ?::VARCHAR AS _source_file, '
                'current_timestamp AS _loaded_at, ?::VARCHAR AS _content_sha256 FROM judged WHERE _reason IS NULL',
                [source_file, fingerprint])
    write_deltalake(str(path), con.table('accepted'), mode='overwrite')
    return LoadResult(table, received, accepted, rejected, written=True)


def load_reference(lake: Path = LAKE) -> list[LoadResult]:
    """DPA y población: carga completa."""
    con = duckdb.connect()
    return [
        _load_full(con, Path(lake), 'dpa', 'dpa_canton', sources.read_dpa(con), sources.DPA_FILE.name),
        _load_full(con, Path(lake), 'population', 'inec_population', sources.read_population(con),
                   sources.POPULATION_FILE.name),
    ]
