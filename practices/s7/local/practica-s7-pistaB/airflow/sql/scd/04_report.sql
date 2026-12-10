-- Lo que vería la gerencia: ventas 2025 por región, uniendo cada factura con la versión de su fecha.
SELECT s.region, sum(f.total) AS total_2025
FROM staging.factura f
JOIN scd_demo.dim_sucursal s ON s.sucursal_id = f.sucursal_id
                            AND f.fecha BETWEEN s.vigente_desde AND s.vigente_hasta
WHERE extract(year FROM f.fecha) = 2025
GROUP BY s.region ORDER BY s.region;
