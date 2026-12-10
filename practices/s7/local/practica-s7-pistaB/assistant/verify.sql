\set QUIET on
\set ON_ERROR_STOP on
\echo '== Verificación del SQL del asistente'
DROP VIEW IF EXISTS respuesta;
\i :file
\echo 'Lo que respondió su consulta:'
SELECT region, money_text(total::numeric) AS total FROM respuesta ORDER BY region;
WITH r AS (SELECT region, total::numeric AS total FROM respuesta),
     esperado AS (SELECT sum(total) AS t FROM staging.factura WHERE extract(year FROM fecha) = 2025)
SELECT CASE WHEN (SELECT sum(total) FROM r) = (SELECT t FROM esperado)
            THEN '✓ La suma de las regiones es el total de 2025 sin unir nada: ' || money_text((SELECT t FROM esperado))
            ELSE '✗ La suma da ' || money_text((SELECT sum(total) FROM r)) || ' y el total de 2025 es ' || money_text((SELECT t FROM esperado)) ||
                 ': la consulta suma de más o de menos; revise las uniones y el filtro de 2025' END AS control_1,
       CASE WHEN (SELECT total FROM r WHERE region = 'Sierra') = 24988.20
            THEN '✓ Sierra 2025 = $24 988,20, la cifra aprobada'
            ELSE '✗ Sierra 2025 da ' || coalesce(money_text((SELECT total FROM r WHERE region = 'Sierra')), 'nada') ||
                 ': ¿unió con la versión vigente hoy en lugar de la versión de la fecha?' END AS control_2,
       CASE WHEN (SELECT count(*) FROM r) = (SELECT count(DISTINCT region) FROM r)
            THEN '✓ Una fila por región' ELSE '✗ Hay regiones repetidas: revise el GROUP BY' END AS control_3 \gx
