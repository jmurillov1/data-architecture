\echo '== Ejercicio 3 · la ficha de modelado responde las preguntas del negocio'
\echo '   Grano: una fila por línea de factura · hecho transaccional · región tipo 2, nombre y correo tipo 1'
\echo '   Usa la estrella que publicó el DAG sales_star_etl en el esquema public.'
SELECT to_regclass('public.hecho_ventas') IS NOT NULL AND (SELECT count(*) FROM public.hecho_ventas) > 0 AS star_ready \gset
\if :star_ready
\else
  \echo '✗ La estrella todavía no existe. Ejecute primero ./run.sh etl (el DAG de Airflow) y repita.'
  \quit
\endif
\echo ''
\echo 'Comprobación · el grano (0 duplicados) y las líneas de 2025 en la fuente y en el hecho (deben ser iguales)'
SELECT (SELECT count(*) FROM (SELECT 1 FROM hecho_ventas GROUP BY factura_id, linea HAVING count(*) > 1) d) AS duplicados,
       (SELECT count(*) FROM staging.factura_linea l JOIN staging.factura f USING (factura_id) WHERE extract(year FROM f.fecha) = 2025) AS lineas_2025_fuente,
       (SELECT count(*) FROM hecho_ventas h JOIN dim_fecha d USING (fecha) WHERE d.anio = 2025) AS lineas_2025_hecho;
\echo 'P1 · ¿cuánto se vendió en 2025?'
SELECT count(DISTINCT h.factura_id) AS facturas, money_text(sum(h.importe)) AS total
FROM hecho_ventas h JOIN dim_fecha d USING (fecha) WHERE d.anio = 2025;
\echo 'P2 · ¿cuánto vendió cada región en 2025, como estaba formada?'
SELECT s.region, money_text(sum(h.importe)) AS total
FROM hecho_ventas h JOIN dim_sucursal s USING (sucursal_sk) JOIN dim_fecha d USING (fecha)
WHERE d.anio = 2025 GROUP BY 1 ORDER BY 1;
\echo 'P3 · ¿cuánto se vendió en cada trimestre de 2025?'
SELECT d.trimestre, money_text(sum(h.importe)) AS total
FROM hecho_ventas h JOIN dim_fecha d USING (fecha) WHERE d.anio = 2025 GROUP BY 1 ORDER BY 1;
\echo 'P4 · ticket promedio de 2025'
SELECT money_text(round(avg(t), 2)) AS ticket FROM (
  SELECT sum(h.importe) t FROM hecho_ventas h JOIN dim_fecha d USING (fecha) WHERE d.anio = 2025 GROUP BY h.factura_id) x;
\echo 'P5 · producto de mayor importe en 2025'
SELECT p.nombre, sum(h.cantidad) AS unidades, money_text(sum(h.importe)) AS importe
FROM hecho_ventas h JOIN dim_producto p USING (producto_id) JOIN dim_fecha d USING (fecha)
WHERE d.anio = 2025 GROUP BY 1 ORDER BY sum(h.importe) DESC LIMIT 1;
\echo 'P6 · ventas de julio a septiembre de 2026 por región (Santo Domingo ya cuenta en Costa)'
SELECT s.region, money_text(sum(h.importe)) AS total
FROM hecho_ventas h JOIN dim_sucursal s USING (sucursal_sk)
WHERE h.fecha >= '2026-07-01' GROUP BY 1 ORDER BY 1;
