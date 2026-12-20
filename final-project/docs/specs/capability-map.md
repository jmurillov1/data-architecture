# Mapa de módulos: proyecto final

Estado: **aprobado** el 2026-12-14.

`SPEC.md` es la spec general (objetivo, tecnología, estilo y límites) y todos los módulos la heredan. Cada módulo tiene su carpeta <id>/ con spec.md, plan.md y tasks.md.

| Id | Responsabilidad | Depende de | Rúbrica |
|---|---|---|---|
| `ingestion` | fichas de fuente, contratos, bronce, carga repetible y respaldo de datos | — | pieza 2 (6 pts), pieza 4 |
| `data-model` | plata, conciliación de cantones, estrella en oro, historia SCD y versiones Delta | `ingestion` | piezas 4 y 5 (8 pts); time travel +3 |
| `verification` | respuestas a las preguntas, informe de controles, Great Expectations y recuadro del asistente | `data-model` | pieza 6 (8 pts); GE +3 |
| `architecture` | ADR, diagramas, supuestos y HEFESTO | `data-model` | piezas 3 y 7 (8 + 4 + 6 pts); HEFESTO +3 |
| `orchestration` | Postgres como fuente, Docker Compose y DAG de Airflow | `ingestion`, `data-model` | +4 y +4 |
| `ai-consumption` | capa oro para IA y servidor MCP | `data-model` | +3 y +3 |
| `delivery` | notebook desde cero y PDF de 10 páginas | todos | requisito de entrega |

## Orden de construcción

1. `ingestion`
2. `data-model`
3. `verification` y `architecture`
4. `orchestration` y `ai-consumption`
5. `delivery`

Tras el paso 3 lo obligatorio está completo. Si falta tiempo, se recorta desde el paso 4.

## Reglas entre módulos

- Cada módulo define sus propios controles y los escribe antes que su código.
- La interfaz entre `ingestion` y `data-model` son las tablas de bronce; la de `data-model` con los demás, las tablas de oro. La define la spec del módulo que las produce.
- No hay dependencias circulares.
