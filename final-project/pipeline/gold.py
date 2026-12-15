"""Capa oro: estrella. Solo lee plata y las tablas de referencia de bronce ya validadas.

Grano de fct_tax_collection: una fila por mes, cantón, impuesto, tipo de contribuyente,
gran contribuyente y sección CIIU.

Las claves salen de los propios datos, así recargar un mes no renumera las dimensiones.
La población es tipo 2: una versión por año de proyección. El resto es tipo 1: se reescribe.
"""
import os
from pathlib import Path

from deltalake import write_deltalake

from pipeline import delta
from pipeline.config import LAKE

DIMENSIONS = ('dim_canton', 'dim_tax', 'dim_taxpayer', 'dim_month')
TABLES = ('fct_tax_collection', *DIMENSIONS)

DIM_CANTON = """
CREATE OR REPLACE TABLE dim_canton AS
WITH cantons AS (
    SELECT DPA_CANTON AS canton_code, DPA_DESCAN AS canton_name, DPA_PROVIN AS province_code,
           DPA_DESPRO AS province_name
    FROM delta_scan(?)
    UNION ALL
    SELECT '0000', 'Sin ubicar', '00', 'Sin ubicar'
), population AS (
    SELECT canton_code, 2025 AS projection_year, CAST(total_2025 AS BIGINT) AS population
    FROM delta_scan(?) WHERE age = 'Total'
    UNION ALL
    SELECT canton_code, 2026, CAST(total_2026 AS BIGINT) FROM delta_scan(?) WHERE age = 'Total'
)
SELECT c.canton_code || '-' || y.projection_year AS canton_sk, c.canton_code, c.canton_name, c.province_code,
       c.province_name, p.population, y.projection_year,
       make_date(y.projection_year, 1, 1) AS valid_from,
       CASE WHEN y.projection_year = 2025 THEN make_date(2025, 12, 31) END AS valid_to,
       y.projection_year = 2026 AS is_current,
       ?::VARCHAR AS _input_sha256
FROM cantons AS c
CROSS JOIN (VALUES (2025), (2026)) AS y(projection_year)
LEFT JOIN population AS p USING (canton_code, projection_year)
"""

DIM_TAX = """
CREATE OR REPLACE TABLE dim_tax AS
SELECT md5(tax_name) AS tax_sk, tax_name, max(tax_group) AS tax_group, max(tax_subgroup) AS tax_subgroup,
       ?::VARCHAR AS _input_sha256
FROM delta_scan(?)
GROUP BY tax_name
"""

DIM_TAXPAYER = """
CREATE OR REPLACE TABLE dim_taxpayer AS
SELECT DISTINCT md5(concat_ws('|', taxpayer_type, large_taxpayer, activity_code)) AS taxpayer_sk,
       taxpayer_type, large_taxpayer, activity_code, ?::VARCHAR AS _input_sha256
FROM delta_scan(?)
"""

DIM_MONTH = """
CREATE OR REPLACE TABLE dim_month AS
SELECT DISTINCT year * 100 + month AS month_sk, year, month,
       ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 'Julio', 'Agosto', 'Septiembre', 'Octubre',
        'Noviembre', 'Diciembre'][month] AS month_name,
       (month + 2) // 3 AS quarter, ?::VARCHAR AS _input_sha256
FROM delta_scan(?)
"""

FACT = """
CREATE OR REPLACE TABLE fact_month AS
SELECT year * 100 + month AS month_sk,
       canton_code || '-' || year AS canton_sk,
       md5(tax_name) AS tax_sk,
       md5(concat_ws('|', taxpayer_type, large_taxpayer, activity_code)) AS taxpayer_sk,
       month,
       CAST(sum(amount) AS DECIMAL(18,4)) AS amount,
       ?::VARCHAR AS _input_sha256
FROM delta_scan(?)
WHERE month = ?
GROUP BY ALL
"""


def build_dimensions(lake: Path = LAKE) -> list[str]:
    """Reescribe las dimensiones cuyas entradas cambiaron. Devuelve sus nombres."""
    lake = Path(lake)
    con = delta.connect()
    silver = str(lake / 'silver/collection')
    dpa, population = lake / 'bronze/dpa_canton', lake / 'bronze/inec_population'
    code = Path(__file__).read_bytes()
    silver_marks = ''.join(sorted(r[0] for r in con.execute(
        'SELECT DISTINCT _input_sha256 FROM delta_scan(?)', [silver]).fetchall()))
    reference_mark = delta.fingerprint(delta.stored(con, dpa, '_content_sha256'),
                                       delta.stored(con, population, '_content_sha256'), code)
    silver_mark = delta.fingerprint(silver_marks, code)
    builds = {
        'dim_canton': (DIM_CANTON, reference_mark, [str(dpa), str(population), str(population), reference_mark]),
        'dim_tax': (DIM_TAX, silver_mark, [silver_mark, silver]),
        'dim_taxpayer': (DIM_TAXPAYER, silver_mark, [silver_mark, silver]),
        'dim_month': (DIM_MONTH, silver_mark, [silver_mark, silver]),
    }
    written = []
    for name, (query, mark, params) in builds.items():
        path = lake / 'gold' / name
        if delta.stored(con, path, '_input_sha256') == mark:
            continue
        con.execute(query, params)
        write_deltalake(str(path), con.table(name), mode='overwrite')
        written.append(name)
    return written


def build_fact(month: int, lake: Path = LAKE) -> bool:
    """Construye un mes de la tabla de hechos. Devuelve False si sus entradas no cambiaron."""
    lake = Path(lake)
    con = delta.connect()
    silver = lake / 'silver/collection'
    path = lake / 'gold/fct_tax_collection'
    silver_mark = delta.stored(con, silver, '_input_sha256', month)
    if silver_mark is None:
        raise ValueError(f'plata no tiene el mes {month}')
    mark = delta.fingerprint(silver_mark, Path(__file__).read_bytes())
    if delta.stored(con, path, '_input_sha256', month) == mark:
        return False
    con.execute(FACT, [mark, str(silver), month])
    delta.write_month(con, path, 'fact_month', month)
    return True


def export(lake: Path = LAKE) -> Path:
    """Copia la estrella vigente a gold.duckdb, para consultas y MCP."""
    lake = Path(lake)
    target = lake / 'gold.duckdb'
    draft = lake / 'gold.duckdb.tmp'
    draft.unlink(missing_ok=True)
    con = delta.connect()
    path = str(draft).replace("'", "''")  # ATTACH no admite parámetros
    con.execute(f"ATTACH '{path}' AS out")
    for name in TABLES:  # nombres fijos del código
        con.execute(f'CREATE TABLE out.{name} AS SELECT * EXCLUDE (_input_sha256) FROM delta_scan(?)',
                    [str(lake / 'gold' / name)])
    con.execute('DETACH out')
    os.replace(draft, target)
    return target
