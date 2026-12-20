# Ficha de la fuente · Proyecciones de población del INEC (Revisión 2024)

Fecha: 2026-12-14. Evidencia: `evidence/profile_output.txt` (consultas P1 a P5).

| Campo | Afirmación | Marca | Evidencia |
|---|---|---|---|
| Tipo de fuente | tabulado en hoja de cálculo (hoja 3.1), con filas de título y totales | verificado con consulta | P1, P2 |
| Patrón de ingesta | carga completa (snapshot) de un extracto | supuesto | se publica por revisiones |
| Volumen y crecimiento | 22 559 filas: 221 cantones por 102 filas de edad, más 17 de total y pie | verificado con consulta | P1, P2 |
| Clave natural | código de cantón y edad | verificado con consulta | P3: 0 duplicados |
| Columna de cambio | no existe; cambia la revisión completa | supuesto | una sola revisión a la vista |
| Tipo de borrado | no aplica: cada revisión reemplaza a la anterior | supuesto | una sola revisión |
| Atributos que cambian | la población por año (columnas 2010 a 2035); una revisión nueva puede cambiar todas | verificado con consulta (por año); supuesto (entre revisiones) | P4 |

## Calidad observada

- La fila `Total` es igual a la suma de las edades en los 221 cantones (P4). Sumar ambas duplica la población.
- Los códigos coinciden con los del DPA 2022 (P5).
- Las filas sin código de cantón se descartan: un total nacional y pie de hoja (P2).

## Supuestos

| Supuesto | Qué se rompe si es falso | Cómo se resolvería |
|---|---|---|
| Son proyecciones, no un conteo, y sirven como denominador | el per cápita tendría más error del que aparenta, sobre todo en cantones pequeños | comparar con el censo 2022 |
| La Revisión 2024 sigue vigente | el per cápita usaría una cifra superada | revisar el sitio del INEC antes de cada carga |
| La población residente es el denominador adecuado | los cantones con muchas empresas parecen recaudar más por habitante | contrastar con la población económicamente activa |

Ningún campo se verificó con el responsable.
