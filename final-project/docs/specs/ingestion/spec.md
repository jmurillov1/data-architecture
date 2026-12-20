# Spec · `ingestion` · V1

Estado: **aprobada** el 2026-12-14. Hereda de ../SPEC.md. Depende de: nada.

## 1. Objetivo

Llevar las tres fuentes a bronce de forma repetible, sin perder ni duplicar filas, y dejar escrito qué se sabe de cada una. Cubre la pieza 2 (fichas) y la parte de carga de la pieza 4.

### Decisiones

| Tema | Decisión | Motivo |
|---|---|---|
| Carga del SRI | por mes, simulando entregas mensuales con la columna `MES` | el SRI publica cada mes |
| Recarga de un mes | reemplaza la partición; la versión anterior queda en el historial de Delta | repetir no duplica y una corrección se puede auditar |
| Mes sin cambios | si el hash del contenido es igual al cargado, no se escribe | la segunda ejecución deja el destino idéntico, sin versión nueva |
| Columnas distintas al contrato | se detiene el mes completo | es un cambio de esquema, no un dato malo |
| Fila que incumple | va a `bronze/rejected_rows` con su motivo; el resto entra | una fila mala no deja el mes fuera de plazo |
| INEC (DPA y población) | carga completa | se publican poco y son pequeñas |
| Datos del notebook | siempre la copia de `data/backup/` | las cifras no cambian si la fuente publica otra versión |
| Origen | archivo o Postgres tras la misma interfaz | el notebook no necesita Docker y Airflow lee de Postgres |

## 2. Interfaz

```python
read_month(source, month: int) -> table      # columnas originales, todo en texto
load_month(month: int, source) -> LoadResult  # received, accepted, rejected, written
load_reference() -> LoadResult                # DPA y población
```

`source` es `FileSource` o `PostgresSource`. Las dos devuelven el mismo texto para el mismo mes.

Tablas que produce, y que `data-model` puede leer:

| Tabla Delta | Contenido |
|---|---|
| `bronze/sri_collection` | las 11 columnas originales en texto, más `_source_file`, `_month`, `_loaded_at`, `_content_sha256`; particionada por `_month` |
| `bronze/dpa_canton` | hoja CANTONES en texto |
| `bronze/inec_population` | hoja 3.1 en texto |
| `bronze/rejected_rows` | fuente, `_month`, fila original y motivo |

## 3. Contrato del SRI (`contracts/sri.yml`)

- Exactamente 11 columnas: `ANIO`, `MES`, `GRUPO_IMPUESTO`, `SUBGRUPO_IMPUESTO`, `IMPUESTO`, `GRAN_CONTRIBUYENTE`, `CODIGO_OPERA_FAMILIA`, `TIPO_CONTRIBUYENTE`, `PROVINCIA`, `CANTON`, `VALOR_RECAUDADO`.
- Todas obligatorias.
- `ANIO` = 2025; `MES` entre `01 Enero` y `12 Diciembre`.
- `GRAN_CONTRIBUYENTE` en `NO`, `S`, `G`, `Q`.
- `TIPO_CONTRIBUYENTE` en `PERSONAS NATURALES`, `SOCIEDADES`, `NO TIENE`.
- `VALOR_RECAUDADO`: número con coma decimal, mayor o igual a 0.
- `CODIGO_OPERA_FAMILIA`: sin lista cerrada, solo obligatorio.

Los contratos de DPA y población (`contracts/dpa.yml`, `contracts/population.yml`) exigen las columnas usadas, código de cantón de 4 dígitos y población entera no negativa.

## 4. Respaldo (`data/backup/`)

| Archivo | Contenido |
|---|---|
| `sri_2025.csv.gz` | el CSV completo, sin transformar (8,7 MB) |
| `dpa_2022.xlsx` | el clasificador original |
| `inec_population.csv.gz` | extracto de la hoja 3.1; el original pesa 56 MB |
| `README.md` | por archivo: institución, licencia, URL, fecha y SHA-256 |

El hash se verifica antes de leer.

## 5. Fichas

`docs/source-sheets/sri.md`, `dpa.md` y `population.md`, con la skill `source-assessment`. Cada una declara tipo, patrón, volumen, clave natural, columna de cambio, tipo de borrado y atributos que cambian, con su marca. El archivo del SRI no tiene columna de cambio: la corrección de un mes solo se detecta comparando el contenido.

## 6. Comandos

```bash
uv run python -m pipeline.run --layer bronze              # los 12 meses
uv run python -m pipeline.run --layer bronze --month 3    # un mes
uv run python -m pipeline.run --layer bronze --source postgres
uv run python -m checks.run --layer bronze
```

## 7. Archivos

`pipeline/sources.py`, `pipeline/bronze.py`, `pipeline/contracts.py`, `pipeline/config.py`, `pipeline/run.py`, `contracts/*.yml`, `checks/bronze.sql`, `data/backup/`.

## 8. Controles (antes del código)

| Id | Pasa si | Caso que lo pone en rojo |
|---|---|---|
| I1 | por mes, recibidas = aceptadas + rechazadas | quitar una fila de bronce |
| I2 | bronce suma 696 289 filas con la fuente actual | cargar 11 meses |
| I3 | segunda carga: misma versión de Delta, conteo y hash | desactivar la comparación de hash |
| I4 | una fila con valor no numérico termina en rechazadas | lote roto en `checks/fixtures/` |
| I5 | una columna de más detiene el mes y no escribe nada | lote roto en `checks/fixtures/` |
| I6 | archivo y Postgres dan el mismo hash por mes | alterar un valor en Postgres |

I6 solo corre cuando hay Postgres.

## 9. Límites

- **Siempre:** bronce guarda texto, sin corregir valores.
- **Preguntar antes:** relajar un contrato.
- **Nunca:** descargar por HTTP sin cifrar, concatenar datos en SQL, guardar credenciales en el repo.

## 10. Éxito

- [x] I1 a I5 en verde y vistos en rojo (`checks.red_cases`).
- [x] Un mes carga en menos de 2 minutos (cerca de 1 s).
- [x] Las tres fichas tienen marca y evidencia en cada campo.

## Fuera de alcance

Descarga automática programada de las fuentes y años distintos de 2025.

## Abierto

- Verificado el 2026-12-14: URL oficiales en `data/backup/README.md`.
- Verificado el 2026-12-14: `predicate` reemplaza solo el mes. Una fila sin un `MES` admitido detiene la carga, porque no se puede asignar a ningún mes; un mes con todas sus filas inválidas, también.
