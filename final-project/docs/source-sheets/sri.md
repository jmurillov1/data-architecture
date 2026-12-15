# Ficha de la fuente · Recaudación del SRI 2025

Fecha: 2026-12-14. Evidencia: `evidence/profile_output.txt` (consultas S1 a S8).

| Campo | Afirmación | Marca | Evidencia |
|---|---|---|---|
| Tipo de fuente | archivo CSV anual de datos abiertos (`\|`, latin1, coma decimal), generado desde la base del SRI | verificado con consulta (formato); supuesto (cómo se genera) | S1; metadatos del SRI: «Archivo maestro: Base de Datos SRI» |
| Patrón de ingesta | descarga del archivo y carga incremental por `MES`, reemplazando el mes | supuesto | las entregas mensuales se simulan partiendo el archivo anual |
| Volumen y crecimiento | 696 289 filas, 100 MB, de 51 283 a 64 223 por mes; total 21 500 870 934,42 | verificado con consulta | S2, S3 |
| Frecuencia | mensual | documento del SRI (metadatos PM-03-2021-V01) | el archivo 2026, modificado el 17-nov-2026, llega hasta octubre |
| Clave natural | año, mes, provincia, cantón, impuesto, tipo de contribuyente, gran contribuyente y familia | verificado con consulta en este archivo; supuesto entre publicaciones | S5: 0 duplicados |
| Columna de cambio | no existe | verificado con consulta | S1: ninguna fecha de actualización |
| Tipo de borrado | no hay marca; una fila retirada solo se vería comparando dos publicaciones | supuesto | una sola publicación de 2025 |
| Atributos que cambian | el valor de un mes ya publicado puede corregirse | supuesto | los archivos de 2021 y 2022 se reemplazaron el 28-ago-2023; no se sabe si cambiaron cifras |

## Calidad observada

- Sin nulos ni valores negativos (S4). `GRAN_CONTRIBUYENTE`: `NO`, `S`, `G`, `Q` (S6).
- 8 nombres de cantón no coinciden con el DPA 2022, incluido `QUITO` (S7).
- En 64 059 filas la provincia no corresponde al cantón (S8).

## Supuestos

| Supuesto | Qué se rompe si es falso | Cómo se resolvería |
|---|---|---|
| El SRI corrige meses publicados | el historial de Delta pierde su motivo y el warehouse sería mejor | guardar la descarga de hoy y compararla con la siguiente |
| El mes M está publicado antes del día 20 de M+1 | el requisito de frescura no se cumpliría; hay una sola fecha observada, un día 17 | preguntar a serviciosdigitales@sri.gob.ec u observar varios meses |
| `CANTON` es el lugar de recaudación, no donde ocurre la actividad | el per cápita premia a los cantones con sedes de empresas | el diccionario dice «donde fue recaudado»; confirmar con el SRI |
| El cantón es fiable y la provincia no | la recaudación por provincia sale mal atribuida | preguntar al SRI cómo asigna cada campo |
| La clave no se repite entre publicaciones | una recarga mezclaría filas | comparar dos publicaciones |

Ningún campo se verificó con el responsable: no hubo contacto con el SRI. La estabilidad de la clave, los borrados y las correcciones **no se pueden verificar con una sola foto**.
