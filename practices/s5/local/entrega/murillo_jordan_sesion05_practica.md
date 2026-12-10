---
title: "Práctica S5 · Pista B · Un flujo, tres formas de cargar"
---

**Nombre y apellido:** Jordan Murillo · **Fecha:** 9 de diciembre de 2026  
**Guía:** «Práctica S5 pista B» (Postgres 16 y Airflow 3.4.0 en Docker)

## Resumen

Cargué las facturas de la tienda a un almacén con tres formas distintas, cada una como un DAG de Airflow, y después provoqué las situaciones de la ficha: una carga repetida, un cambio sin fecha, un borrado y una venta tardía. Escribí todas las predicciones antes de ejecutar (están en `evidencia/predicciones.md`) y acerté las siete.

| Situación | Copia completa | Incremental por clave | CDC |
|---|---|---|---|
| Carga repetida (factura 412) | Sin duplicados (412) | Sin clave: 413 filas. Por clave: 412 | Sin duplicados |
| Cambio sin fecha (factura 12) | 11.88 ✓ | 13.86 ✗ | 11.88 ✓ |
| Borrado (factura 16) | No está ✓ | Sigue (3.96) ✗ | No está ✓ |
| Filas leídas en esa carga | 471 | 3 | 2 |
| Copia igual a la fuente | Sí | No: facturas 12 y 16 | Sí |

El incremental terminó en *success* cada vez y aun así quedó desactualizado: ni el estado de Airflow ni un conteo de filas lo avisan. La copia completa queda correcta, pero relee 471 filas en cada carga y TI solo permite lecturas pesadas de noche. El CDC también queda correcto y lee solo los cambios, pero exige el permiso `REPLICATION` y `REPLICA IDENTITY FULL` en la base de la tienda, y hay que vigilar el slot.

## Estación 1 · Matriz de ingesta

| Pregunta | `clientes` | `facturas` |
|---|---|---|
| ¿Qué decisión apoya? | Campañas de la semana | Ventas del día para la gerencia |
| ¿Cada cuánto? (frescura) | 1 día | 1 hora |
| ¿Cómo se trae? | Incremental por marca `fecha_modif`, de noche. La aplicación la actualiza y no se borran clientes (ficha), así que el incremental es confiable aquí | CDC por log (slot sobre el WAL). La ficha dice que soporte corrige totales sin mover `fecha_modif` y que las anuladas se borran con `DELETE`: el incremental no vería ninguna de las dos |
| ¿Cómo evita duplicados? | Carga por clave `id_cliente` | Carga por clave `id_factura` (upsert). El slot entrega cada cambio al menos una vez, así que repetir debe dar lo mismo |
| ¿Llegadas tardías? | No aplica | Sí: cada carga reabre los 3 días anteriores, porque los pagos con tarjeta se confirman hasta 3 días después |
| ¿ETL o ELT? | ETL: se enmascaran `email` y `telefono` antes de guardar, porque son datos personales | ELT |

## Estación 2 · Copia completa

- **Predicción:** después de la segunda carga, `cc.facturas` tendrá 412 filas, porque cada carga lee la tabla entera y reemplaza la copia en una sola transacción: no suma.
- **Resultado:** acerté. Cada carga leyó 471 filas (59 + 412) y no quedó nada repetido.

```
 copia       | filas | distintas
-------------+-------+-----------
 cc.clientes |    59 |        59
 cc.facturas |   412 |       412

 id_cliente |  nombre  |        email        | telefono
------------+----------+---------------------+----------
          1 | Luís     | l***@embraer.com.br | ***5555
          2 | Leonie   | l***@surfeu.de      | ***2222
          3 | François | f***@gmail.com      | ***4711
```

*La pausa:* hice la prueba por la terminal, no desde la interfaz web. `airflow dags trigger s5_copia_completa` sobre el DAG pausado dejó la ejecución en `queued` y no avanzó hasta hacer `unpause` (salida en `evidencia/estacion2_copia_completa.txt`).

## Estación 3 · Incremental ×2, agregando sin revisar

- **Predicción:** la primera carga leerá 412 filas y la segunda 1; la copia tendrá 413 filas, porque el filtro es `fecha_modif >= marca`, así que la segunda carga relee la última factura, y un `INSERT` sin clave la agrega otra vez.
- **Resultado:** acerté.

