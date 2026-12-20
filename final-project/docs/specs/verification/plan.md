# Plan · `verification`

Spec: `spec.md`. Depende de: `data-model`.

## Enfoque

Las preguntas y la suite se escriben sobre oro y plata ya construidos, pero las reglas de cálculo quedan fijadas en la spec antes de ver los resultados.

Orden: preguntas → informe de controles → Great Expectations → recuadro.

## Riesgos

| Riesgo | Mitigación |
|---|---|
| La API de Great Expectations 1.x cambió | comprobarla en el paquete instalado |
| Great Expectations choca con las versiones fijadas | añadirlo y correr los controles antes de seguir |

## Punto de control

Al terminar, lo obligatorio de datos está completo (piezas 4, 5 y 6).
