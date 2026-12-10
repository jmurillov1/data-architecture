\echo 'Paso 3 · tipo 1: un UPDATE sobre la única fila'
UPDATE exercises.dim_sucursal_type1 SET region = 'Costa' WHERE sucursal_id = 3;
\echo 'Paso 4 · tipo 2: cerrar (desactivar) la versión vigente y activar otra'
UPDATE exercises.dim_sucursal_type2 SET vigente_hasta = '2026-06-30', es_vigente = false WHERE sucursal_id = 3 AND es_vigente;
INSERT INTO exercises.dim_sucursal_type2 VALUES (6, 3, 'Santo Domingo', 'Costa', '2026-07-01', '9999-12-31', true);
SELECT * FROM exercises.dim_sucursal_type2 ORDER BY sucursal_id, vigente_desde;
\echo 'Paso 5 · ventas 2025 por región con cada tipo'
SELECT 'tipo 1' AS dimension, s.region, money_text(sum(f.total)) AS total FROM staging.factura f JOIN exercises.dim_sucursal_type1 s USING (sucursal_id)
  WHERE extract(year FROM f.fecha) = 2025 GROUP BY 2
UNION ALL
SELECT 'tipo 2', s.region, money_text(sum(f.total)) FROM staging.factura f JOIN exercises.dim_sucursal_type2 s
  ON s.sucursal_id = f.sucursal_id AND f.fecha BETWEEN s.vigente_desde AND s.vigente_hasta
  WHERE extract(year FROM f.fecha) = 2025 GROUP BY 2 ORDER BY 1, 2;
\echo 'Paso 6 · julio a septiembre de 2026 con tipo 2 (las ventas nuevas de Santo Domingo cuentan en Costa)'
SELECT s.region, money_text(sum(f.total)) AS total FROM staging.factura f JOIN exercises.dim_sucursal_type2 s
  ON s.sucursal_id = f.sucursal_id AND f.fecha BETWEEN s.vigente_desde AND s.vigente_hasta
  WHERE f.fecha >= '2026-07-01' GROUP BY 1 ORDER BY 1;
SELECT exercises.record_result(2, 'Tipo 1 en un atributo que el negocio quería conservar',
  'Sierra ' || (SELECT money_text(sum(f.total)) FROM staging.factura f JOIN exercises.dim_sucursal_type1 s USING (sucursal_id) WHERE s.region = 'Sierra' AND extract(year FROM f.fecha) = 2025),
  'Sierra ' || (SELECT money_text(sum(f.total)) FROM staging.factura f JOIN exercises.dim_sucursal_type2 s ON s.sucursal_id = f.sucursal_id AND f.fecha BETWEEN s.vigente_desde AND s.vigente_hasta WHERE s.region = 'Sierra' AND extract(year FROM f.fecha) = 2025),
  'Región como tipo 2') \gset
\echo 'Anotado en la tabla de resultados.'
