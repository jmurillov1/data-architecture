-- ============================================================
-- El sistema de ventas simulado (la FUENTE).
-- Representa la base transaccional de la cadena: lo que usan las cajas todos los días.
-- Vive en su propio contenedor (source_db), separado del almacén: el almacén nunca
-- escribe aquí; solo lo lee la tarea extract del DAG.
-- ============================================================
DROP TABLE IF EXISTS factura_promocion, factura_linea, factura, producto, cliente_fuente, sucursal_fuente, cambio_region;

CREATE TABLE sucursal_fuente (sucursal_id int PRIMARY KEY, nombre text, region text);           -- 5 sucursales con su región actual
CREATE TABLE cliente_fuente  (cliente_id int PRIMARY KEY, nombre text, correo text);            -- 30 clientes
CREATE TABLE producto        (producto_id int PRIMARY KEY, nombre text, precio numeric(10,2));  -- 6 productos con precio de lista
CREATE TABLE factura         (factura_id int PRIMARY KEY, fecha date, sucursal_id int,          -- cabecera: una fila por factura
                              cliente_id int, total numeric(12,2));                             --   (cliente_id puede ser nulo)
CREATE TABLE factura_linea   (factura_id int, linea int, producto_id int, cantidad int,         -- detalle: una fila por producto vendido
                              importe numeric(12,2), PRIMARY KEY (factura_id, linea));
CREATE TABLE factura_promocion (factura_id int, promocion text, PRIMARY KEY (factura_id, promocion));  -- no se usa hoy

-- El archivo de cambios que entrega el negocio: la reorganización de regiones.
-- Santo Domingo (sucursal 3) pasa de Sierra a Costa desde el 1 de julio de 2026.
CREATE TABLE cambio_region (sucursal_id int, region_nueva text, fecha_efectiva date);
INSERT INTO cambio_region VALUES (3, 'Costa', '2026-07-01');
