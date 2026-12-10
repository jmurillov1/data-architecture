-- consultas_estudiantes.sql · Base de facturación de «Comercial Andina» (datos ficticios)
-- Ejecutar en DuckDB 1.5 desde la carpeta que contiene foto_1/ y foto_2/.

-- VISTAS · Una vista por tabla y por foto, sobre los archivos Parquet.
CREATE OR REPLACE VIEW f1_cliente AS SELECT * FROM 'foto_1/cliente.parquet';
CREATE OR REPLACE VIEW f1_factura AS SELECT * FROM 'foto_1/factura.parquet';
CREATE OR REPLACE VIEW f2_cliente AS SELECT * FROM 'foto_2/cliente.parquet';
CREATE OR REPLACE VIEW f2_factura AS SELECT * FROM 'foto_2/factura.parquet';

-- Q01 · Perfilado de factura (foto 2): filas, ids distintos, nulos y rango de updated_at.
SELECT count(*)                     AS filas,
       count(DISTINCT id)           AS ids_distintos,
       count(*) - count(id_cliente) AS id_cliente_nulos,
       count(*) - count(updated_at) AS updated_at_nulos,
       min(updated_at)              AS primer_cambio,
       max(updated_at)              AS ultimo_cambio
FROM f2_factura;

-- Q02 · Valores de estado en factura (foto 2).
SELECT estado, count(*) AS facturas, sum(total) AS monto
FROM f2_factura
GROUP BY estado
ORDER BY estado;

-- Q03 · Perfilado de cliente (foto 2): filas, ids, cédulas/RUC distintos, nulos y rango de updated_at.
SELECT count(*)                     AS filas,
       count(DISTINCT id)           AS ids,
       count(DISTINCT cedula_ruc)   AS cedulas,
       count(*) - count(ciudad)     AS ciudad_nulos,
       count(*) - count(categoria)  AS categoria_nulos,
       min(updated_at)              AS primer_cambio,
       max(updated_at)              AS ultimo_cambio
FROM f2_cliente;

-- Q04 · La consulta única: un resumen de la foto 2 de las dos tablas.
SELECT 'cliente' AS tabla, count(*) AS filas, count(DISTINCT id) AS ids_distintos,
       count(*) - count(updated_at) AS updated_at_nulos,
       NULL AS estados
FROM f2_cliente
UNION ALL
SELECT 'factura', count(*), count(DISTINCT id),
       count(*) - count(updated_at),
       string_agg(DISTINCT estado, ', ' ORDER BY estado)
FROM f2_factura;

-- Q05 · Unicidad en cliente (foto 2): id frente a cedula_ruc, con y sin consumidor final.
SELECT count(*)                   AS filas,
       count(DISTINCT id)         AS ids_distintos,
       count(DISTINCT cedula_ruc) AS cedulas_distintas,
       count(DISTINCT cedula_ruc) FILTER (WHERE cedula_ruc <> '9999999999999')
                                  AS cedulas_sin_consumidor_final,
       count(*) FILTER (WHERE cedula_ruc <> '9999999999999')
                                  AS filas_sin_consumidor_final
FROM f2_cliente;

-- Q06 · Cédulas o RUC que aparecen en más de un cliente (foto 2).
SELECT cedula_ruc, count(*) AS filas,
       string_agg(id::VARCHAR || ' ' || nombre, ' | ' ORDER BY id) AS ids_y_nombres
FROM f2_cliente
GROUP BY cedula_ruc
HAVING count(*) > 1;

-- Q07 · Facturas por cédula o RUC (foto 2).
SELECT c.cedula_ruc,
       count(*)                                    AS facturas,
       string_agg(DISTINCT c.id::VARCHAR, ', ' ORDER BY c.id::VARCHAR DESC) AS ids_cliente
FROM f2_factura f
JOIN f2_cliente c ON c.id = f.id_cliente
GROUP BY c.cedula_ruc
ORDER BY facturas DESC, c.cedula_ruc;

-- Q08 · Unicidad del número de factura (establecimiento, punto de emisión, secuencial), foto 2.
SELECT count(*) AS filas,
       count(DISTINCT (establecimiento, punto_emision, secuencial)) AS numeros_distintos
FROM f2_factura;

-- Q09 · Facturas de la foto 1 que no están en la foto 2.
SELECT f1.id, f1.establecimiento || '-' || f1.punto_emision || '-' || f1.secuencial AS numero,
       f1.estado, f1.total, f1.updated_at
FROM f1_factura f1
ANTI JOIN f2_factura f2 ON f2.id = f1.id;

-- Q10 · Facturas de la foto 2 que no estaban en la foto 1.
SELECT f2.id, f2.establecimiento || '-' || f2.punto_emision || '-' || f2.secuencial AS numero,
       f2.id_cliente, f2.total, f2.estado, f2.updated_at
FROM f2_factura f2
ANTI JOIN f1_factura f1 ON f1.id = f2.id
ORDER BY f2.id;

