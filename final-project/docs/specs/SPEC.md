# Spec: lakehouse de recaudación por cantón · V1

Estado: **aprobada** el 2026-12-14. Fecha: 2026-12-14. Entrega: 2026-12-17.

## Supuestos

Corregirlos antes de aprobar. Ninguno está verificado.

| # | Supuesto | Si es falso |
|---|---|---|
| 1 | El usuario es un analista de planificación de un gobierno provincial | cambian las preguntas |
| 2 | El SRI publica cada mes antes del día 20 del mes siguiente (única observación: un día 17) | cambia el plazo de frescura |
| 3 | El SRI puede corregir meses ya publicados | el historial de Delta pierde su motivo principal y el warehouse sería mejor |
| 4 | Las entregas mensuales se pueden simular partiendo el archivo anual por `MES` | la prueba de carga incremental no representa la fuente real |
| 5 | El cantón del SRI es fiable y su provincia no | la recaudación por provincia sale mal atribuida |
| 6 | El enlace del notebook es el repo de GitHub, con botón «Abrir en Colab» | hay que publicar en Colab |

## 1. Objetivo

Comparar la recaudación de impuestos 2025 entre cantones y provincias, ajustada por población, y demostrar con controles que las cifras son correctas. Es el proyecto final del curso: se califican las decisiones y su verificación.

Es una sola capacidad (un pipeline con un consumidor), así que no se divide en módulos.

### Preguntas de negocio

1. ¿Cuáles son los 10 cantones con mayor recaudación per cápita en 2025?
2. ¿Qué parte de la recaudación de cada provincia aportan los grandes contribuyentes?
3. ¿Cómo evolucionan mes a mes el IVA y el Impuesto a la Renta?
4. En los cantones de Azuay y Cañar, ¿cuánto recaudan las sociedades frente a las personas naturales?
5. ¿Cuánto dinero no se puede ubicar en un cantón del DPA, y por qué?

### Requisito no funcional

El mes M está en oro el día 20 del mes M+1 a las 08:00, y cargar un mes (51 000 a 64 000 filas) tarda menos de 2 minutos.

## Fuentes y lo que ya se sabe de ellas

Las rutas de la tabla parten de la raíz del repo y son el origen de la copia de `data/backup/`, que es la que lee el pipeline.

| Fuente | Archivo | Carga |
|---|---|---|
| Recaudación SRI 2025 | `classworks/s3/sri_recaudacion_2025.csv` (`\|`, latin1, coma decimal) | incremental por mes |
| Clasificador DPA 2022, hoja CANTONES | `practices/c/CODIFICACION_2022.xlsx` | completa |
| Proyecciones de población INEC Rev. 2024, hoja 3.1 (años 2010 a 2035) | `practices/c/Tabulados_Estimacion_Proyeccion_v2.xlsx` | completa |

Verificado con consulta el 2026-12-14 sobre el archivo actual:

- 696 289 filas, 12 meses, sin nulos ni valores negativos, total 21 500 870 934,42.
- El grano (mes, provincia, cantón, impuesto, tipo, gran contribuyente, familia) no tiene duplicados.
- El cantón trae 221 nombres distintos y el DPA 221 cantones, pero 8 nombres no coinciden: `QUITO`, `ORELLANA`, `PUEBLO VIEJO`, `LIMON - INDANZA`, `ALFREDO BAQUERIZO MORENO`, `RIO VERDE`, `NO TIENE` y `VERIFICAR`. Juntos son el 47,4 % del dinero, casi todo Quito.
- La provincia no corresponde al cantón en 64 059 filas (0,05 % del dinero).
- `GRAN_CONTRIBUYENTE` no es sí/no: `NO`, `S` (nacional), `G` (zonal 8), `Q` (zonal 9). `CODIGO_OPERA_FAMILIA` es la sección CIIU.
- El DPA tiene dos nombres de cantón repetidos en provincias distintas: `BOLÍVAR` y `OLMEDO`.

## 2. Modelo y arquitectura

Lakehouse Delta en tres capas:

| Capa | Regla |
|---|---|
| Bronce | el archivo tal como llegó, en texto, con `_source_file`, `_month`, `_loaded_at` y hash |
| Plata | tipos correctos y `cod_canton` conciliado; solo lee bronce; conserva la provincia que reportó el SRI |
| Oro | estrella lista para las preguntas; solo lee plata |

**Conciliación:** por nombre de cantón normalizado (mayúsculas, sin tildes). La provincia sale del DPA. Las equivalencias van en `seeds/canton_aliases.csv`. La provincia del SRI solo desempata `BOLÍVAR` y `OLMEDO`; si no sirve, la fila queda sin ubicar. `NO TIENE` y `VERIFICAR` quedan sin ubicar y se cuentan.

Los nombres de archivos, código, tablas y columnas propias van en inglés; los documentos y el PDF, en español. En oro las capas se llaman `bronze`, `silver` y `gold`.

