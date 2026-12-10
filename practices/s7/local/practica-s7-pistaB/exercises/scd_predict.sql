\echo '== Ejercicio 2 · SCD tipo 1 y tipo 2'
\echo '   Concepto: cuando un atributo cambia, alguien del negocio decide si el pasado se reescribe o se conserva.'
\echo '   En una frase: tipo 1 sobrescribe; tipo 2 cierra la versión vigente y activa otra.'
\echo '   Recuerde: corrector líquido o tachar y fechar; pero en papel se ve el cambio y con tipo 1 no queda marca.'
-- Estado conocido: las dos dimensiones desde cero.
DROP TABLE IF EXISTS exercises.dim_sucursal_type1, exercises.dim_sucursal_type2;
CREATE TABLE exercises.dim_sucursal_type1 AS SELECT * FROM staging.sucursal_fuente;
CREATE TABLE exercises.dim_sucursal_type2 AS
  SELECT sucursal_id AS sucursal_sk, sucursal_id, nombre, region,
         date '2020-01-01' AS vigente_desde, date '9999-12-31' AS vigente_hasta, true AS es_vigente
  FROM staging.sucursal_fuente;
\echo ''
\echo 'Paso 1 · el reporte aprobado en enero de 2026 (ventas 2025 por región, con las regiones de entonces):'
SELECT s.region, count(*) AS facturas, money_text(sum(f.total)) AS total FROM staging.factura f
JOIN staging.sucursal_fuente s USING (sucursal_id) WHERE extract(year FROM f.fecha) = 2025 GROUP BY 1 ORDER BY 1;
\echo 'Ventas 2025 de cada sucursal (la 3, Santo Domingo, es la que cambiará):'
SELECT f.sucursal_id, s.nombre, s.region, money_text(sum(f.total)) AS ventas_2025 FROM staging.factura f JOIN staging.sucursal_fuente s USING (sucursal_id)
WHERE extract(year FROM f.fecha) = 2025 GROUP BY 1, 2, 3 ORDER BY 1;
\echo 'Paso 2 · el 1 de julio de 2026 la sucursal 3 (Santo Domingo) pasa de Sierra a Costa.'
\echo 'PREDIGA: con tipo 1 y con tipo 2, ¿cuánto vende Sierra en 2025?'
