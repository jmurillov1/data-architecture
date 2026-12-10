-- ============================================================
-- 2. TRANSFORMAR
-- Aplica la ficha de modelado sobre staging. El orden importa:
--   primero las dimensiones, después el hecho,
--   porque cada fila del hecho guarda las claves de las dimensiones.
-- ============================================================

-- 2.1 dim_fecha: no viene de la fuente; se genera un día por fila
--     entre la primera y la última factura. Clave: la propia fecha.
CREATE TABLE staging.dim_fecha AS
SELECT d::date                          AS fecha,
       extract(year    FROM d)::int     AS anio,
       extract(quarter FROM d)::int     AS trimestre,
       extract(month   FROM d)::int     AS mes,
       to_char(d, 'TMMonth')            AS nombre_mes,
       extract(isodow  FROM d)::int     AS dia_semana     -- 1 = lunes
FROM generate_series((SELECT min(fecha) FROM staging.factura),
                     (SELECT max(fecha) FROM staging.factura), interval '1 day') AS d;

-- 2.2 dim_cliente: tipo 1 (nombre y correo se sobrescriben).
--     La fila -1 «Desconocido» recibe las ventas sin cliente.
CREATE TABLE staging.dim_cliente AS
SELECT -1 AS cliente_sk, NULL::int AS cliente_id, 'Desconocido'::text AS nombre, NULL::text AS correo
UNION ALL
SELECT cliente_id, cliente_id, nombre, correo FROM staging.cliente_fuente;

-- 2.3 dim_producto: copia; la natural key basta (fuente estable, sin historia).
CREATE TABLE staging.dim_producto AS
SELECT producto_id, nombre, precio FROM staging.producto;

-- 2.4 dim_sucursal: región tipo 2.
--     a) Una primera versión por sucursal, vigente desde siempre.
CREATE TABLE staging.dim_sucursal AS
SELECT sucursal_id AS sucursal_sk, sucursal_id, nombre, region,
       date '2020-01-01' AS vigente_desde, date '9999-12-31' AS vigente_hasta, true AS es_vigente
FROM staging.sucursal_fuente;
--     b) Por cada cambio de región: cerrar (desactivar) la versión vigente…
UPDATE staging.dim_sucursal d
SET vigente_hasta = c.fecha_efectiva - 1, es_vigente = false
FROM staging.cambio_region c
WHERE d.sucursal_id = c.sucursal_id AND d.es_vigente;
--     c) …y activar una versión nueva con su propia surrogate key (aquí, la 6).
INSERT INTO staging.dim_sucursal
SELECT (SELECT max(sucursal_sk) FROM staging.dim_sucursal) + row_number() OVER (ORDER BY c.sucursal_id),
       c.sucursal_id, s.nombre, c.region_nueva, c.fecha_efectiva, date '9999-12-31', true
FROM staging.cambio_region c JOIN staging.sucursal_fuente s USING (sucursal_id);

-- 2.5 hecho_ventas, al final. Grano: una fila por línea de factura.
--     - la línea se une con su cabecera para heredar fecha, sucursal y cliente;
--     - sucursal_sk = la versión que regía en la fecha de la venta;
--     - factura.total NO se copia: no es verdadero en el grano de línea.
CREATE TABLE staging.hecho_ventas AS
SELECT l.factura_id, l.linea, f.fecha,
       s.sucursal_sk,
       coalesce(f.cliente_id, -1) AS cliente_sk,
       l.producto_id, l.cantidad, l.importe
FROM staging.factura_linea l
JOIN staging.factura f      USING (factura_id)
JOIN staging.dim_sucursal s ON s.sucursal_id = f.sucursal_id
                           AND f.fecha BETWEEN s.vigente_desde AND s.vigente_hasta;
