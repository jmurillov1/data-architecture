-- Tipo 2 · versionar: cerrar (desactivar) la versión vigente y activar una nueva.
UPDATE scd_demo.dim_sucursal d
SET vigente_hasta = c.fecha_efectiva - 1, es_vigente = false
FROM staging.cambio_region c
WHERE d.sucursal_id = c.sucursal_id AND d.es_vigente;

INSERT INTO scd_demo.dim_sucursal
SELECT (SELECT max(sucursal_sk) FROM scd_demo.dim_sucursal) + row_number() OVER (ORDER BY c.sucursal_id),
       c.sucursal_id, s.nombre, c.region_nueva, c.fecha_efectiva, date '9999-12-31', true
FROM staging.cambio_region c JOIN staging.sucursal_fuente s USING (sucursal_id);
