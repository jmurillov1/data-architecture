---
title: "Práctica D · Sesión 4 · Cursor frente a CDC con Airbyte"
---

**Nombre y apellido:** Jordan Murillo · **Fecha:** 9 de diciembre de 2026  
**Guía:** «Práctica Airbyte: cursor vs CDC» (pista B, 15 estaciones)

## Resumen

Traje la misma base de «Comercial Andina» (20 clientes y 100 facturas) a un destino analítico por dos rutas, y después provoqué tres cambios en la fuente. El A es un cambio normal (cliente 3 a Riobamba y factura 101 nueva), el B una corrección silenciosa (total de la factura 12 con los triggers apagados, sin mover `updated_at`) y el C un borrado físico (factura 16).

| Cambio en la fuente | Ruta cursor | Ruta CDC |
|---|---|---|
| A · cliente 3 a Riobamba | Llega | Llega |
| A · factura 101 nueva | Llega | Llega |
| B · factura 12 a 67,30 | No llega (sigue en 485,03) | Llega (fila nueva con 67,3) |
| C · factura 16 borrada | No llega (sigue «viva») | Llega (fila con `_ab_cdc_deleted_at`) |
| Filas de `facturas` al final | 101 | 103 |

El destino de la ruta cursor quedó desactualizado en dos filas y ningún log ni conteo lo avisó: las dos sincronizaciones terminaron en *succeeded*. El cursor solo es confiable si todo cambio mueve `updated_at` y nada se borra físicamente. El CDC ve ambos casos, pero exige configurar la fuente (`wal_level`, slot, publicación) y vigilar el retraso del slot.

Acerté 8 de las 10 celdas de mi tabla de predicciones. Fallé en la factura 101 de la ruta cursor y en los dos conteos finales; lo explico en la sección 2.

## 1. Montaje

| Pieza | Valor |
|---|---|
| Airbyte | Open Source, `abctl` v0.30.4 (`abctl local install`) |
| Fuente y destino | Postgres 16 en Docker: `pg_fuente` (puerto 5433, `wal_level=logical`) y `pg_destino` (5434) |
| Dirección vista desde Airbyte | `172.28.0.1` (puerta de enlace IPv4 de la red `kind`) |
| Ruta cursor | Incremental, Append + Deduped, cursor `updated_at`, esquema `via_cursor` |
| Ruta CDC | Incremental, Append, slot `airbyte_slot`, publicación `airbyte_publication`, esquema `via_cdc` |
| Carga inicial (estación 12) | 20 clientes y 100 facturas en las dos rutas |

*Nota:* creé las fuentes, el destino y las conexiones (estaciones 7 a 11) con la API pública de Airbyte, con los mismos valores de la guía, en vez de usar los formularios. Se ven en `http://localhost:8000`.

## 2. Estación 13 · Predicción y resultado

Escribí las predicciones antes de ejecutar los cambios.

| Cambio | Predije (cursor / CDC) | Real (cursor / CDC) | Porque… |
|---|---|---|---|
| A · cliente 3 | Sí / Sí | Sí / Sí ✓ | El trigger mueve `updated_at` (lo ve el cursor) y el `UPDATE` queda en el WAL (lo ve el CDC). |
| A · factura 101 | No / Sí | Sí / Sí ✗ | Predije que el cursor no ve los `INSERT`, pero la fila nueva toma `updated_at = now()`, mayor que la última marca, y el filtro la encuentra. |
| B · factura 12 | No / Sí | No / Sí ✓ | El cursor solo filtra por `updated_at`, que no cambió; el CDC lee cada `UPDATE` del WAL aunque el trigger esté apagado. |
| C · factura 16 | No / Sí | No / Sí ✓ | Una fila borrada ya no existe para el cursor; el WAL anota el `DELETE`. |

| Filas de `facturas` | Predije | Real | Porque… |
|---|---|---|---|
| `via_cursor` | 100 | 101 | Entró la 101; no vio los cambios B ni C. |
| `via_cdc` | 101 | 103 | El CDC agrega una fila por cambio: 100 + la 101 + el cambio de la 12 + el borrado de la 16. Mi 101 contradecía mi propia tabla, donde el CDC veía los tres cambios. |

## 3. Estación 14 · Lectura de logs

| Dónde | Qué se vio | Qué significa |
|---|---|---|
| Postgres (cursor) | `WHERE ("updated_at" >= $1) AND ("updated_at" <= $2)` con `$1 = 2026-12-05 04:05:24` | `$1` es la última marca guardada y `$2` el máximo actual. La factura 12 tiene `updated_at` del 27 de noviembre, anterior a `$1`, por eso nunca se lee. |
| Airbyte (cursor) | «Maximum cursor column value in 'public.facturas' is 2026-12-09T08:19:28Z» | Valor hasta el que leyó; queda como estado. |
| Postgres (CDC) | `START_REPLICATION SLOT "airbyte_slot" LOGICAL 0/19D3840 …` | Airbyte se conecta como réplica y lee el WAL desde el slot. |
| Airbyte (CDC) | «Attempting to commit up to LSN… / Successfully committed LSN…» | Confirma al slot la posición de la sincronización anterior. |
| Airbyte (CDC) | «Heartbeat timeout: no progress for 2 minutes» (dos veces) | Explica por qué el CDC tardó unos 5 minutos con solo tres cambios. |
| Resumen del sync | Cursor: clientes 2, facturas 2. CDC: clientes 1, facturas 3 | El `>=` vuelve a leer la fila de la marca anterior (el destino deduplica por `id`). El CDC lee exactamente los cambios. |

