# Práctica S8 · el lakehouse por dentro (Docker)

**Siga la guía paso a paso:** la página web de la práctica, o `GUIA_PASO_A_PASO.md` (el mismo contenido, en texto).

## Qué hay aquí

| Archivo o carpeta | Qué es |
|---|---|
| `compose.yaml` | Los contenedores, en dos perfiles: `demo` y `airflow` |
| `run.sh` | Un comando por paso: `./run.sh help` |
| `loader/` | La imagen de herramientas (`Dockerfile`), las conexiones (`common.py`), la fuente simulada (`source/`), los scripts de cada paso y `show.py` para mirar |
| `warehouse/init/` | Crea los esquemas `staging` y `marts` del almacén al nacer |
| `airflow/` | El DAG `lakehouse_medallion` y las ayudas para seguirlo desde la terminal |
| `CLAUDE.md` | Las reglas del proyecto, para Claude Code |

## Enlaces (`./run.sh links`) y contraseñas (`./run.sh credentials`)

| Qué | Dónde |
|---|---|
| Almacenamiento S3 (RustFS) | http://localhost:19001/rustfs/console/ · `admin_s8` / `secreto_s8` |
| Catálogo de tablas (Lakekeeper) | http://localhost:19181/ui |
| Almacén (pgweb) | http://localhost:19081 |
| Airflow (perfil airflow) | http://localhost:19080 · `admin` · `./run.sh credentials` |

## Los pasos

| Paso | Qué | Comando |
|---|---|---|
| 1 | Instalar Docker y descargar las imágenes | `docker --version && docker compose version` · `docker pull rustfs/rustfs:1.0.7 && docker pull quay.io/lakekeeper/catalog:v0.15.1 && docker pull postgres:17-alpine && docker pull sosedoff/pgweb:0.16.2 && docker pull python:3.12-slim` |
| 2 | Abrir el paquete de inicio | `mkdir -p practica-s8-lakehouse/{loader/source,warehouse/init,airflow/dags,airflow/tools} && cd practica-s8-lakehouse` |
| 3 | compose.yaml: servicios, perfiles, volúmenes y healthchecks |  |
| 4 | El loader: la imagen de herramientas y sus conexiones |  |
| 5 | run.sh, show.py y CLAUDE.md |  |
| 6 | Levantar el perfil demo | `chmod +x run.sh && ./run.sh up demo` · `docker compose --profile demo ps -a --format '{{.Service}}\t{{.State}}'` |
| 7 | Entrar en las tres interfaces | `./run.sh links` · `./run.sh credentials` |
| 8 | La fuente simulada: mirarla antes de ingerir | `./run.sh source` · `./run.sh show-source` |
| 9 | La ingesta: de la fuente a la landing del lago | `./run.sh ingest` · `./run.sh show-lake` |
| 10 | Partición: una carpeta por día, y cuánto se lee | `./run.sh partition` |
| 11 | El catálogo de tablas: un warehouse que apunta a un bucket | `./run.sh catalog` |
| 12 | Bronze: lo que llegó, como tablas Iceberg | `./run.sh bronze` · `./run.sh sql "select factura_id, fecha, total, regexp_extract(_source_file, 'ventas/(.*)', 1) as archivo from lh.bronze.facturas where factura_id in (select factura_id from lh.bronze.facturas group by 1 having count(*) > 1) order by 1, 4"` |
| 13 | Mirar el catálogo de tablas en Lakekeeper |  |
| 14 | Silver: modelos stg_ e int_, y dos snapshots | `./run.sh silver` · `./run.sh show-table silver.stg_sucursales` |
| 15 | Gold: la estrella y un agregado, con controles | `./run.sh gold` · `./run.sh sql "select anio, trimestre, region, facturas, ventas from lh.gold.agg_ventas_region where anio = 2025 order by 2, 3"` |
| 16 | Time travel no es SCD 2 | `./run.sh time-travel` · `./run.sh sql "select sequence_number, snapshot_id, timestamp_ms from iceberg_snapshots(lh.silver.stg_sucursales) order by 1"` |
| 17 | Sin catálogo de tablas, la tabla vuelve a ser una carpeta | `./run.sh forget bronze.facturas` · `./run.sh register bronze.facturas` |
| 18 | El almacén clásico, para comparar | `./run.sh warehouse` · `./run.sh show-warehouse` |
| 19 | Levantar Airflow y entrar | `./run.sh up airflow` · `./run.sh credentials` |
| 20 | El DAG, versión 1: solo la ingesta | `./run.sh dag` |
| 21 | El DAG, versión 2: build_silver recibe un valor por XCom | `./run.sh dag` |
| 22 | El DAG, versión 3: build_gold, >> y params | `./run.sh dag` · `./run.sh dag '{"pause_seconds": 15}'` |
| 23 | La tabla final: qué cuesta y qué responde cada decisión | `./run.sh final` |
| 24 | Apagar: conservar o borrar los datos | `./run.sh down` · `./run.sh down -v` |
