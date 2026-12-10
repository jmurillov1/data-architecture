\echo 'Paso 3 · la salida real'
SELECT count(*) AS filas, money_text(sum(total_factura)) AS suma_total_factura, money_text(sum(importe)) AS suma_importe
FROM exercises.lines_with_invoice_total WHERE extract(year FROM fecha) = 2025;
\echo 'Paso 4 · se declara el grano: «una fila por cada línea de factura». Comprobación (debe dar 0 duplicados):'
SELECT count(*) AS claves_duplicadas FROM (
  SELECT factura_id, linea FROM exercises.lines_with_invoice_total GROUP BY 1, 2 HAVING count(*) > 1) d;
SELECT exercises.record_result(1, 'Grano mal declarado (total_factura en filas de línea)',
  (SELECT money_text(sum(total_factura)) FROM exercises.lines_with_invoice_total WHERE extract(year FROM fecha) = 2025),
  (SELECT money_text(sum(importe)) FROM exercises.lines_with_invoice_total WHERE extract(year FROM fecha) = 2025),
  'Medidas solo del grano: sumar importe') \gset
\echo 'Anotado en la tabla de resultados (./run.sh compare).'
