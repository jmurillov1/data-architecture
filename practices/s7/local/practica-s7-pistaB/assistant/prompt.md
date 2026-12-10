# Paso opcional · pedir el SQL a un asistente desde la ficha de modelado

**Antes:** ejecute `./run.sh etl`, que publica la estrella (`hecho_ventas`, `dim_sucursal`…).

**Qué asistente usar:**
- **Claude:** si tiene el plugin *Data*, pídale que use la skill de consultas SQL (`sql-queries` o `write-query`).
- **Cualquier otro asistente:** el prompt sirve igual.

## Prompt (copiar tal cual)

```text
Eres un analista de datos. Trabajas en Postgres 16 sobre este modelo (ficha de modelado):

- Grano de hecho_ventas: una fila por línea de factura (un producto vendido en una factura).
- hecho_ventas(factura_id, linea, fecha, sucursal_sk, cliente_sk, producto_id, cantidad, importe).
  Es transaccional; cantidad e importe son aditivas.
  No existe un total de factura: se obtiene sumando importe.
- dim_sucursal(sucursal_sk, sucursal_id, nombre, region, vigente_desde, vigente_hasta, es_vigente).
  Es SCD tipo 2 en region. La clave sustituta sucursal_sk ya está resuelta en el hecho según la fecha de la venta.

Escribe una sola sentencia con esta forma:
CREATE OR REPLACE VIEW respuesta AS SELECT region, total FROM ...
La vista debe responder: ventas de 2025 por región, con la región tal como estaba formada en la fecha de cada venta.
Devuelve solo el SQL.
```

## Cómo comprobarlo
1. Guarde lo que le dio el asistente **dentro de la carpeta `assistant/`** (por ejemplo `assistant/mi_consulta.sql`). Solo esa carpeta es visible para el almacén.
2. Ejecute `./run.sh verify assistant/mi_consulta.sql`.

La verificación no depende de quién escribió el SQL. Compara tres cosas:
- la suma de las regiones con el total de 2025 calculado sin unir nada;
- la cifra de Sierra con la que aprobó la gerencia;
- que no quede ninguna región repetida.

## Para ver el error
Ejecute `./run.sh verify assistant/typical_error.sql`. Es lo que suele escribir un asistente sin la ficha: une con la versión vigente hoy, no con la de la fecha de la venta. Lea qué control falla y por qué.
