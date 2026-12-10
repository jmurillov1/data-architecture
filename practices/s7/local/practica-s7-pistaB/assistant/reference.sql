-- Solución de referencia del docente (una de varias correctas)
CREATE OR REPLACE VIEW respuesta AS
SELECT s.region, sum(h.importe) AS total
FROM hecho_ventas h JOIN dim_sucursal s USING (sucursal_sk)
WHERE h.fecha >= date '2025-01-01' AND h.fecha < date '2026-01-01'
GROUP BY s.region;
