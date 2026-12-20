-- Controles de plata. Se escribieron antes que su código.
-- Tablas que prepara checks/run.py:
--   bronze_sri  bronze/sri_collection
--   silver      silver/collection

-- id: M1
-- title: plata tiene las mismas filas que bronce, mes por mes
-- expected: 0
SELECT count(*) AS months_that_do_not_match
FROM (SELECT _month AS month, count(*) AS n FROM bronze_sri GROUP BY 1) AS b
FULL JOIN (SELECT month, count(*) AS n FROM silver GROUP BY 1) AS s USING (month)
WHERE b.n IS DISTINCT FROM s.n;
