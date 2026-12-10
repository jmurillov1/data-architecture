-- Demostración SCD: la dimensión de sucursales como estaba en junio, una fila por sucursal.
-- Vive en el esquema scd_demo para no tocar la estrella publicada.
DROP TABLE IF EXISTS scd_demo.dim_sucursal;
CREATE TABLE scd_demo.dim_sucursal AS
SELECT sucursal_id AS sucursal_sk, sucursal_id, nombre, region,
       date '2020-01-01' AS vigente_desde, date '9999-12-31' AS vigente_hasta, true AS es_vigente
FROM staging.sucursal_fuente;
