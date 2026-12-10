# Práctica S8 · el lakehouse por dentro (RustFS + Lakekeeper + Postgres + DuckDB + Airflow)

## Arquitectura
- storage (RustFS 1.0.7, S3 compatible). Buckets:
  - fuente: la fuente simulada (loader/source/make_source.py). No es parte del lago.
  - lake: el data lake. landing/<sistema>/<entrega>/ (como llegó; ingest.py) y curated/delivery/events/event_date=…/ (partition.py).
  - lakehouse: tablas Iceberg, una carpeta por tabla: <capa>/<tabla>/data/ y metadata/.
- catalog (Lakekeeper 0.15.1): catálogo de tablas Iceberg REST, con su base catalog_db. Guarda, por cada tabla,
  el puntero a su metadata.json actual. Warehouse de Iceberg «lakehouse» → s3://lakehouse/.
  No es un catálogo de datos (capa de contexto: OpenMetadata, DataHub, S10).
- warehouse (Postgres 17) + pgweb: el almacén clásico, esquemas staging y marts, para comparar.
- loader: Python 3.12 + DuckDB 2.0.1 + pyiceberg 0.12. Scripts en loader/, ejecutados con ./run.sh.
- airflow (perfil airflow): imagen propia (airflow/Dockerfile: apache/airflow:3.4.0 + DuckDB 2.0.1 + pyiceberg,
  con las extensiones de DuckDB instaladas al construir). DAG lakehouse_medallion: ingest_and_bronze → build_silver → build_gold.

## Capas
- bronze: facturas, factura_lineas, sucursales, clientes, productos, cambio_region (+ _source_file, _loaded_at).
- silver: stg_ (una fuente: renombra, tipa, deduplica, sin uniones) y int_ventas_por_linea (une tres stg_).
- gold: dim_fecha, dim_cliente, dim_producto, dim_sucursal (SCD 2 por fecha efectiva), fct_ventas, agg_ventas_region.

## Reglas de código
- Código en inglés (archivos, funciones, variables, tareas); comentarios y mensajes en español (usted).
- Nombres del curso para las tablas (los de arriba). No los traduzca.
- Cada script empieza con un encabezado que dice qué hace y cómo se usa, y se puede repetir.
- Las líneas que el usuario debe leer empiezan con «S8 |»; los controles imprimen [PASA] o [FALLA].
- Dentro de la red de Compose: storage:9000, catalog:8181, warehouse:5432; desde la computadora, puertos 19xxx.
- DuckDB 2.0: consuma cada resultado (fetchall) antes de otra consulta en la misma conexión.
- No invente datos ni cifras. Si falta algo, pregunte.

## Cifras que deben salir
- Fuente: facturas 1 875 + 7 (reenvío); 6 000 000 de eventos de delivery en un archivo.
- Partición: el 30 de noviembre, 199 824 eventos; 309 MB (select *) → 54 MB (2 columnas) → 1,65 MB (partición).
- bronze.facturas 1 882 filas, 4 duplicadas, $68 382,20; silver.stg_facturas 1 878, $68 241,85.
- int_ventas_por_linea y fct_ventas 4 708; estrella 638 · 31 · 6 · 6 · 4 708; ventas 2025 $38 683,75 (1 071 facturas).
- 2025 por región: Sierra $24 988,20 · Costa $13 695,55. stg_sucursales: 2 snapshots (Sierra → Costa).

## Términos (los mismos de la guía y de las láminas)
- data warehouse (almacén de datos): Tablas con tipos y SQL; el motor y el almacenamiento vienen juntos. Analogía: un supermercado.
- data lake (lago de datos): Archivos de cualquier forma en almacenamiento de objetos; el esquema se aplica al leer. Analogía: una bodega.
- lakehouse: Lago + formato de tabla + catálogo de tablas: archivos abiertos con transacciones y versiones.
- data swamp (pantano de datos): Un lago sin metadatos ni dueños: nadie sabe qué hay ni qué vale.
- schema-on-write (esquema al escribir): La tabla existe con sus tipos antes de cargar; lo que no cumple, no entra.
- schema-on-read (esquema al leer): Se guarda primero; la estructura se aplica al consultar, y cada lector la interpreta.
- object storage (almacenamiento de objetos): Guarda archivos con una ruta, barato, con la API de S3. Aquí: RustFS.
- bucket: El contenedor de nivel superior de un almacenamiento S3; las «carpetas» son prefijos de la ruta.
- source system (sistema fuente): Donde nacen los datos; no es parte del lago.
- ingestion (ingesta): Copiar de la fuente al almacenamiento propio, sin transformar.
- landing (zona de aterrizaje): Cada entrega tal como llegó; muchos equipos la unen con bronze en una zona raw.
- partitioning (partición): Guardar filas en carpetas según una columna: event_date=2026-11-30/.
- partition pruning (poda): Saltar las carpetas que el filtro descarta.
- small files problem: Demasiados archivos pequeños por partir por una columna de muchos valores.
- Hive-style (estilo Hive): Carpetas que llevan la columna y su valor en el nombre: event_date=2026-11-30/.
- medallion (bronze, silver, gold): Capas con contrato: lo que llegó; tipado y sin duplicados; respuestas del negocio.
- stg_ (staging): Un modelo por fuente: renombra, tipa, deduplica; sin uniones.
- int_ (intermediate): Combina varios stg_ en un bloque reutilizable, todavía no para el consumidor.
- mart: Una tabla de gold que responde una pregunta del negocio, como agg_ventas_region.
- table format (formato de tabla): Iceberg, Delta, DuckLake: qué archivos forman la tabla y en qué versión.
- metadata.json: La raíz de una tabla Iceberg en una versión: esquema, snapshots y cuál es el actual.
- snapshot (instantánea): La foto de la tabla después de un commit.
- manifest (manifiesto): Un .avro que lista archivos de datos con filas y mín./máx. por columna.
- merge-on-read (mezclar al leer): Un UPDATE no reescribe el archivo: agrega un archivo de borrado y uno nuevo, y el motor los junta al leer.
- delete file (archivo de borrado): Un archivo que marca qué filas de otro archivo ya no valen (-deletes.parquet).
- commit: Una escritura que se confirma entera o no se confirma: deja un snapshot y un metadata.json nuevo.
- purge: Borrar una tabla del catálogo Y sus archivos; sin purge, los archivos quedan en el bucket.
- STS (credenciales temporales): Claves de corta duración que un catálogo puede entregar a cada lector; aquí está apagado.
- table catalog (catálogo de tablas): Dónde está el metadata.json actual de cada tabla. Aquí: Lakekeeper; también Polaris, Glue, Unity.
- data catalog / context layer (catálogo de datos / capa de contexto): Qué significa cada tabla, de quién es, su linaje y su clasificación: OpenMetadata, DataHub (S10).
- time travel: Leer la tabla como estaba en un snapshot: «¿qué decía la tabla?».
- SCD 2: Versiones del negocio con fecha efectiva en la dimensión: «¿qué era verdad en el negocio?».
- profile (perfil de Compose): Un grupo de servicios que se levanta junto: demo y airflow.
- named volume (volumen con nombre): Donde Docker guarda los datos aparte del contenedor: down los conserva; down -v los borra.
