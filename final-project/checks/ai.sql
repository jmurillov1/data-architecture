-- Controles de los fragmentos para IA. Se escribieron antes que su código.
-- Tablas que prepara checks/run.py: ai_fragments, fct_tax_collection, dim_canton, dim_tax (Delta, en gold/)

-- id: A1
-- title: un fragmento por cantón con recaudación y población
-- expected: 0
WITH expected AS (
    SELECT DISTINCT c.canton_code FROM fct_tax_collection AS f JOIN dim_canton AS c USING (canton_sk)
    WHERE c.canton_code <> '0000' AND c.population IS NOT NULL
)
SELECT count(*) FROM expected AS e
FULL JOIN (SELECT canton_code, count(*) AS n FROM ai_fragments GROUP BY 1) AS a USING (canton_code)
WHERE e.canton_code IS NULL OR a.n IS DISTINCT FROM 1;

-- id: A2
-- title: las cifras de cada fragmento coinciden con oro
-- expected: 0
WITH gold AS (
    SELECT c.canton_code, sum(f.amount) AS total,
           round(sum(f.amount) / max(c.population), 2) AS per_capita,
           coalesce(sum(f.amount) FILTER (WHERE t.tax_group = 'IMPUESTO AL VALOR AGREGADO'), 0) AS vat,
           coalesce(sum(f.amount) FILTER (WHERE t.tax_group = 'IMPUESTO A LA RENTA GLOBAL'), 0) AS income
    FROM fct_tax_collection AS f
    JOIN dim_canton AS c USING (canton_sk)
    JOIN dim_tax AS t USING (tax_sk)
    GROUP BY 1
)
SELECT count(*) FROM ai_fragments AS a
LEFT JOIN gold AS g USING (canton_code)
WHERE TRY_CAST(regexp_extract(a.text, 'Recaudación total: (-?[0-9.]+) USD', 1) AS DECIMAL(18,2))
          IS DISTINCT FROM CAST(g.total AS DECIMAL(18,2))
   OR TRY_CAST(regexp_extract(a.text, 'Per cápita: (-?[0-9.]+) USD', 1) AS DECIMAL(18,2))
          IS DISTINCT FROM CAST(g.per_capita AS DECIMAL(18,2))
   OR TRY_CAST(regexp_extract(a.text, 'IVA: (-?[0-9.]+) USD', 1) AS DECIMAL(18,2))
          IS DISTINCT FROM CAST(g.vat AS DECIMAL(18,2))
   OR TRY_CAST(regexp_extract(a.text, 'Impuesto a la Renta: (-?[0-9.]+) USD', 1) AS DECIMAL(18,2))
          IS DISTINCT FROM CAST(g.income AS DECIMAL(18,2));

-- id: A3
-- title: todo fragmento tiene fuente, fecha y clasificación
-- expected: 0
SELECT count(*) FROM ai_fragments
WHERE coalesce(source, '') = '' OR source_date IS NULL OR classification IS DISTINCT FROM 'público';
