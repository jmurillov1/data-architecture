-- ============================================================
-- 1. EXTRAER (prepara el destino de la ingesta)
-- Crea el esquema staging del almacén con las seis tablas VACÍAS, con la misma forma
-- que en el sistema de ventas. Después, la tarea extract (sales_star_etl.py) copia
-- las filas desde el contenedor source_db hasta aquí.
-- No transforma nada; se puede repetir: empieza borrando staging.
-- ============================================================
DROP SCHEMA IF EXISTS staging CASCADE;
CREATE SCHEMA staging;

CREATE TABLE staging.sucursal_fuente (sucursal_id int, nombre text, region text);
CREATE TABLE staging.cliente_fuente  (cliente_id int, nombre text, correo text);
CREATE TABLE staging.producto        (producto_id int, nombre text, precio numeric(10,2));
CREATE TABLE staging.factura         (factura_id int, fecha date, sucursal_id int, cliente_id int, total numeric(12,2));
CREATE TABLE staging.factura_linea   (factura_id int, linea int, producto_id int, cantidad int, importe numeric(12,2));
CREATE TABLE staging.cambio_region   (sucursal_id int, region_nueva text, fecha_efectiva date);