El retraso del slot pasó de 149 kB a 238 kB después de unos `UPDATE` sin sincronizar. Mientras el slot exista, Postgres guarda el WAL que Airbyte no confirmó.

## 4. Preguntas de cierre

**1. «El destino cuadra, ambas tablas tienen el mismo número de filas». ¿Por qué no prueba nada en la ruta cursor tras los cambios B y C?**

- El conteo solo cuenta filas y no compara contenido.
- Puede coincidir mientras la factura 12 conserva su total viejo y la 16 sigue «viva» en el destino aunque ya no exista en la fuente.
- Ni Airbyte ni el conteo avisan de esa diferencia.

**2. ¿Qué debe cumplir la aplicación para que el cursor sea confiable?**

- Todo cambio debe mover `updated_at`: ninguna corrección, migración o script de soporte puede saltarse el trigger.
- No debe haber borrados físicos; conviene usar borrado lógico (`ANULADA` o `deleted_at`).
- `updated_at` debe guardar una hora coherente, sin horas posteriores a la lectura, para que la marca guardada no deje filas fuera.
- Sincronizar más seguido no arregla nada de esto.

**3. TI no permite cambiar `wal_level`. ¿Cómo detectar los borrados?**

- Borrado lógico en la aplicación, para que el cursor vea la fila marcada.
- Trigger de auditoría de `DELETE` que guarda el `id` y la fecha en una tabla aparte que el cursor sí lee.
- Carga completa periódica de los `id` de la fuente, quitando del destino los que ya no estén.
- `xmin` no sirve para borrados: detecta los `UPDATE` sin trigger, pero una fila borrada ya no tiene `xmin`.

**4. Pausa de la conexión CDC en vacaciones: ¿qué pasa con el disco y qué alerta?**

- El slot sigue existiendo y Postgres retiene todo el WAL que nadie confirmó, así que el disco de la fuente crece cada día.
- Una alerta por fallo de sincronización no sonaría: con la conexión pausada no corre ninguna.
- La alerta debe medir el retraso del slot (`pg_wal_lsn_diff(pg_current_wal_lsn(), confirmed_flush_lsn)` contra un umbral) o el espacio libre del disco.
- Si la pausa va a ser larga, conviene borrar el slot y recargar la conexión al volver.

<div style="page-break-before:always"></div>

## Anexo · Salidas de la evidencia

**A. Cambios aplicados en la fuente**

```
--- Cambio A
UPDATE 1
INSERT 0 1
--- Cambio B (antes)
 id | total  |          updated_at           
----+--------+-------------------------------
 12 | 485.03 | 2026-11-27 15:05:24.761148-05
(1 row)

BEGIN
SET
UPDATE 1
COMMIT
--- Cambio B (despues)
 id | total |          updated_at           
----+-------+-------------------------------
 12 | 67.30 | 2026-11-27 15:05:24.761148-05
(1 row)

--- Cambio C
DELETE 1
```

**B. Resultado en el destino**

```
=== Ruta cursor (una fila por id)
 id  |  estado   | total  |          updated_at           
-----+-----------+--------+-------------------------------
  12 | PENDIENTE | 485.03 | 2026-11-27 15:05:24.761148-05
  16 | PENDIENTE |  105.1 | 2026-11-27 23:05:24.761148-05
 101 | PENDIENTE |   45.9 | 2026-12-09 03:19:28.25234-05
(3 rows)

=== Ruta CDC (una fila por cambio)
 id  | total  | _ab_cdc_lsn |     _ab_cdc_updated_at      |     _ab_cdc_deleted_at      
-----+--------+-------------+-----------------------------+-----------------------------
  12 | 485.03 |    26928744 | 2026-12-09T08:12:14.182000Z | 
  12 |   67.3 |    27080272 | 2026-12-09T08:19:28.256000Z | 
  16 |  105.1 |    26928744 | 2026-12-09T08:12:14.182000Z | 
  16 |        |    27080656 | 2026-12-09T08:19:28.257000Z | 2026-12-09T08:19:28.257000Z
 101 |   45.9 |    27066304 | 2026-12-09T08:19:28.253000Z | 
(5 rows)

=== Cliente 3 en ambas rutas
  ruta  |  ciudad  
--------+----------
 cdc    | Loja
 cdc    | Riobamba
 cursor | Riobamba
(3 rows)

=== Conteos de facturas
    ruta    | filas 
------------+-------
 via_cursor |   101
 via_cdc    |   103
(2 rows)
```

**C. Retraso del slot**

```
--- retraso del slot (antes)
  slot_name   | active | retraso 
--------------+--------+---------
 airbyte_slot | f      | 149 kB
(1 row)

--- retraso del slot (despues de unos UPDATE sin sincronizar)
  slot_name   | active | retraso 
--------------+--------+---------
 airbyte_slot | f      | 238 kB
(1 row)
```

*Los logs completos de Airbyte y de Postgres, y la carga inicial, están en la carpeta de evidencia.*
