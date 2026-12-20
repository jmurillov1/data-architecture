# Spec · `architecture` · V1

Estado: **aprobada** el 2026-12-14. Hereda de ../SPEC.md. Depende de: `data-model`.

## 1. Objetivo

Justificar las decisiones y decir dónde dejan de valer. Cubre las piezas 3 y 7, los supuestos y el opcional HEFESTO. Son los criterios que más pesan: almacenamiento (8), supuestos (6) y diagrama (4).

## 2. ADR (`docs/adr/0001-lakehouse-delta.md`, 1 página)

| Campo | Contenido |
|---|---|
| Contexto | 696 289 filas, unos 100 MB, carga mensual, un consumidor principal |
| Decisión | lakehouse con Delta: bronce, plata y oro |
| Alternativa | warehouse en un archivo DuckDB |
| Requisito que la justifica | reprocesar un mes y auditar qué cambió |
| Costo | una dependencia más (`deltalake`), dos salidas que cuadrar (Delta y `gold.duckdb`) |
| Riesgo | archivos pequeños y versiones acumuladas por partición mensual |
| Revertir | oro ya está en DuckDB; habría que rehacer la carga por mes y se pierde el historial |
| La alternativa sería mejor si | el SRI nunca corrigiera meses publicados, o varios usuarios necesitaran SQL concurrente |

**Que el SRI corrija meses es un supuesto sin verificar**, y el ADR lo dice en la decisión, no solo al final. Las cifras de costo (tamaño en disco y número de archivos) se miden sobre lo construido.

## 3. Diagramas (`docs/diagrams/`)

Flowchart de Mermaid con los niveles de C4:

- `context.mmd`: el analista, el sistema y las fuentes (SRI, INEC).
- `containers.mmd`: fuentes → bronce → plata → oro → consultas, con `gold.duckdb`, controles, Postgres, Airflow y MCP.

Las líneas punteadas son los controles. Postgres, Airflow y MCP se añaden al diagrama cuando existan.
Cada caja existe en el código. Las imágenes se generan con `npx -y @mermaid-js/mermaid-cli@11.12.0 -i containers.mmd -o containers.png -s 3 -b white`.

## 4. Supuestos

Lista única en el ADR, cada uno con lo que se rompe si es falso. Parte de los supuestos de `SPEC.md` y de las fichas.

## 5. HEFESTO (anexo)

| Paso | De dónde sale |
|---|---|
| 1. Requerimientos | preguntas, indicadores y perspectivas |
| 2. Análisis de la fuente | fichas, correspondencias y nivel de granularidad |
| 3. Modelo lógico | estrella, dimensiones, hechos y uniones |
| 4. Integración de datos | carga inicial y actualización mensual |

Antes de escribirlo se confirma la estructura de la metodología con el material del curso o su fuente original.

## 6. Límites

- **Siempre:** el diagrama se actualiza si cambia lo construido.
- **Preguntar antes:** cambiar la decisión del ADR.
- **Nunca:** presentar un supuesto como verificado o dibujar algo que no existe.

## 7. Éxito

- [ ] El ADR cabe en una página y tiene los ocho campos con datos de este caso. (Borrador escrito; falta la validación.)
- [x] Los dos diagramas renderizan y coinciden con el código.
- [x] Cada supuesto tiene su consecuencia.
- [ ] HEFESTO muestra los cuatro pasos.

## Fuera de alcance

Niveles C4 de componentes y código, y diagramas de despliegue en la nube.
