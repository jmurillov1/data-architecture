-- Respuestas a las preguntas de negocio. Las reglas de cálculo están en docs/specs/verification/spec.md.
-- expected es el número de filas que debe devolver cada una.
-- Q1 a Q4 leen oro (gold.duckdb). Q5 lee plata: oro no guarda el nombre de cantón que reportó el SRI.

-- id: Q1
-- title: 10 cantones con mayor recaudación per cápita en 2025 (USD por habitante)
-- expected: 10
SELECT c.canton_name AS canton, c.province_name AS provincia, round(sum(f.amount), 0) AS recaudacion,
       c.population AS poblacion, round(sum(f.amount) / c.population, 2) AS per_capita
FROM gold_file.fct_tax_collection AS f
JOIN gold_file.dim_canton AS c USING (canton_sk)
WHERE c.canton_code <> '0000'
GROUP BY c.canton_name, c.province_name, c.population
ORDER BY per_capita DESC
LIMIT 10;

-- id: Q2
-- title: parte de la recaudación de cada provincia que aportan los grandes contribuyentes (%)
-- expected: 24
SELECT c.province_name AS provincia, round(sum(f.amount), 0) AS recaudacion,
       round(100 * coalesce(sum(f.amount) FILTER (WHERE p.large_taxpayer IN ('S', 'G', 'Q')), 0) / sum(f.amount), 1)
           AS pct_grandes
FROM gold_file.fct_tax_collection AS f
JOIN gold_file.dim_canton AS c USING (canton_sk)
JOIN gold_file.dim_taxpayer AS p USING (taxpayer_sk)
WHERE c.canton_code <> '0000'
GROUP BY c.province_name
ORDER BY pct_grandes DESC;

-- id: Q3
-- title: IVA frente a Impuesto a la Renta, por mes (millones de USD)
-- expected: 12
SELECT m.month AS mes, m.month_name AS nombre,
       round(sum(f.amount) FILTER (WHERE t.tax_group = 'IMPUESTO AL VALOR AGREGADO') / 1000000, 1) AS iva,
       round(sum(f.amount) FILTER (WHERE t.tax_group = 'IMPUESTO A LA RENTA GLOBAL') / 1000000, 1) AS renta
FROM gold_file.fct_tax_collection AS f
JOIN gold_file.dim_month AS m USING (month_sk)
JOIN gold_file.dim_tax AS t USING (tax_sk)
GROUP BY m.month, m.month_name
ORDER BY m.month;

-- id: Q4
-- title: sociedades frente a personas naturales en los cantones de Azuay y Cañar (miles de USD)
-- expected: 22
SELECT c.province_name AS provincia, c.canton_name AS canton,
       round(coalesce(sum(f.amount) FILTER (WHERE p.taxpayer_type = 'SOCIEDADES'), 0) / 1000, 1) AS sociedades,
       round(coalesce(sum(f.amount) FILTER (WHERE p.taxpayer_type = 'PERSONAS NATURALES'), 0) / 1000, 1) AS naturales
FROM gold_file.fct_tax_collection AS f
JOIN gold_file.dim_canton AS c USING (canton_sk)
JOIN gold_file.dim_taxpayer AS p USING (taxpayer_sk)
WHERE c.province_name IN ('AZUAY', 'CAÑAR')
GROUP BY c.province_name, c.canton_name
ORDER BY c.province_name, sociedades DESC;

-- id: Q5
-- title: dinero que no se puede ubicar en un cantón del DPA, por nombre reportado
-- expected: 4
SELECT reported_canton AS canton_reportado, count(*) AS filas, round(sum(amount), 2) AS recaudacion,
       round(100 * sum(amount) / (SELECT sum(amount) FROM silver), 4) AS pct_del_total,
       CASE WHEN reported_canton IN ('NO TIENE', 'VERIFICAR') THEN 'el SRI no indica un cantón'
            ELSE 'nombre repetido en dos provincias y la provincia reportada no es ninguna' END AS motivo
FROM silver
WHERE canton_code = '0000'
GROUP BY reported_canton
ORDER BY recaudacion DESC;
