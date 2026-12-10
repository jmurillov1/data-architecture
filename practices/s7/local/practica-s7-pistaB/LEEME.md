# Práctica S7 · Pista B — archivos de inicio

De las preguntas del negocio a la estrella, en Postgres 16 + Airflow 3.4 + pgweb.

Este zip trae **hechos los pasos 2 a 6** de la guía: las carpetas, la infraestructura y `CLAUDE.md`.
Usted sigue desde el **paso 7**. La guía completa, en texto, está en `GUIA_PASO_A_PASO.md`.

## 1. Descomprimir (no use el Explorador de Windows ni el Finder: se pierden los permisos de los `.sh`)

**Windows (en la terminal Ubuntu de WSL 2; cambie `SU_USUARIO` por su usuario de Windows):**

```bash
sudo apt install -y unzip && cp /mnt/c/Users/SU_USUARIO/Downloads/practica_s7_pistaB_inicio.zip ~ && cd ~ && unzip practica_s7_pistaB_inicio.zip && cd practica-s7-pistaB
```

**Mac:**

```bash
cd ~/Downloads && unzip practica_s7_pistaB_inicio.zip && cd practica-s7-pistaB
```

**Linux** (si su carpeta se llama `Downloads`, use ese nombre):

```bash
cd ~/Descargas && unzip practica_s7_pistaB_inicio.zip && cd practica-s7-pistaB
```

Si al ejecutar un `.sh` aparece `Permission denied`: `chmod +x run.sh create_source.sh`.
Si aparece `/usr/bin/env: 'bash\r'`: `sed -i 's/\r$//' *.sh`.

## 2. Comprobar que todo está en su lugar (pasos 2 a 6)

```bash
ls                                   # airflow  assistant  exercises  source_system  warehouse  + archivos
docker compose config -q && echo "compose.yaml válido"
./run.sh help
```

## 3. Seguir desde el paso 7

| Paso | Comando | Qué pasa |
|---|---|---|
| 7 | `docker compose up -d` y `./run.sh links` | Levanta los 5 contenedores (1–2 min la primera vez) |
| 8 | `./create_source.sh` | Llena el sistema de ventas: 1 878 facturas, 4 708 líneas |
| 9 | `./run.sh airflow-password` | Usuario `admin` y su contraseña para http://localhost:18080 |
| 10–16 | crear los archivos de `airflow/` y `exercises/` según la guía | El DAG crece: extract → transform → load |
| 11, 15, 16 | `./run.sh etl` (o `./run.sh etl 3`) | Dispara `sales_star_etl` |
| 12 · 13 · 14 | `./run.sh grain` · `./run.sh scd` · `./run.sh scd-airflow` | Ejercicios 1 y 2, y el DAG `branch_region_scd` |
| 17 · 18 · 19 | `./run.sh questions` · `./run.sh red-demo` · `./run.sh compare` | Ejercicio 3, control en rojo, tabla final |
| 20 | `./run.sh verify assistant/reference.sql` | Paso opcional con el asistente |
| 21 | `docker compose down` (o `down -v` para borrar los datos) | Apagar |

## Qué hay en la carpeta

```text
practica-s7-pistaB/
├── compose.yaml               los cinco contenedores (paso 3)
├── create_source.sh           crea el sistema de ventas simulado (paso 5)
├── run.sh                     los comandos de la práctica (paso 6)
├── CLAUDE.md                  opcional, para Claude Code (paso 6)
├── LEEME.md                   este archivo
├── GUIA_PASO_A_PASO.md        la guía completa en texto
├── source_system/             01_schema.sql y 02_data.sql (paso 5)
├── warehouse/init/            01_helpers.sql (paso 4)
├── airflow/
│   ├── dags/                  vacía: warehouse.py (10), sales_star_etl.py (11, 15, 16), branch_region_scd.py (14)
│   ├── sql/etl/               vacía: 01_extract (11), 02_transform (15), 03_load_dimensions y 04_load_fact_month (16)
│   ├── sql/scd/               vacía: los scripts del cambio de región (14)
│   └── tools/                 wait_and_show.py y wait_for_dag.py (paso 6)
├── exercises/                 vacía: los ejercicios de clase (12, 13, 17)
└── assistant/                 vacía: el paso opcional con el asistente (20)
```

Los archivos `.gitkeep` solo sirven para que las carpetas vacías viajen en el zip; puede ignorarlos.

## Direcciones

| Servicio | Dirección |
|---|---|
| Airflow | http://localhost:18080 (usuario `admin`, contraseña: `./run.sh airflow-password`) |
| pgweb del almacén | http://localhost:18081 |
| pgweb del sistema de ventas | http://localhost:18082 |
| Postgres fuente / almacén (desde su computadora) | `localhost:15432` (ventas/ventas) · `localhost:15433` (almacen/almacen) |

Requisitos: Docker con Compose v2, unos 4 GB de memoria libres y los puertos 15432, 15433, 18080, 18081 y 18082 libres.
