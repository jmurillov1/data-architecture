-- Error típico, para mostrar en clase: une con la versión vigente HOY, no con la de la fecha de la venta
CREATE OR REPLACE VIEW respuesta AS
SELECT s.region, sum(h.importe) AS total
FROM hecho_ventas h
JOIN dim_sucursal hist ON hist.sucursal_sk = h.sucursal_sk
JOIN dim_sucursal s ON s.sucursal_id = hist.sucursal_id AND s.es_vigente
WHERE extract(year FROM h.fecha) = 2025
GROUP BY s.region;