-- Q11 · Facturas presentes en las dos fotos cuyo contenido cambió, y si updated_at cambió con él.
SELECT f1.id,
       f1.total  AS total_antes,  f2.total  AS total_despues,
       f1.estado AS estado_antes, f2.estado AS estado_despues,
       f1.updated_at <> f2.updated_at AS updated_at_cambio
FROM f1_factura f1
JOIN f2_factura f2 ON f2.id = f1.id
WHERE (f1.establecimiento, f1.punto_emision, f1.secuencial, f1.id_cliente,
       f1.fecha_emision, f1.total, f1.estado)
   IS DISTINCT FROM
      (f2.establecimiento, f2.punto_emision, f2.secuencial, f2.id_cliente,
       f2.fecha_emision, f2.total, f2.estado)
ORDER BY f1.id;

-- Q12 · Facturas ANULADA en cada foto.
SELECT 'foto_1' AS foto, id, total, updated_at FROM f1_factura WHERE estado = 'ANULADA'
UNION ALL
SELECT 'foto_2', id, total, updated_at FROM f2_factura WHERE estado = 'ANULADA'
ORDER BY foto, id;

-- Q13 · Clientes presentes en las dos fotos: cuántos cambiaron updated_at y cuántos cambiaron contenido.
SELECT count(*) AS clientes_en_ambas,
       count(*) FILTER (WHERE f1.updated_at <> f2.updated_at) AS cambio_updated_at,
       count(*) FILTER (WHERE (f1.cedula_ruc, f1.nombre, f1.ciudad, f1.categoria)
                              IS DISTINCT FROM
                              (f2.cedula_ruc, f2.nombre, f2.ciudad, f2.categoria))
                AS cambio_contenido
FROM f1_cliente f1
JOIN f2_cliente f2 ON f2.id = f1.id;

-- Q14 · Qué atributos de cliente cambiaron entre las dos fotos.
SELECT f1.id, f1.nombre,
       f1.categoria AS categoria_antes, f2.categoria AS categoria_despues,
       f1.ciudad    AS ciudad_antes,    f2.ciudad    AS ciudad_despues
FROM f1_cliente f1
JOIN f2_cliente f2 ON f2.id = f1.id
WHERE (f1.ciudad, f1.categoria) IS DISTINCT FROM (f2.ciudad, f2.categoria)
ORDER BY f1.id;

-- Q15 · Valores de updated_at en cliente (foto 2): cuántas filas tienen cada valor.
SELECT updated_at, count(*) AS clientes
FROM f2_cliente
GROUP BY updated_at
ORDER BY updated_at;

-- Q16 · Facturas que traería leer solo las filas con updated_at posterior al máximo updated_at de la foto 1.
SELECT id, total, estado, updated_at
FROM f2_factura
WHERE updated_at > (SELECT max(updated_at) FROM f1_factura)
ORDER BY id;

-- Q17 · Clientes que traería la misma regla aplicada a cliente.
SELECT id, nombre, updated_at
FROM f2_cliente
WHERE updated_at > (SELECT max(updated_at) FROM f1_cliente)
ORDER BY id;

-- Q18 · Lo que trae la regla de Q16 y Q17 frente a lo que de verdad cambió según las dos fotos.
WITH
f_cambios AS (                       -- ids de factura nuevos, modificados o desaparecidos
    SELECT id FROM (SELECT * FROM f1_factura EXCEPT SELECT * FROM f2_factura)
    UNION
    SELECT id FROM (SELECT * FROM f2_factura EXCEPT SELECT * FROM f1_factura)
),
f_regla AS (
    SELECT id FROM f2_factura
    WHERE updated_at > (SELECT max(updated_at) FROM f1_factura)
),
c_cambios AS (                       -- ids de cliente con contenido nuevo o distinto
    SELECT id FROM (SELECT * EXCLUDE (updated_at) FROM f2_cliente
                    EXCEPT
                    SELECT * EXCLUDE (updated_at) FROM f1_cliente)
),
c_regla AS (
    SELECT id FROM f2_cliente
    WHERE updated_at > (SELECT max(updated_at) FROM f1_cliente)
)
SELECT 'factura' AS tabla,
       (SELECT count(*) FROM f_regla)                                  AS trae_la_regla,
       (SELECT count(*) FROM f_cambios)                                AS cambiaron_de_verdad,
       (SELECT count(*) FROM f_cambios WHERE id NOT IN (SELECT id FROM f_regla)) AS cambios_que_no_trae,
       (SELECT count(*) FROM f_regla WHERE id NOT IN (SELECT id FROM f_cambios)) AS trae_sin_cambio
UNION ALL
SELECT 'cliente',
       (SELECT count(*) FROM c_regla),
       (SELECT count(*) FROM c_cambios),
       (SELECT count(*) FROM c_cambios WHERE id NOT IN (SELECT id FROM c_regla)),
       (SELECT count(*) FROM c_regla WHERE id NOT IN (SELECT id FROM c_cambios));

-- V3 · Vistas de la foto 3 (miércoles 25 nov 2026, 23:00).
CREATE OR REPLACE VIEW f3_cliente AS SELECT * FROM 'foto_3/cliente.parquet';
CREATE OR REPLACE VIEW f3_factura AS SELECT * FROM 'foto_3/factura.parquet';
