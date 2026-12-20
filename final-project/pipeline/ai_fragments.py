"""Capa oro para IA: un fragmento de texto por cantón, con fuente, fecha y clasificación.

Sale de una plantilla sobre oro, sin modelo de lenguaje. `Sin ubicar` no genera fragmento.
"""
from pathlib import Path

from deltalake import write_deltalake

from pipeline import delta
from pipeline.config import LAKE

SOURCE = 'SRI, recaudación 2025; INEC, DPA 2022 y proyecciones de población Rev. 2024. Tablas de oro: ' \
         'fct_tax_collection, dim_canton, dim_tax, dim_month'
SOURCE_DATE = '2026-12-14'  # fecha de la copia en data/backup/
CLASSIFICATION = 'público'

FRAGMENTS = """
CREATE OR REPLACE TABLE ai_fragments AS
WITH facts AS (
    SELECT c.canton_code, c.canton_name, c.province_name, c.population, m.month, m.month_name, t.tax_group, f.amount
    FROM delta_scan(?) AS f
    JOIN delta_scan(?) AS c USING (canton_sk)
    JOIN delta_scan(?) AS t USING (tax_sk)
    JOIN delta_scan(?) AS m USING (month_sk)
    WHERE c.canton_code <> '0000' AND c.population IS NOT NULL
), months AS (
    SELECT canton_code, arg_max(month_name, total) AS best, arg_min(month_name, total) AS worst
    FROM (SELECT canton_code, month_name, sum(amount) AS total FROM facts GROUP BY ALL)
    GROUP BY 1
), totals AS (
    SELECT canton_code, canton_name, province_name, population,
           CAST(sum(amount) AS DECIMAL(18,2)) AS total,
           CAST(round(sum(amount) / population, 2) AS DECIMAL(18,2)) AS per_capita,
           CAST(coalesce(sum(amount) FILTER (WHERE tax_group = 'IMPUESTO AL VALOR AGREGADO'), 0)
                AS DECIMAL(18,2)) AS vat,
           CAST(coalesce(sum(amount) FILTER (WHERE tax_group = 'IMPUESTO A LA RENTA GLOBAL'), 0)
                AS DECIMAL(18,2)) AS income
    FROM facts GROUP BY canton_code, canton_name, province_name, population
)
SELECT canton_code || '-2025' AS fragment_id, canton_code, 2025 AS year,
       format('Cantón {} (provincia {}), 2025. Recaudación total: {} USD. Per cápita: {} USD con {} habitantes. '
              'IVA: {} USD. Impuesto a la Renta: {} USD. Mes de mayor recaudación: {}; de menor: {}.',
              canton_name, province_name, total::VARCHAR, per_capita::VARCHAR, population, vat::VARCHAR, income::VARCHAR,
              best, worst) AS text,
       ?::VARCHAR AS source, ?::DATE AS source_date, ?::VARCHAR AS classification, ?::VARCHAR AS _input_sha256
FROM totals JOIN months USING (canton_code)
ORDER BY canton_code
"""


def build(lake: Path = LAKE) -> bool:
    """Construye los fragmentos. Devuelve False si sus entradas no cambiaron."""
    lake = Path(lake)
    con = delta.connect()
    gold = lake / 'gold'
    inputs = [gold / name for name in ('fct_tax_collection', 'dim_canton', 'dim_tax', 'dim_month')]
    marks = [str(r[0]) for path in inputs for r in con.execute(
        'SELECT DISTINCT _input_sha256 FROM delta_scan(?) ORDER BY 1', [str(path)]).fetchall()]
    mark = delta.fingerprint(*marks, Path(__file__).read_bytes())
    target = gold / 'ai_fragments'
    if delta.stored(con, target, '_input_sha256') == mark:
        return False
    con.execute(FRAGMENTS, [*map(str, inputs), SOURCE, SOURCE_DATE, CLASSIFICATION, mark])
    write_deltalake(str(target), con.table('ai_fragments'), mode='overwrite')
    return True


def main() -> None:
    con = delta.connect()
    path = str(LAKE / 'gold/ai_fragments')
    count = con.execute('SELECT count(*) FROM delta_scan(?)', [path]).fetchone()[0]
    print(f'{count} fragmentos en gold/ai_fragments. Ejemplo (Cuenca):\n')
    cursor = con.execute("SELECT fragment_id, text, source, source_date, classification FROM delta_scan(?) "
                         "WHERE canton_code = '0101'", [path])
    for column, value in zip([c[0] for c in cursor.description], cursor.fetchone()):
        print(f'{column:<15} {value}')


if __name__ == '__main__':
    main()
