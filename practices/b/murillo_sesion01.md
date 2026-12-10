# Hoja de respuestas · Sesión 1

| Campo | Respuesta |
|---|---|
| Nombre | Jordan Murillo |
| Caso elegido (A, B o C) | B |
| Fecha | 25/11/2026 |

## Diagrama con la versión corta

```mermaid
flowchart LR
    A["Socios que piden crédito"] -->|Solicitud y documentos| B["Oficial de crédito"]
    B -->|Crédito aprobado y desembolsado| C["Sistema de registro de operaciones"]
    C -->|Listado de créditos del mes| D["Analista de créditos"]
    D -->|Montos por agencia y producto| E["Hoja de cálculo de colocación"]
    E -->|Informe mensual consolidado| F["Gerente general"]
    F -->|Monto total colocado en el mes| G["Consejo de administración"]
```

## Diagrama con la versión completa

```mermaid
flowchart LR
    SFC["Sistema financiero central"]
    AG["Agencias (4)"]
    CO["Correos mensuales"]
    JN["Jefe de Negocios<br/>(consolida a mano)"]
    HR["Hoja de cálculo de Riesgos"]
    CT["Contabilidad"]
    CJ["Consejo"]

    SFC -->|"créditos aprobados por agencia"| AG
    AG -->|"cifra del mes de cada agencia"| CO
    CO -->|"cuatro cifras sueltas"| JN
    JN -->|"total de créditos aprobados"| CJ
    SFC -->|"créditos reestructurados, registrados como nuevos"| HR
    SFC -->|"créditos desembolsados del mes"| CT
    CT -->|"total de desembolsos"| CJ
```

## Respuestas, una línea cada una

| Pregunta | Respuesta |
|---|---|
| 1 · ¿Qué puso el borrador corto que no está en la versión completa? | La IA rellenó con su entrenamiento piezas que no existen en el caso real, como el analista de créditos, la hoja de colocación y el gerente general que recibe el informe. |
| 2 · ¿Qué elemento de la versión completa no apareció en el borrador corto? | La hoja de cálculo de Riesgos y los créditos reestructurados que se registran como nuevos. |
| 3 · En el diagrama completo, ¿en qué flecha o componente se pierde la confianza en la cifra, y por qué? | En «cuatro cifras sueltas», que llegan por correo y se suman a mano sin trazabilidad, y además Negocios cuenta aprobados mientras Contabilidad cuenta desembolsos. |
| 4 · ¿El diagrama completo es de nivel 1 de C4 (el sistema como una sola pieza) o de nivel 2 (sus piezas por dentro)? ¿Para quién sirve? | Es nivel 1: muestra el sistema financiero como una sola pieza y el flujo de negocio que le dimos a la IA en el prompt. Sirve al Consejo de administración, porque le da una vista general de por qué recibe dos cifras distintas. |
| 5 · En una organización que conozca, ¿qué cifra reportan distinto dos áreas, y por qué? | Contabilidad y Sistemas reportan distinto las ventas del mes en dólares, porque cada área arma su reporte con IA desde su propia fuente y sin el contexto completo. |
