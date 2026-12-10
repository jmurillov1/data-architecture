-- Tipo 1 · sobrescribir: se reescribe la única fila. La región anterior desaparece.
UPDATE scd_demo.dim_sucursal d
SET region = c.region_nueva
FROM staging.cambio_region c
WHERE d.sucursal_id = c.sucursal_id;
