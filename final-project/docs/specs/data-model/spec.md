# Spec · `data-model` · V1

Estado: **aprobada** el 2026-12-14. Hereda de ../SPEC.md. Depende de: `ingestion`.

## 1. Objetivo

Convertir bronce en una estrella que responda las cinco preguntas con cifras que cuadren con la fuente. Cubre las piezas 4 (no duplicar) y 5, y el opcional de historial de Delta.

### Decisiones

| Tema | Decisión | Motivo |
|---|---|---|
| Dinero sin cantón | miembro `Sin ubicar` (`canton_code` 0000) | oro cuadra con la fuente y la diferencia se ve |
| Historia | población tipo 2 con versiones 2025 y 2026 | los hechos de 2025 usan la población de 2025 |
| Versión anterior | corrección simulada de marzo, rotulada como simulada | no hay una corrección real disponible |
| Salida | Delta como capa oficial y `gold.duckdb` exportado | MCP y las consultas leen un solo archivo |

## 2. Capas e interfaz

| Capa | Regla |
|---|---|
| bronce | llega de `ingestion`; no se modifica aquí |
| plata | solo lee bronce: tipos correctos y `canton_code` resuelto |
| oro | solo lee plata: estrella |

**`silver/collection`** (Delta, partición `month`): `year`, `month`, `tax_group`, `tax_subgroup`, `tax_name`, `large_taxpayer`, `activity_code`, `taxpayer_type`, `reported_province`, `reported_canton`, `canton_code`, `amount DECIMAL(18,4)`.

**Conciliación:** nombre normalizado (mayúsculas, sin tildes) contra el DPA, más `seeds/canton_aliases.csv`. La provincia reportada solo desempata `BOLÍVAR` y `OLMEDO`; si no sirve, `0000`. `NO TIENE` y `VERIFICAR` van a `0000`.

### Estrella

**Grano:** una fila por mes, cantón, impuesto, tipo de contribuyente, gran contribuyente y sección CIIU.

| Tabla | Clave | Atributos |
|---|---|---|
| `fct_tax_collection` (partición `month`) | las de las dimensiones | `amount` |
| `dim_canton` | `canton_sk` (cantón + año de proyección) | `canton_code`, `canton_name`, `province_code`, `province_name`, `population`, `projection_year`, `valid_from`, `valid_to`, `is_current` |
| `dim_tax` | `tax_sk` (nombre del impuesto) | `tax_group`, `tax_subgroup`, `tax_name` |
| `dim_taxpayer` | `taxpayer_sk` (tipo, gran contribuyente, sección) | `taxpayer_type`, `large_taxpayer`, `activity_code` |
| `dim_month` | `month_sk` | `year`, `month`, `month_name`, `quarter` |

| Atributo | Historia | Motivo |
|---|---|---|
| `dim_canton.population` | tipo 2 | el per cápita usa la población del año del hecho |
| `dim_canton.canton_name`, `province_name` | tipo 1 | correcciones de escritura |
| `dim_tax.tax_group`, `tax_subgroup` | tipo 1 | interesa la clasificación vigente |
| `dim_taxpayer`, `dim_month` | sin historia | son combinaciones de códigos y calendario |

`Sin ubicar` no tiene población: queda fuera del per cápita.

**Población del cantón:** se toma la fila `Total` de la hoja 3.1 del INEC. La hoja trae además una fila por edad (de 0 a 99 y `100 y más`), así que sumar todas las filas la duplica.

Plata y oro, igual que bronce, no escriben un mes cuyo contenido no cambió.

## 3. Versión anterior (Delta)

1. Cargar marzo original hasta oro.
2. Recargar marzo con `data/simulated/sri_2025_03_correction.csv.gz`.
3. Consultar la versión anterior y la actual de `fct_tax_collection` y mostrar la diferencia.
4. Recargar el original, para que las respuestas usen datos reales.

## 4. Comandos

```bash
uv run python -m pipeline.run                    # bronce, plata y oro
uv run python -m pipeline.run --layer gold --month 3
uv run python -m checks.run --layer silver
uv run python -m checks.run --layer gold
uv run python -m pipeline.time_travel            # la demostración
```

## 5. Archivos

`pipeline/silver.py`, `pipeline/gold.py`, `pipeline/time_travel.py`, `seeds/canton_aliases.csv`, `checks/silver.sql`, `checks/gold.sql`, `data/simulated/`. El lago se genera en `lake/`, fuera de git.

## 6. Controles (antes del código)

| Id | Pasa si | Caso que lo pone en rojo |
|---|---|---|
| M1 | filas de plata = filas de bronce | filtrar un mes en plata |
| M2 | suma de oro = suma de plata = 21 500 870 934,42 | un `join` que pierde filas |
| M3 | una sola versión vigente por `canton_code` | marcar las dos versiones como vigentes |
| M4 | 0 duplicados en el grano de la tabla de hechos | duplicar una fila |
| M5 | dinero en `Sin ubicar` ≤ 0,5 % | quitar el alias de `QUITO` |
| M6 | todo hecho tiene su fila en las cuatro dimensiones | borrar un cantón de la dimensión |
| M7 | `gold.duckdb` suma lo mismo que Delta, por mes | exportar antes de recargar |
| M8 | entre las dos versiones solo cambia marzo | corregir también abril |
| M9 | la población de cada cantón es igual a la suma de sus edades | sumar también la fila `Total` |

## 7. Límites

- **Siempre:** dinero en `DECIMAL(18,4)`; el grano se comprueba antes de cargar oro.
- **Preguntar antes:** cambiar el grano o el umbral de M5.
- **Nunca:** presentar la corrección simulada como real.

## 8. Éxito

- [x] M1 a M9 en verde y vistos en rojo (`checks.red_cases_model`).
- [x] Las dos versiones de marzo muestran cifras distintas.
- [x] Una segunda ejecución completa no escribe nada.

## Fuera de alcance

Parroquias, jerarquía de actividades CIIU y años distintos de 2025.

## Abierto

- Verificado el 2026-12-14: el INEC y el DPA tienen los mismos 221 códigos de cantón.
- Verificado el 2026-12-14: `deltalake` 1.7.0 guarda `DECIMAL(18,4)` y DuckDB lee versiones anteriores.
- Límite: las dos versiones de población salen de la misma revisión del INEC y la dimensión se reconstruye entera; no detecta cambios entre revisiones.