```
S5 | inc.facturas_sin_clave: leyó 412 filas (últimas: 410, 411, 412); nueva marca 2026-11-23 21:00:00-05:00
S5 | inc.facturas_sin_clave: leyó 1 fila (últimas: 412); nueva marca 2026-11-23 21:00:00-05:00

 filas | distintas
-------+-----------
   413 |       412

 id_factura | veces
------------+-------
        412 |     2
```

Las dos ejecuciones terminaron en *success*. El único aviso fue la línea «leyó 1 fila (últimas: 412)» de la segunda carga.

## Estación 4 · Carga por clave

- **Predicción:** la copia tendrá 412 filas, porque `ON CONFLICT (id_factura) DO UPDATE` encuentra la 412 por su clave y la actualiza en lugar de agregarla.
- **Resultado:** acerté. La segunda carga volvió a leer 1 fila y la copia siguió en 412 filas y 412 distintas.

## Estación 5 · CDC

- **Predicción:** la bitácora mostrará 2 cambios de facturas (UPDATE de la 410 e INSERT de la 413) y la carga leerá 2, porque el slot guarda cada cambio desde que se creó. Al repetir leerá 0, porque `mover_slot` confirma la posición.
- **Resultado:** acerté.

```
S5 | cdc.foto: leyó 412 filas (foto inicial)
S5 | bitácora: 6 líneas, 2 cambios de facturas, hasta 0/19B6C40
S5 | cdc.facturas: leyó 2 cambios (U 410, I 413)
S5 | slot s5_slot: confirmado hasta 0/19B6C40
...
S5 | bitácora: 0 líneas, 0 cambios de facturas, hasta None
```

La bitácora guarda la fila antes y después. En la 410, el total pasó de 8.91 a 7.92 y el trigger movió `fecha_modif`.

## Estación 6 · Cambio y borrado

| Forma | Factura 12 | ¿Está la 16? | Porque… |
|---|---|---|---|
| Copia completa | 11.88 (igual a la fuente) | No | Relee las 412 filas actuales y reemplaza la copia: lo corregido llega y lo borrado desaparece |
| Incremental por clave | 13.86 (viejo) | Sí (3.96) | Solo lee filas con `fecha_modif` mayor o igual a la marca. El script de soporte no la movió y una fila borrada ya no existe para el `SELECT` |
| CDC | 11.88 (igual a la fuente) | No | Lee el `UPDATE` y el `DELETE` del WAL, aunque el trigger esté apagado |

Salida de `./correr.sh comparar`:

```
Forma                 | Leyó | Factura 12 (fuente: 11.88) | ¿Está la 16? (fuente: no) | Filas (fuente: 412) | ¿Igual a la fuente?
----------------------+------+----------------------------+---------------------------+---------------------+----------------------
Copia completa        | 471  | 11.88                      | no                        | 412                 | ✓ sí
Incremental por clave | 3    | 13.86                      | sí (3.96)                 | 413                 | ✗ no: facturas 12, 16
CDC                   | 2    | 11.88                      | no                        | 412                 | ✓ sí
```

## Estación 7 · Llegada tardía

- **Predicción:** con ventana 0, el lunes 23 quedará en 1 factura y 1.99; con ventana 3, en 2 facturas y 11.89, porque la factura 414 es del 23 pero con ventana 0 solo se recalcula el día 26. Con ventana 3 se reabre del 23 al 26 y 1.99 + 9.90 = 11.89.
- **Resultado:** acerté.

```
--- ventana 0
S5 | tablero.ventas_dia: leyó 0 días (del 2026-11-26 al 2026-11-26, ventana 0)
 2026-11-23 |        1 |  1.99

--- ventana 3
S5 | tablero.ventas_dia: leyó 2 días (del 2026-11-23 al 2026-11-26, ventana 3)
 2026-11-23 |        2 | 11.89
```

Con ventana 0 la factura 414 estaba en la tienda y no en el tablero, y nada falló.

## Estación 8 · ADR-001 · Carga de facturas