**Grano de `fct_tax_collection`:** una fila por mes, cantón, impuesto, tipo de contribuyente, gran contribuyente y sección CIIU, con el valor recaudado sumado.

**Dimensiones:** `dim_canton`, `dim_tax`, `dim_taxpayer`, `dim_month`.

| Atributo | Historia | Motivo |
|---|---|---|
| Población del cantón | tipo 2, versiones 2025 y 2026 | el per cápita usa la población del año del hecho |
| Nombre y provincia del cantón | tipo 1 | correcciones de escritura |
| Grupo del impuesto | tipo 1 | se quiere la clasificación vigente |

Los contratos en `contracts/<source>.yml` detienen la carga si cambian columnas, tipos, obligatorias o valores admitidos.

## Tecnología

Python 3.12. Versiones resueltas en PyPI el 2026-12-14, sin instalar ni probar juntas: `duckdb 2.0.1`, `deltalake 1.7.0`, `pandas 3.1.2`, `openpyxl 3.1.5`, `great-expectations 1.25.0`, `nbconvert 7.18.0`, `ipykernel 7.4.0`. La compatibilidad del servidor MCP con DuckDB 2 está por comprobar. Airflow, Postgres y sus imágenes se fijan al hacer `docker/`.

## 3. Comandos

Aún no existe lo que ejecutan.

```bash
uv sync
uv run python -m pipeline.run                # carga los 12 meses
uv run python -m pipeline.run --month 3       # carga o recarga un mes
uv run python -m checks.run               # controles; sale con error si alguno falla
uv run jupyter nbconvert --to notebook --execute final_project.ipynb --output /tmp/prueba.ipynb
docker compose -f docker/compose.yaml up -d  # opcional: Postgres y Airflow
delivery/build.sh                             # informe .docx; el PDF se exporta a mano
```

## 4. Estructura

```
docs/                specs/, plan.md, source-sheets/, adr/, diagrams/, notes/
pipeline/            lógica compartida por el notebook y el DAG
contracts/           un YAML por fuente
checks/              checks.sql y suite de Great Expectations
seeds/               equivalencias de cantón
data/backup/         copia comprimida de las fuentes, con atribución
docker/              Postgres, Airflow y el DAG
delivery/            fuente del PDF
evidence/screenshots/
final_project.ipynb
```

## 5. Estilo

SQL en DuckDB, nombres en inglés y `snake_case`, funciones cortas y parámetros en vez de concatenar.

```python
def month_total(con: duckdb.DuckDBPyConnection, month: int) -> Decimal:
    return con.execute("SELECT sum(amount) FROM silver WHERE month = ?", [month]).fetchone()[0]
```

El dinero se guarda como `DECIMAL(18,4)`, no como `float`.

## 6. Pruebas

Los controles se escriben y se confirman en git antes del pipeline, fallan sin él y pasan con él.

| Control | Pasa si |
|---|---|
| Filas por capa | recibidas = bronce + rechazadas, y bronce = plata |
| Cuadre | suma de plata = suma de oro |
| Cuadre con la fuente | total por mes = total del CSV |
| Grano | 0 duplicados en `fct_tax_collection` |
| Historia | una sola versión vigente por `cod_canton` |
| Conciliación | dinero sin ubicar ≤ 0,5 % |

Además: doble carga (conteo, suma y hash iguales) y un lote roto que Great Expectations rechaza.

## Límites

- **Siempre:** las reglas de `AGENTS.md`; correr los controles antes de dar algo por hecho.
- **Preguntar antes:** cambiar el grano, subir datos al repo, sumar dependencias, commit y todo lo que salga de este equipo.
- **Nunca:** inventar evidencia o capturas, relajar un control para que pase, subir secretos o material del docente, hacer push.

## Criterios de éxito

- [ ] Bronce tiene 696 289 filas y oro suma 21 500 870 934,42.
- [ ] Los seis controles pasan y cada uno se ha visto fallar.
- [ ] Recargar un mes deja el mismo conteo, suma y hash.
- [ ] Las 5 preguntas tienen respuesta con su consulta.
- [ ] El notebook corre de principio a fin en Colab desde cero.
- [ ] Las 7 piezas cumplen el nivel «completo» de la skill `review-delivery` (40/40).
- [ ] Los 7 opcionales tienen captura con su leyenda (+23).
- [ ] El PDF tiene 10 páginas como máximo sin anexos.

## Fuera de alcance (V2)

- Recaudación de otros años: el enunciado no la exige.
- Parroquias: el SRI no las trae.
- Tableros y nube: no se califica la infraestructura adicional.
- Plataforma dbt de las skills del curso: dbt no está en el enunciado.

## Preguntas abiertas

1. Resuelta: se incluye una copia comprimida de las fuentes en `data/backup/`, con atribución. El pipeline lee siempre esa copia.
2. La URL de descarga directa del CSV del SRI está por verificar.
3. ¿El docente espera dbt? Se asume que no.
