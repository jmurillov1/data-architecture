"""Utilidades comunes para escribir las capas en Delta sin repetir trabajo.

Cada capa guarda una huella de sus entradas. Si no cambió, no se escribe y no nace una versión nueva.
"""
import hashlib
from pathlib import Path

import duckdb
from deltalake import write_deltalake


def connect() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.execute('INSTALL delta; LOAD delta')
    return con


def exists(path: Path) -> bool:
    return (path / '_delta_log').is_dir()


def fingerprint(*parts: str | bytes) -> str:
    digest = hashlib.sha256()
    for part in parts:
        data = part.encode() if isinstance(part, str) else part
        digest.update(len(data).to_bytes(8, 'big') + data)
    return digest.hexdigest()


def stored(con: duckdb.DuckDBPyConnection, path: Path, column: str, month: int | None = None) -> str | None:
    """Huella guardada en la tabla (o en el mes). column es un nombre fijo del código."""
    if not exists(path):
        return None
    query = f'SELECT DISTINCT {column} FROM delta_scan(?)'
    params: list = [str(path)]
    if month is not None:
        query += ' WHERE month = ?' if column != '_content_sha256' else ' WHERE _month = ?'
        params.append(month)
    found = con.execute(query, params).fetchall()
    return found[0][0] if len(found) == 1 else None


def write_month(con: duckdb.DuckDBPyConnection, path: Path, table: str, month: int) -> None:
    """Reemplaza la partición del mes con el contenido de la tabla temporal."""
    if exists(path):
        write_deltalake(str(path), con.table(table), mode='overwrite', predicate=f'month = {int(month)}')
    else:
        write_deltalake(str(path), con.table(table), partition_by=['month'])
