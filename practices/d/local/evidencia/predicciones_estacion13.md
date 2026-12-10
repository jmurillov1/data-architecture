# Predicciones · estación 13 (hechas ANTES de ejecutar los cambios)

| Cambio | ¿Llega por via_cursor? | ¿Llega por via_cdc? | Porque… |
|---|---|---|---|
| A · cliente 3 a Riobamba | Sí | Sí | El trigger mueve updated_at (lo ve el cursor) y el UPDATE queda anotado en el WAL (lo ve el CDC). |
| A · factura 101 nueva | No | Sí | El cursor no ve INSERTs; el CDC lee el INSERT del WAL. |
| B · factura 12 con total 67,30 (sin mover updated_at) | No | Sí | El cursor solo filtra por updated_at, que no cambió; el CDC lee cada UPDATE del WAL aunque el trigger esté apagado. |
| C · factura 16 borrada | No | Sí | Una fila borrada ya no existe para el cursor; el WAL anota el DELETE. |

| Conteo final de facturas | Predicción | Porque… |
|---|---|---|
| via_cursor.facturas | 100 | No ve ninguno de los tres cambios de facturas, así que se queda en las 100 iniciales. |
| via_cdc.facturas | 101 | Predicción mantenida tras revisarla; sin justificación indicada. |
