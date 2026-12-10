CREATE OR REPLACE VIEW respuesta AS
SELECT s.region, sum(h.importe) AS total
FROM hecho_ventas h
JOIN dim_sucursal s ON s.sucursal_sk = h.sucursal_sk
WHERE h.fecha >= DATE '2025-01-01' AND h.fecha < DATE '2026-01-01'
GROUP BY s.region;
