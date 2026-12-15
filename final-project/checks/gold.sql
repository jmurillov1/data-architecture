-- Controles de oro. Se escribieron antes que su código.
-- Tablas que prepara checks/run.py:
--   silver             silver/collection
--   fct_tax_collection, dim_canton, dim_tax, dim_taxpayer, dim_month   (Delta, en gold/)
--   gold_file          lake/gold.duckdb, con esas mismas tablas
--   source_population  la copia de población, leída sin pasar por el pipeline

-- id: M2
-- title: oro suma lo mismo que plata y que la fuente
-- expected: 21500870934.4200
SELECT CASE WHEN (SELECT sum(amount) FROM fct_tax_collection) = (SELECT sum(amount) FROM silver)
            THEN (SELECT sum(amount) FROM fct_tax_collection) END;

-- id: M3
-- title: una sola versión vigente por cantón
-- expected: 0
SELECT count(*) FROM (
    SELECT canton_code FROM dim_canton GROUP BY canton_code HAVING count(*) FILTER (WHERE is_current) <> 1
);

-- id: M4
-- title: el grano de la tabla de hechos no tiene duplicados
-- expected: 0
SELECT count(*) FROM (
    SELECT month_sk, canton_sk, tax_sk, taxpayer_sk FROM fct_tax_collection GROUP BY ALL HAVING count(*) > 1
);

-- id: M5
-- title: el dinero sin ubicar no pasa del 0,5 %
-- expected: True
SELECT coalesce(sum(f.amount) FILTER (WHERE c.canton_code = '0000'), 0) <= 0.005 * sum(f.amount)
FROM fct_tax_collection AS f
JOIN dim_canton AS c USING (canton_sk);

-- id: M6
-- title: todo hecho tiene su fila en las cuatro dimensiones
-- expected: 0
SELECT count(*)
FROM fct_tax_collection AS f
LEFT JOIN dim_canton AS c USING (canton_sk)
LEFT JOIN dim_tax AS t USING (tax_sk)
LEFT JOIN dim_taxpayer AS p USING (taxpayer_sk)
LEFT JOIN dim_month AS m USING (month_sk)
WHERE c.canton_sk IS NULL OR t.tax_sk IS NULL OR p.taxpayer_sk IS NULL OR m.month_sk IS NULL;

-- id: M7
-- title: gold.duckdb suma lo mismo que Delta, mes por mes
-- expected: 0
SELECT count(*) AS months_that_do_not_match
FROM (SELECT month_sk, sum(amount) AS total FROM fct_tax_collection GROUP BY 1) AS d
FULL JOIN (SELECT month_sk, sum(amount) AS total FROM gold_file.fct_tax_collection GROUP BY 1) AS f USING (month_sk)
WHERE d.total IS DISTINCT FROM f.total;

-- id: M9
-- title: la población de cada cantón es la suma de sus edades, 2025 y 2026
-- expected: 0
WITH from_source AS (
    SELECT canton_code, 2025 AS projection_year, sum(CAST(total_2025 AS BIGINT)) AS population
    FROM source_population WHERE age <> 'Total' AND regexp_full_match(canton_code, '[0-9]{4}') GROUP BY 1
    UNION ALL
    SELECT canton_code, 2026, sum(CAST(total_2026 AS BIGINT))
    FROM source_population WHERE age <> 'Total' AND regexp_full_match(canton_code, '[0-9]{4}') GROUP BY 1
)
SELECT count(*)
FROM from_source AS s
FULL JOIN (SELECT canton_code, projection_year, population FROM dim_canton WHERE canton_code <> '0000') AS d
    USING (canton_code, projection_year)
WHERE s.population IS DISTINCT FROM d.population;
