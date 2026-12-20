# Plan general

Cada módulo tiene su carpeta en `specs/<módulo>/` con `spec.md`, `plan.md` y `tasks.md`. Aquí solo va el orden entre módulos.

| Orden | Módulo | Tareas | Para qué |
|---|---|---|---|
| 1 | `ingestion` | I-1 a I-5 | obligatorio |
| 2 | `data-model` | D-1 a D-5 (y C-1) | obligatorio |
| 3 | `verification` | V-1 a V-4 | obligatorio |
| 3 | `architecture` | A-1 a A-3 | obligatorio (A-3 opcional) |
| 4 | `orchestration` | O-1 a O-4 | opcional |
| 4 | `ai-consumption` | C-2 y C-3 | opcional |
| 5 | `delivery` | E-1 a E-5 | entrega |

## Puntos de control

- Los controles de cada módulo se confirman en git antes que su código.
- Tras el orden 3, lo obligatorio está completo. Los opcionales cuentan solo si llega a 28 puntos.
- Si falta tiempo, se recorta desde el orden 4.
