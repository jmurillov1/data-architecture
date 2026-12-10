---
title: "Práctica S8 · El lakehouse por dentro"
---

**Nombre y apellido:** Jordan Murillo · **Fecha:** 10 de diciembre de 2026  
**Repositorio:** <https://github.com/jmurillov1/data-architecture> (carpeta `practices/s8`)  
**Versiones:** RustFS 1.0.7, Lakekeeper 0.15.1, Postgres 17, DuckDB 2.0.1, pyiceberg 0.12, Airflow 3.4.0. Se usaron los 6 000 000 de eventos.

## Parte 1 · Reproducción

Reproduje los pasos 6 a 18 sobre el perfil `demo`. El almacenamiento S3 (RustFS) guarda los archivos, el catálogo de tablas (Lakekeeper) guarda el puntero a la versión actual de cada tabla y el almacén (Postgres) guarda tablas con tipos que solo se leen a través de su motor.

![La landing conserva las cuatro entregas de ventas tal como llegaron.](../evidencia/capturas/01_landing_ventas.png)

![La carpeta del 30 de noviembre, una de las 30 particiones por día.](../evidencia/capturas/02_particion_dia.png)

![En `data/` de `stg_sucursales` está el `-deletes.parquet` que dejó el UPDATE.](../evidencia/capturas/03_stg_sucursales_data.png)

![Lakekeeper muestra los dos snapshots de `silver.stg_sucursales`.](../evidencia/capturas/04_versioning.png)

![pgweb muestra `marts.fct_ventas` en el almacén, sin archivos a la vista.](../evidencia/capturas/05_pgweb_fct_ventas.png)

![La salida completa de `./run.sh final`.](../evidencia/capturas/06_run_final.png)

Mis cifras coinciden con las de la guía:

```
bronze.facturas       1 882 filas · 4 duplicadas · $68 382,20
silver.stg_facturas   1 878 filas · $68 241,85
ventas 2025           gold $38 683,75 · almacén $38 683,75
```

## Parte 2 · Cuándo la partición por día no ayuda

El script es `loader/partition_city.py`. Dos ejecuciones seguidas dieron el mismo resultado.

```
S8 | «¿Cuántos eventos y cuánto dinero en Cuenca durante noviembre?»
S8 |   forma de leer                       MB leídos  archivos   respuesta
S8 |   a) archivo único, 2 columnas            12,18         1   1 200 446 eventos · $24 005 305,55
S8 |   b) partición por día, 30 carpetas       12,39        30   1 200 446 eventos · $24 005 305,55
S8 |   c) partición city=Cuenca                 1,99         1   1 200 446 eventos · $24 005 305,55
S8 | La respuesta es la misma en las tres formas.
```

La partición por día no ayuda porque la pregunta cubre todo noviembre y filtra por ciudad. No hay carpeta que podar: se abren las 30 y se lee incluso un poco más que en el archivo único. Con `city=Cuenca` se abre una carpeta de cinco y se leen 1,99 MB, unas seis veces menos. No particionaría por día y ciudad a la vez: saldrían 150 carpetas con archivos de unos 2 MB y esta pregunta es menos frecuente que la diaria. Por `restaurant_id` saldrían 1 500 carpetas con archivos de unos 0,2 MB (45 000 si además fuera por día): es el problema de los archivos pequeños, donde abrir archivos cuesta más que leerlos.

## Parte 3 · Un mart nuevo en gold

La tabla `gold.agg_ventas_producto` (`anio`, `trimestre`, `producto`, `unidades`, `ventas`) sale de `gold.fct_ventas` y `gold.dim_producto` y tiene dos controles.

```
S8 | gold.agg_ventas_producto         42 filas → s3://lakehouse/gold/agg_ventas_producto/
S8 | [PASA ] grano (anio, trimestre, producto) único: 0 claves repetidas
S8 | [PASA ] el mart por producto cuadra con fct_ventas: $68 241,85 = $68 241,85
```

En 2025, Detergente 2 kg fue el producto que más vendió en dólares ($10 120,35) y Arroz 5 kg el que más vendió en unidades (1 453).

```
       producto  unidades   ventas
Detergente 2 kg    1273.0 10120.35
     Arroz 5 kg    1453.0  9880.40
     Café 250 g    1290.0  6772.50
        Atún x3    1277.0  6257.30
     Aceite 1 L    1212.0  4181.40
      Leche 1 L    1338.0  1471.80
```

![Esquema de la tabla nueva en Lakekeeper.](../evidencia/capturas/07_mart_schema.png)

![Carpeta de la tabla nueva en RustFS, con `data/` y `metadata/`.](../evidencia/capturas/08_mart_rustfs.png)

## Parte 4 · Conceptos

### ¿Qué se perdió y qué no con `forget`?

Se perdió el nombre, es decir, el puntero al `metadata.json` actual. Los 5 archivos siguieron en el bucket y las 1 882 filas se podían leer a mano, pero sin saber qué archivos valían ni en qué versión. `register` devolvió la tabla. En producción el catálogo se respalda como una base de datos porque es el único que sabe cuál es la versión vigente de cada tabla; sin él habría que buscarla carpeta por carpeta, y todos los motores dejarían de encontrar las tablas mientras tanto.

```
¿Sigue la tabla en el catálogo? False
¿Siguen los archivos en s3://lakehouse/bronze/facturas/? Sí: 5 archivos
select count(*) from lh.bronze.facturas → ERROR: Catalog Error: Table with name facturas does not exist!
select count(*) from lh.bronze.facturas: 1 882 filas. Volvió a ser una tabla.
```