- **Decisión:** las facturas se cargan por CDC (slot sobre el WAL, cada hora) con carga por clave `id_factura`, y el tablero de ventas por día reabre los 3 días anteriores en cada carga.
- **Alternativa considerada (y por qué se descarta):** carga incremental por `fecha_modif`. Se descarta por dos filas de la tabla de la estación 6. En la «Factura 12», el incremental dejó 13.86 cuando la fuente dice 11.88, porque el script de soporte no mueve `fecha_modif`. En «¿Está la 16?», el incremental la dejó viva (3.96) aunque se borró de la tienda, y terminó con 413 filas frente a 412. Las dos diferencias afectan datos de ventas y ninguna dio error. La copia completa también quedó correcta, pero relee 471 filas por carga y TI solo permite lecturas pesadas de noche, así que no sirve para una carga cada hora.
- **Qué cuesta revertirla:**
  - *Qué se deshace:* el slot (`pg_drop_replication_slot('s5_slot')`), el permiso (`ALTER USER cargador NOREPLICATION`) y el modo de la tabla (`ALTER TABLE facturas REPLICA IDENTITY DEFAULT`). No se pierde ningún dato del almacén.
  - *Quién se entera:* quien administra la base de la tienda (TI), que ejecuta los tres comandos, y la gerencia, que dejaría de recibir los borrados y las correcciones silenciosas en el tablero.
  - *Cuánto tarda:* los comandos toman minutos. Lo lento es volver al incremental, que exige primero que la aplicación use borrado lógico y que soporte deje de saltarse el trigger. Hasta entonces habría que usar copia completa nocturna, con frescura de 1 día en vez de 1 hora.

## Preguntas de cierre

**1. ¿Qué línea del log de la estación 3 habría avisado de la factura repetida?**

- «leyó 1 fila (últimas: 412)» en la segunda carga. La tienda no había cambiado, así que esa fila era la 412 de la carga anterior, que el filtro `>=` volvió a leer.

**2. Si `mover_slot` fallara después de `aplicar_cambios`, ¿qué leería la siguiente ejecución y qué quedaría en `cdc.facturas`?**

- El slot no avanzó, así que la siguiente ejecución leería otra vez los mismos cambios (U 410, I 413).
- `cdc.facturas` quedaría igual: la carga por clave actualiza la fila que ya existe en lugar de duplicarla. Por eso el CDC llega «al menos una vez» y no rompe nada.

**3. ¿Qué `schedule` pondría a cada DAG, y cuál necesitaría que el día de la ventana salga de la fecha del DagRun?**

- `s5_cdc`: `@hourly` (facturas, frescura de 1 hora).
- `s5_watermark` para clientes: `@daily`, de noche (frescura de 1 día y lectura pesada solo nocturna).
- `s5_copia_completa`: `@daily`, de noche, solo si se usara.
- `s5_ventana`: `@daily`. Es el que necesita que `dia` salga de la fecha del DagRun (el día que termina), porque hoy se pasa a mano.

<div style="page-break-before:always"></div>

## Anexo · Salidas de la evidencia

Las salidas completas están en la carpeta `evidencia/`.

**estacion2_copia_completa**

```
$ airflow dags trigger s5_copia_completa   (DAG pausado)
     |                   |                         |                     |                   |          | last_scheduling_decisio |              |          |            |        |
conf | dag_id            | dag_run_id              | data_interval_start | data_interval_end | end_date | n                       | logical_date | run_type | start_date | state  | triggering_user_name
=====+===================+=========================+=====================+===================+==========+=========================+==============+==========+============+========+=====================
{}   | s5_copia_completa | manual__2026-12-09T08:4 | None                | None              | None     | None                    | None         | manual   | None       | queued | airflow
     |                   | 1:58.172871+00:00       |                     |                   |          |                         |              |          |            |        |

dag_id            | run_id                                   | state  | run_after                        | logical_date | start_date | end_date
==================+==========================================+========+==================================+==============+============+=========
s5_copia_completa | manual__2026-12-09T08:41:58.172871+00:00 | queued | 2026-12-09T08:41:58.172871+00:00 |              |            |

s5_copia_completa | True


$ ./correr.sh s5_copia_completa  (x2)
· tarea copiar_clientes
  S5 | cc.clientes: leyó 59 filas
· tarea copiar_facturas
  S5 | cc.facturas: leyó 412 filas
DagRun s5_copia_completa: success (2.900569 s)
· tarea copiar_clientes
  S5 | cc.clientes: leyó 59 filas
· tarea copiar_facturas
  S5 | cc.facturas: leyó 412 filas
DagRun s5_copia_completa: success (2.729967 s)
    copia    | filas | distintas
-------------+-------+-----------
 cc.clientes |    59 |        59
 cc.facturas |   412 |       412
(2 rows)

 id_cliente |  nombre  |        email        | telefono
------------+----------+---------------------+----------
          1 | Luís     | l***@embraer.com.br | ***5555
          2 | Leonie   | l***@surfeu.de      | ***2222
          3 | François | f***@gmail.com      | ***4711
(3 rows)

```

**estacion3_incremental_insert**

