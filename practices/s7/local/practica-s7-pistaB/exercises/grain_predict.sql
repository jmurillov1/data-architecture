\echo '== Ejercicio 1 · el grano'
\echo '   Concepto: el grano es la frase que dice qué representa una fila.'
\echo '   En una frase: toda medida de la tabla debe ser verdadera en ese grano.'
\echo '   Recuerde (analogía y límite): contar cajas o latas; pero un almacén tiene varias tablas, cada una con su grano.'
-- Estado conocido: se puede repetir las veces que se quiera.
DROP TABLE IF EXISTS exercises.lines_with_invoice_total;
CREATE TABLE exercises.lines_with_invoice_total AS
  SELECT l.*, f.fecha, f.sucursal_id, f.cliente_id, f.total AS total_factura
  FROM staging.factura_linea l JOIN staging.factura f USING (factura_id);
\echo ''
\echo 'Paso 1 · alguien unió la cabecera con las líneas «para tener el total a mano». La factura 1004:'
SELECT factura_id, linea, importe, total_factura FROM exercises.lines_with_invoice_total WHERE factura_id = 1004 ORDER BY linea;
\echo 'Paso 2 · cuántas facturas de 2025 tienen 1, 2, 3 o 4 líneas (cada una se repite tantas veces):'
SELECT n_lineas, count(*) AS facturas FROM (
  SELECT l.factura_id, count(*) AS n_lineas FROM staging.factura_linea l JOIN staging.factura f USING (factura_id)
  WHERE extract(year FROM f.fecha) = 2025 GROUP BY 1) t GROUP BY 1 ORDER BY 1;
\echo 'PREDIGA: si se suma total_factura en todas las líneas de 2025, ¿qué total sale? (lo correcto es $38 683,75)'