### Si se expiran los snapshots antiguos, ¿qué deja de responder?

Deja de funcionar la consulta `... at (version => 4450996033771161694)`, la que lee la carga del 30 de junio, porque ese snapshot ya no existiría. La SCD 2 de `gold.dim_sucursal` sigue respondiendo que las ventas de junio de Santo Domingo van con Sierra: la historia está guardada en filas con fecha de vigencia, no en versiones de la tabla. El time travel dice qué decía la tabla; la SCD 2, qué era verdad en el negocio.

```
... at (version => 4450996033771161694)   «carga 30 jun»: Sierra
  sucursal_sk 3 · Santo Domingo · Sierra · vigente del 2020-01-01 al 2026-06-30
  las ventas de junio de 2026 de Santo Domingo van con: Sierra ($129,35)
```

### Catálogo de tablas y catálogo de datos

Lakekeeper responde dónde está la versión actual de una tabla, para que un motor pueda leerla y escribirla. OpenMetadata o DataHub responden qué significa la tabla, de quién es, de dónde viene y si tiene datos personales. Sobre `gold.fct_ventas`, a Lakekeeper le pregunto «¿cuál es su `metadata.json` actual?»; a un catálogo de datos, «¿qué significa `importe`, quién responde por la cifra y de qué tablas sale?».

```
Tabla gold.fct_ventas · el catálogo de tablas apunta a:
  s3://lakehouse/gold/fct_ventas/metadata/00001-01a26211-cf86-7660-9418-60a1b96506e7.gz.metadata.json
```

```{=html}
<div style="page-break-before: always"></div>
```

## Parte 5 · ADR-001: almacenamiento analítico de las tres organizaciones

**Contexto.** La cadena tiene datos estructurados y pequeños (1 878 facturas distintas, $68 241,85). Delivery produce unos 6 millones de eventos al mes (309 MB) y su pregunta diaria filtra por fecha. La aseguradora entrega PDF de siniestros.

**Decisión.** Ambos, con papeles distintos. El lakehouse (S3, Iceberg y Lakekeeper) es la base común y la fuente de verdad de las tres. El almacén Postgres se mantiene solo para la estrella de la cadena que consulta la gerencia, como copia reconstruible. Delivery se particiona por fecha. Los PDF van al lago; propongo una tabla con sus metadatos (fecha, ciudad, monto), que aún no he construido.

**Alternativas consideradas.**

- Solo almacén: es más simple de operar, pero los PDF no tienen columnas y salir del motor obliga a exportar y recargar.
- Solo lakehouse: una pieza menos. Es viable, porque las dos plataformas dieron $38 683,75; la descarto mientras la gerencia use herramientas conectadas a Postgres (supuesto que hay que confirmar).
- Lago sin formato de tabla: sin nombre ni versiones; al quitar el puntero la tabla volvió a ser una carpeta.

**Consecuencias.**

- La pregunta diaria de delivery lee 1,65 MB en lugar de 308,60 MB.
- La partición por fecha no sirve a las preguntas por ciudad: 12,39 MB frente a 1,99 MB con partición por ciudad.
- Hay más piezas que operar, y la base del catálogo necesita respaldo.
- Dos copias de la estrella obligan a conciliar las cifras en cada carga.

**Costo de revertir.** Cambiar de motor de consulta cuesta poco, porque los datos están en formatos abiertos. Quitar el almacén también: se reconstruye desde el lago. Abandonar el lakehouse es caro, porque hay que exportar y recargar las tablas y los PDF seguirían necesitando almacenamiento de objetos. Cambiar la columna de partición exige reescribir la tabla.

```{=html}
<div style="page-break-before: always"></div>
```

## Opcional · Airflow: un control que detiene la carga

Completé los pasos 19 a 22 con un cambio en `gold.py`: si algún control queda en `[FALLA]`, el script lanza `SystemExit` y `build_gold` termina en rojo. Para provocar el fallo comparé el total con `t_stg + 1` (por eso el mensaje muestra dos cifras iguales). Los controles corren después de escribir las tablas, así que detienen el DAG pero no deshacen gold; para impedir la publicación habría que controlar antes de escribir.

```
S8 | [FALLA] el total cuadra con silver: $68 241,85 = $68 241,85
S8 | ✗ la tarea 'build_gold' falló → RuntimeError: S8 | ✗ 1 control(es) de gold en [FALLA]: se detiene la carga.
S8 | Estado de la ejecución en Airflow: failed (rojo)
```

![Vista Graph con `build_gold` en rojo.](../evidencia/capturas/09_graph_rojo.png)

![Vista Graph con las tres tareas en verde después de corregir.](../evidencia/capturas/10_graph_verde.png)

## Anexo A · Predicciones

Antes de ejecutar respondí once predicciones. Acerté las de los pasos 9, 15 y 16, quedé a medias en las de los pasos 10 y 17, y fallé las de los pasos 6, 8, 12, 13, 14 y 21.

## Anexo B · Uso de Claude Code

Claude Code me ayudó a completar la práctica según la guía y la rúbrica. Ejecutó los pasos con los scripts de la guía, revisó qué faltaba y lo completó: `partition_city.py`, los cambios de `gold.py`, las capturas y los borradores del análisis, del ADR y del informe.

**Qué corregí y decidí.** Pedí revisar el resultado contra la rúbrica, porque la primera versión solo reproducía la guía, y reescribir la redacción incoherente. En el ADR decidí mantener lakehouse y almacén. No modifiqué a mano el código.
