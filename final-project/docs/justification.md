# Sustento del proyecto

Fecha: 2026-12-14. Estado: specs, planes y tareas aprobados. Construidos bronce, plata, oro, las preguntas, el ADR y los diagramas; con el notebook y el borrador del informe; faltan las capturas, la validación, la revisión de seguridad y los demás opcionales.

## Qué se logra

Una arquitectura de datos pequeña que responde cuánto recauda cada cantón del Ecuador en impuestos, en total y por habitante, y que permite comprobar que la cifra es correcta.

El usuario es un analista de planificación de un gobierno provincial (supuesto). Hoy tendría un archivo de 696 289 filas con nombres de cantón que no coinciden con la codificación oficial y sin población para comparar.

## Cómo cumple el objetivo

El enunciado pide diseñar y construir una arquitectura pequeña, warehouse o lakehouse, a partir de al menos una fuente, y justificar y verificar cada decisión.

| Exigencia | Cómo se cumple |
|---|---|
| Elegir warehouse o lakehouse | lakehouse con Delta, justificado en un ADR |
| Al menos una fuente | tres: SRI, DPA e INEC |
| Conciliar las fuentes | por cantón: nombre del SRI → código DPA → población del INEC |
| Construir con Python y DuckDB | pipeline y notebook, sin Docker obligatorio |
| Justificar y verificar | controles escritos antes del código y vistos fallar |

## Las siete piezas y la rúbrica

| Criterio | Pts | Qué lo sustenta | Módulo |
|---|---|---|---|
| Fuente entendida | 6 | fichas con marca y evidencia por campo | `ingestion` |
| Decisión de almacenamiento | 8 | ADR con alternativa, requisito, costo, riesgo y reversión | `architecture` |
| Ingesta y modelo | 8 | carga por mes sin duplicar, grano, estrella, SCD y capas | `ingestion`, `data-model` |
| Verificación | 8 | controles, cinco preguntas y error real del asistente | `verification` |
| Diagrama | 4 | contexto y contenedores en Mermaid | `architecture` |
| Supuestos y frontera | 6 | cada supuesto con lo que rompe y cuándo ganaría el warehouse | `architecture` |

La pieza 1 (caso, preguntas y requisito medible: cargar un mes en menos de 2 minutos) está en `specs/SPEC.md`.

## Opcionales (+23, máximo 63)

HEFESTO (3), Airflow (4), Docker y Postgres (4), MCP (3), historial de Delta (3), Great Expectations (3) y capa oro para IA (3). Cuentan solo si lo obligatorio llega a 28 puntos.

## Decisiones y su motivo

| Decisión | Motivo | Cuándo dejaría de valer |
|---|---|---|
| Lakehouse Delta | reprocesar un mes y auditar qué cambió | si el SRI nunca corrige meses publicados |
| Reemplazar el mes al recargar | repetir la carga no duplica | si se exige conservar cada entrega en bronce |
| Cruce por cantón, no por provincia | la provincia del SRI no siempre corresponde | si el cantón resultara el dato errado |
| `Sin ubicar` dentro de la estrella | los totales cuadran con la fuente | si creciera por encima del 0,5 % |
| Población tipo 2 | cada año usa su población | si solo interesara la población vigente |

## Lo ya comprobado sobre los datos

- 696 289 filas, sin nulos ni negativos; total exacto 21 500 870 934,42.
- El grano propuesto no tiene duplicados.
- Ocho nombres de cantón no coinciden con el DPA; con Quito suman el 47,4 % del dinero. Se resuelven con alias, salvo `NO TIENE` y `VERIFICAR`.
- El INEC y el DPA comparten los 221 códigos de cantón.
- La hoja del INEC trae una fila `Total` además de las edades.

## Riesgos abiertos

| Riesgo | Efecto |
|---|---|
| Que el SRI corrija meses es un supuesto | es el apoyo principal de la decisión de 8 puntos |
| La corrección que muestra el historial es simulada | se rotula como tal; no prueba que el SRI corrija |
| Una ficha por fuente daría 11 páginas | DPA y población comparten una; el docente podría objetarlo |
| Supuestos y siete opcionales en 1 página | capturas muy pequeñas; puede requerir recortar otra sección |
| URL del SRI y MCP con DuckDB 2.0.1 | sin comprobar |
| Plazo: 17 de diciembre | se construye primero lo obligatorio |