```
$ ./correr.sh s5_watermark {"modo":"insert"} x2
· tarea leer_marca
  S5 | inc.facturas_sin_clave: marca actual 1900-01-01 00:00:00-05
· tarea cargar_y_mover_marca
  S5 | inc.facturas_sin_clave: leyó 412 filas (últimas: 410, 411, 412); nueva marca 2026-11-23 21:00:00-05:00
DagRun s5_watermark: success (2.813532 s)
· tarea leer_marca
  S5 | inc.facturas_sin_clave: marca actual 2026-11-23 21:00:00-05:00
· tarea cargar_y_mover_marca
  S5 | inc.facturas_sin_clave: leyó 1 fila (últimas: 412); nueva marca 2026-11-23 21:00:00-05:00
DagRun s5_watermark: success (2.721516 s)
 filas | distintas
-------+-----------
   413 |       412
(1 row)

 id_factura | veces
------------+-------
        412 |     2
(1 row)

```

**estacion4_incremental_merge**

```
$ ./correr.sh s5_watermark {"modo":"merge"} x2
· tarea leer_marca
  S5 | inc.facturas: marca actual 1900-01-01 00:00:00-05
· tarea cargar_y_mover_marca
  S5 | inc.facturas: leyó 412 filas (últimas: 410, 411, 412); nueva marca 2026-11-23 21:00:00-05:00
DagRun s5_watermark: success (2.85677 s)
· tarea leer_marca
  S5 | inc.facturas: marca actual 2026-11-23 21:00:00-05:00
· tarea cargar_y_mover_marca
  S5 | inc.facturas: leyó 1 fila (últimas: 412); nueva marca 2026-11-23 21:00:00-05:00
DagRun s5_watermark: success (2.734429 s)
 filas | distintas
-------+-----------
   412 |       412
(1 row)

```

**estacion5_cdc**

```
$ sql/e5_activar_cdc.sql
ALTER ROLE
ALTER TABLE
 pg_create_logical_replication_slot
------------------------------------
 (s5_slot,0/19B2A60)
(1 row)

 slot_name |    plugin     | active | confirmed_flush_lsn
-----------+---------------+--------+---------------------
 s5_slot   | test_decoding | f      | 0/19B2A60
(1 row)


$ ./correr.sh s5_cdc {"carga_inicial": true}
· tarea foto_inicial
  S5 | cdc.foto: leyó 412 filas (foto inicial)
· tarea leer_cambios
  S5 | bitácora: 0 líneas, 0 cambios de facturas, hasta None
· tarea aplicar_cambios
  S5 | cdc.facturas: leyó 0 cambios (ninguno)
· tarea mover_slot
  S5 | slot: nada que confirmar
DagRun s5_cdc: success (2.993496 s)

$ sql/e5_martes.sql
UPDATE 1
INSERT 0 1
    lsn    |                                                                                                                                                                                      data
-----------+---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
 0/19B2A98 | BEGIN 759
 0/19B2BE0 | table public.facturas: UPDATE: old-key: id_factura[integer]:410 id_cliente[integer]:35 fecha[date]:'2026-11-10' total[numeric]:8.91 fecha_modif[timestamp with time zone]:'2026-11-10 21:00:00-05' new-tuple: id_factura[integer]:410 id_cliente[integer]:35 fecha[date]:'2026-11-10' total[numeric]:7.92 fecha_modif[timestamp with time zone]:'2026-12-09 03:43:04.675329-05'
 0/19B5080 | COMMIT 759
 0/19B5080 | BEGIN 760
 0/19B5080 | table public.facturas: INSERT: id_factura[integer]:413 id_cliente[integer]:7 fecha[date]:'2026-11-24' total[numeric]:5.94 fecha_modif[timestamp with time zone]:'2026-12-09 03:43:04.677927-05'
 0/19B6C40 | COMMIT 760
(6 rows)


$ ./correr.sh s5_cdc (x2)
· tarea foto_inicial
  S5 | cdc.facturas: sin foto inicial (ya existe)
· tarea leer_cambios
  S5 | bitácora: 6 líneas, 2 cambios de facturas, hasta 0/19B6C40
· tarea aplicar_cambios
  S5 | cdc.facturas: leyó 2 cambios (U 410, I 413)
· tarea mover_slot
  S5 | slot s5_slot: confirmado hasta 0/19B6C40
DagRun s5_cdc: success (2.832397 s)
· tarea foto_inicial
  S5 | cdc.facturas: sin foto inicial (ya existe)
· tarea leer_cambios
  S5 | bitácora: 0 líneas, 0 cambios de facturas, hasta None
· tarea aplicar_cambios
  S5 | cdc.facturas: leyó 0 cambios (ninguno)
· tarea mover_slot
  S5 | slot: nada que confirmar
DagRun s5_cdc: success (2.801398 s)
```

