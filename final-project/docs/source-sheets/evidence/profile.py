"""Consultas que respaldan las fichas de fuente. Lee solo data/backup/.

Uso, desde final-project/:  uv run python docs/source-sheets/evidence/profile.py
"""
from pathlib import Path

import duckdb
import openpyxl

BACKUP = Path(__file__).resolve().parents[3] / 'data/backup'
con = duckdb.connect()


def show(code: str, title: str, sql: str) -> None:
    result = con.execute(sql)
    header = [d[0] for d in result.description]
    print(f'\n## {code} · {title}')
    print(' | '.join(header))
    for row in result.fetchall():
        print(' | '.join(str(v) for v in row))


def load_dpa(year: int) -> None:
    sheet = openpyxl.load_workbook(BACKUP / f'dpa_{year}.xlsx', read_only=True)['CANTONES']
    con.execute(f'CREATE TABLE dpa_{int(year)} (canton_code VARCHAR, canton_name VARCHAR, province_name VARCHAR)')
    for row in sheet.iter_rows(values_only=True):
        cells = [str(v).strip() if v is not None else '' for v in row]
        for i, value in enumerate(cells):
            if len(value) == 4 and value.isdigit() and i + 1 < len(cells) and cells[i + 1] and not cells[i + 1].isdigit():
                con.execute(f'INSERT INTO dpa_{int(year)} VALUES (?, ?, ?)', [value, cells[i + 1], cells[i - 1]])
                break


con.execute("CREATE TABLE sri AS SELECT * FROM read_csv(?, delim='|', header=true, encoding='latin-1', all_varchar=true)",
            [str(BACKUP / 'sri_2025.csv.gz')])
con.execute('CREATE TABLE inec AS SELECT * FROM read_csv(?, header=true, all_varchar=true)',
            [str(BACKUP / 'inec_population.csv.gz')])
load_dpa(2022)
load_dpa(2026)
con.execute("CREATE MACRO norm(s) AS regexp_replace(trim(upper(strip_accents(s))), '\\s+', ' ', 'g')")

GRAIN = 'ANIO, MES, PROVINCIA, CANTON, IMPUESTO, TIPO_CONTRIBUYENTE, GRAN_CONTRIBUYENTE, CODIGO_OPERA_FAMILIA'

print('# SRI')
show('S1', 'columnas', 'SELECT column_name, column_type FROM (DESCRIBE sri)')
show('S2', 'volumen y total', "SELECT count(*) AS filas, sum(CAST(replace(VALOR_RECAUDADO, ',', '.') AS DECIMAL(18,4))) AS total FROM sri")
show('S3', 'filas y total por mes', "SELECT MES, count(*) AS filas, sum(CAST(replace(VALOR_RECAUDADO, ',', '.') AS DECIMAL(18,4))) AS total FROM sri GROUP BY MES ORDER BY MES")
show('S4', 'nulos y negativos', "SELECT count(*) FILTER (WHERE " + ' OR '.join(f'{c.strip()} IS NULL' for c in GRAIN.split(',')) +
     " OR VALOR_RECAUDADO IS NULL) AS filas_con_nulos, count(*) FILTER (WHERE VALOR_RECAUDADO LIKE '-%') AS negativas FROM sri")
show('S5', 'duplicados de la clave candidata', f'SELECT count(*) AS grupos_duplicados FROM (SELECT {GRAIN} FROM sri GROUP BY ALL HAVING count(*) > 1)')
show('S6', 'códigos observados', 'SELECT string_agg(DISTINCT GRAN_CONTRIBUYENTE, \', \') AS gran, string_agg(DISTINCT TIPO_CONTRIBUYENTE, \', \') AS tipo, count(DISTINCT CODIGO_OPERA_FAMILIA) AS secciones FROM sri')
show('S7', 'cantones sin nombre igual en DPA 2022', """
    SELECT CANTON, count(*) AS filas, sum(CAST(replace(VALOR_RECAUDADO, ',', '.') AS DECIMAL(18,4))) AS total
    FROM sri WHERE norm(CANTON) NOT IN (SELECT norm(canton_name) FROM dpa_2022) GROUP BY CANTON ORDER BY total DESC""")
show('S8', 'filas cuya provincia no corresponde al cantón', """
    SELECT count(*) AS filas, sum(CAST(replace(VALOR_RECAUDADO, ',', '.') AS DECIMAL(18,4))) AS total FROM sri s
    WHERE norm(CANTON) IN (SELECT norm(canton_name) FROM dpa_2022)
      AND NOT EXISTS (SELECT 1 FROM dpa_2022 d WHERE norm(d.canton_name) = norm(s.CANTON) AND norm(d.province_name) = norm(s.PROVINCIA))""")

print('\n# DPA')
show('D1', 'filas, códigos distintos y nulos', """
    SELECT count(*) AS filas, count(DISTINCT canton_code) AS codigos,
           count(*) FILTER (WHERE canton_name IS NULL OR province_name IS NULL) AS nulos FROM dpa_2022""")
show('D2', 'nombres de cantón repetidos', """
    SELECT canton_name, string_agg(canton_code || ' ' || province_name, ', ' ORDER BY canton_code) AS donde
    FROM dpa_2022 GROUP BY canton_name HAVING count(*) > 1 ORDER BY canton_name""")
show('D3', 'comparación 2022 frente a 2026', """
    SELECT coalesce(a.canton_code, b.canton_code) AS canton_code, a.canton_name AS en_2022, b.canton_name AS en_2026
    FROM dpa_2022 a FULL JOIN dpa_2026 b USING (canton_code)
    WHERE a.canton_name IS DISTINCT FROM b.canton_name ORDER BY 1""")

print('\n# INEC población')
show('P1', 'filas, cantones y edades', """
    SELECT count(*) AS filas,
           count(DISTINCT canton_code) FILTER (WHERE regexp_matches(canton_code, '^[0-9]{4}$')) AS cantones,
           count(DISTINCT age) AS edades FROM inec""")
show('P2', 'filas que no son de un cantón', """
    SELECT canton_code, canton_name, age, total_2025 FROM inec
    WHERE canton_code IS NULL OR NOT regexp_matches(canton_code, '^[0-9]{4}$')""")
show('P3', 'duplicados de (cantón, edad)', """
    SELECT count(*) AS grupos_duplicados FROM (SELECT canton_code, age FROM inec
    WHERE regexp_matches(canton_code, '^[0-9]{4}$') GROUP BY ALL HAVING count(*) > 1)""")
show('P4', 'la fila Total frente a la suma de edades, 2025', """
    SELECT count(*) AS cantones, count(*) FILTER (WHERE total <> suma) AS no_cuadran, max(abs(total - suma)) AS mayor_diferencia
    FROM (SELECT canton_code, max(CAST(total_2025 AS BIGINT)) FILTER (WHERE age = 'Total') AS total,
                 sum(CAST(total_2025 AS BIGINT)) FILTER (WHERE age <> 'Total') AS suma
          FROM inec WHERE regexp_matches(canton_code, '^[0-9]{4}$') GROUP BY canton_code)""")
show('P5', 'códigos frente a DPA 2022', """
    SELECT (SELECT count(*) FROM (SELECT canton_code FROM dpa_2022 EXCEPT SELECT canton_code FROM inec)) AS en_dpa_no_inec,
           (SELECT count(*) FROM (SELECT DISTINCT canton_code FROM inec WHERE regexp_matches(canton_code, '^[0-9]{4}$')
                                  EXCEPT SELECT canton_code FROM dpa_2022)) AS en_inec_no_dpa""")
