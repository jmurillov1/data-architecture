-- Controles de bronce que se expresan en SQL. Se escribieron antes que el pipeline.
-- Tablas que prepara checks/run.py:
--   source_sri  el archivo de la copia, leído sin pasar por el pipeline
--   bronze_sri  bronze/sri_collection
--   rejected    bronze/rejected_rows (vacía si no hubo rechazos)

-- id: I1
-- title: por mes, recibidas = aceptadas + rechazadas
-- expected: 0
WITH received AS (
    SELECT CAST(split_part(MES, ' ', 1) AS INTEGER) AS month, count(*) AS n FROM source_sri GROUP BY 1
), accepted AS (
    SELECT _month AS month, count(*) AS n FROM bronze_sri GROUP BY 1
), refused AS (
    SELECT _month AS month, count(*) AS n FROM rejected GROUP BY 1
)
SELECT count(*) AS months_that_do_not_match
FROM received
FULL JOIN accepted USING (month)
LEFT JOIN refused USING (month)
WHERE coalesce(received.n, 0) <> coalesce(accepted.n, 0) + coalesce(refused.n, 0);

-- id: I2
-- title: bronce tiene todas las filas de la fuente actual
-- expected: 696289
SELECT count(*) FROM bronze_sri;
