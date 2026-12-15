# Plan · `ingestion`

Spec: `spec.md`. Depende de: nada.

## Enfoque

Primero lo que se sabe de las fuentes (fichas), después el contrato y los controles, y al final bronce. Así cada regla existe antes del código que la cumple.

Orden: respaldo → fichas → contratos y controles → commit → bronce → repetición.

## Decisiones de construcción

- El ejecutor `checks/run.py` nace aquí, porque este módulo ya necesita correr controles. `verification` lo amplía.
- La lectura desde Postgres se implementa en `orchestration`: sin base no se puede probar. Aquí queda la interfaz.

## Riesgos

| Riesgo | Mitigación |
|---|---|
| No aparece la URL oficial del SRI | se anota la del portal de datos abiertos y se declara como supuesto en la ficha |
| `predicate` de `write_deltalake` no se comporta como se espera | prueba mínima antes de escribir bronce |
| Guardar 696 289 filas en texto tarda | cargar por mes y medir |

## Punto de control

Tras I-3, los controles están confirmados en git antes que el código.
