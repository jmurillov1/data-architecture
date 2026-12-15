# Plan · `data-model`

Spec: `spec.md`. Depende de: `ingestion`.

## Enfoque

Controles primero, luego plata con la conciliación, después la estrella y al final la versión anterior.

Orden: controles → commit → plata → dimensiones → hechos y `gold.duckdb` → time travel.

## Decisiones de construcción

- La conciliación se revisa con cifras antes de construir oro: es donde ya hubo un error.
- Las dimensiones van antes que los hechos, para detectar hechos sin fila.

## Riesgos

| Riesgo | Mitigación |
|---|---|
| Sumar la fila `Total` del INEC junto con las edades | M9 |
| `deltalake` maneja mal `DECIMAL(18,4)` | prueba mínima antes de plata |
| Una fila de `BOLÍVAR` u `OLMEDO` sin provincia útil | va a `Sin ubicar` y M5 la cuenta |

## Punto de control

Tras D-2, el dinero sin ubicar es menor o igual al 0,5 %. Si no, se para y se revisan los alias.
