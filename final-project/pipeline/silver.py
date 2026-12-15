"""Capa plata: tipos correctos y cantón conciliado con el DPA. Solo lee bronce.

La provincia del SRI solo desempata los nombres de cantón repetidos (BOLÍVAR y OLMEDO).
Lo que no se puede ubicar queda con canton_code 0000.
"""
from pathlib import Path

from pipeline import delta
from pipeline.config import LAKE, ROOT

ALIASES = ROOT / 'seeds/canton_aliases.csv'
UNKNOWN = '0000'

CANTON_MAP = """
CREATE OR REPLACE TABLE canton_map AS
WITH names AS (
    SELECT norm(DPA_DESCAN) AS name, norm(DPA_DESPRO) AS province, DPA_CANTON AS canton_code
    FROM delta_scan(?)
    UNION ALL
    SELECT norm(a.reported_name), norm(d.DPA_DESPRO), a.canton_code
    FROM read_csv(?, header=true, all_varchar=true) AS a
    JOIN delta_scan(?) AS d ON d.DPA_CANTON = a.canton_code
)
SELECT name, province, canton_code, count(*) OVER (PARTITION BY name) AS homonyms FROM names
"""

SILVER = """
CREATE OR REPLACE TABLE silver_month AS
SELECT
    CAST(b.ANIO AS INTEGER) AS year,
    b._month AS month,
    b.GRUPO_IMPUESTO AS tax_group,
    b.SUBGRUPO_IMPUESTO AS tax_subgroup,
    b.IMPUESTO AS tax_name,
    b.GRAN_CONTRIBUYENTE AS large_taxpayer,
    b.CODIGO_OPERA_FAMILIA AS activity_code,
    b.TIPO_CONTRIBUYENTE AS taxpayer_type,
    b.PROVINCIA AS reported_province,
    b.CANTON AS reported_canton,
    coalesce(only_one.canton_code, by_province.canton_code, ?) AS canton_code,
    CAST(replace(b.VALOR_RECAUDADO, ',', '.') AS DECIMAL(18,4)) AS amount,
    ?::VARCHAR AS _input_sha256
FROM delta_scan(?) AS b
LEFT JOIN canton_map AS only_one ON only_one.name = norm(b.CANTON) AND only_one.homonyms = 1
LEFT JOIN canton_map AS by_province
       ON by_province.name = norm(b.CANTON) AND by_province.province = norm(b.PROVINCIA) AND by_province.homonyms > 1
WHERE b._month = ?
"""


def build(month: int, lake: Path = LAKE) -> bool:
    """Construye un mes de plata. Devuelve False si sus entradas no cambiaron."""
    lake = Path(lake)
    bronze = lake / 'bronze/sri_collection'
    dpa = lake / 'bronze/dpa_canton'
    path = lake / 'silver/collection'
    con = delta.connect()
    bronze_mark = delta.stored(con, bronze, '_content_sha256', month)
    if bronze_mark is None:
        raise ValueError(f'bronce no tiene el mes {month}')
    mark = delta.fingerprint(bronze_mark, delta.stored(con, dpa, '_content_sha256'), ALIASES.read_bytes(),
                             Path(__file__).read_bytes())
    if delta.stored(con, path, '_input_sha256', month) == mark:
        return False
    con.execute("CREATE MACRO norm(s) AS regexp_replace(trim(upper(strip_accents(s))), '\\s+', ' ', 'g')")
    con.execute(CANTON_MAP, [str(dpa), str(ALIASES), str(dpa)])
    con.execute(SILVER, [UNKNOWN, mark, str(bronze), month])
    delta.write_month(con, path, 'silver_month', month)
    return True