**estacion6_cambio_y_borrado**

```
$ sql/e6_miercoles.sql
SET
UPDATE 1
RESET
DELETE 1
 id_factura | total |      fecha_modif
------------+-------+------------------------
         12 | 11.88 | 2022-01-13 21:00:00-05
(1 row)

· tarea copiar_facturas
  S5 | cc.facturas: leyó 412 filas
· tarea copiar_clientes
  S5 | cc.clientes: leyó 59 filas
DagRun s5_copia_completa: success (2.770028 s)
· tarea leer_marca
  S5 | inc.facturas: marca actual 2026-11-23 21:00:00-05:00
· tarea cargar_y_mover_marca
  S5 | inc.facturas: leyó 3 filas (últimas: 412, 410, 413); nueva marca 2026-12-09 03:43:04.677927-05:00
DagRun s5_watermark: success (5.010738 s)
· tarea foto_inicial
  S5 | cdc.facturas: sin foto inicial (ya existe)
· tarea leer_cambios
  S5 | bitácora: 6 líneas, 2 cambios de facturas, hasta 0/19C0430
· tarea aplicar_cambios
  S5 | cdc.facturas: leyó 2 cambios (U 12, D 16)
· tarea mover_slot
  S5 | slot s5_slot: confirmado hasta 0/19C0430
DagRun s5_cdc: success (2.841293 s)

$ ./correr.sh comparar
Forma                 | Leyó | Factura 12 (fuente: 11.88) | ¿Está la 16? (fuente: no) | Filas (fuente: 412) | ¿Igual a la fuente?
----------------------+------+----------------------------+---------------------------+---------------------+----------------------
Copia completa        | 471  | 11.88                      | no                        | 412                 | ✓ sí
Incremental por clave | 3    | 13.86                      | sí (3.96)                 | 413                 | ✗ no: facturas 12, 16
CDC                   | 2    | 11.88                      | no                        | 412                 | ✓ sí
```

**estacion7_llegada_tardia**

```
· tarea recalcular_dias
  S5 | tablero.ventas_dia: leyó 1 día (del 2026-11-23 al 2026-11-23, ventana 0)
DagRun s5_ventana: success (2.672714 s)
· tarea recalcular_dias
  S5 | tablero.ventas_dia: leyó 1 día (del 2026-11-24 al 2026-11-24, ventana 0)
DagRun s5_ventana: success (2.611637 s)
· tarea recalcular_dias
  S5 | tablero.ventas_dia: leyó 0 días (del 2026-11-25 al 2026-11-25, ventana 0)
DagRun s5_ventana: success (2.700118 s)
   fecha    | facturas | total
------------+----------+-------
 2026-11-23 |        1 |  1.99
 2026-11-24 |        1 |  5.94
(2 rows)


$ sql/e7_jueves.sql
INSERT 0 1
 id_factura |   fecha    | total |          fecha_modif
------------+------------+-------+-------------------------------
        414 | 2026-11-23 |  9.90 | 2026-12-09 03:43:59.263291-05
(1 row)


--- ventana 0
· tarea recalcular_dias
  S5 | tablero.ventas_dia: leyó 0 días (del 2026-11-26 al 2026-11-26, ventana 0)
DagRun s5_ventana: success (2.718207 s)
   fecha    | facturas | total
------------+----------+-------
 2026-11-23 |        1 |  1.99
(1 row)

--- ventana 3
· tarea recalcular_dias
  S5 | tablero.ventas_dia: leyó 2 días (del 2026-11-23 al 2026-11-26, ventana 3)
DagRun s5_ventana: success (2.756111 s)
   fecha    | facturas | total
------------+----------+-------
 2026-11-23 |        2 | 11.89
(1 row)

```

**estacion9_limpieza**

```
 pg_drop_replication_slot
--------------------------

(1 row)

 slots_restantes
-----------------
               0
(1 row)

 Container pg_almacen Removing
 Container pg_almacen Removed
 Network practica-s5_default Removing
 Volume practica-s5_pg_almacen_data Removing
 Volume practica-s5_pg_tienda_data Removing
 Volume practica-s5_pg_almacen_data Removed
 Volume practica-s5_pg_tienda_data Removed
 Network practica-s5_default Removed
```
