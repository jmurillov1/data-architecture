# Ficha de la fuente · Clasificador Geográfico Estadístico (DPA) del INEC

Fecha: 2026-12-14. Evidencia: `evidence/profile_output.txt` (consultas D1 a D3).

| Campo | Afirmación | Marca | Evidencia |
|---|---|---|---|
| Tipo de fuente | catálogo de referencia en hoja de cálculo, hoja `CANTONES` | verificado con consulta | D1 |
| Patrón de ingesta | carga completa (snapshot) | supuesto | pequeño y de publicación poco frecuente |
| Volumen y crecimiento | 221 cantones en 2022; 225 en 2026 | verificado con consulta | D1, D3 |
| Clave natural | código de cantón de 4 dígitos | verificado con consulta | D1: 221 códigos en 221 filas |
| Columna de cambio | no existe; cada versión es un archivo anual | verificado con consulta | la hoja no trae fechas |
| Tipo de borrado | ninguno entre 2022 y 2026 | verificado con consulta, solo para ese periodo | D3: ningún código desaparece |
| Atributos que cambian | se añaden códigos; ningún nombre cambió entre 2022 y 2026 | verificado con consulta | D3: entran 0809, 1413, 9006 y 9009 |

## Calidad observada

Sin nulos. `BOLÍVAR` y `OLMEDO` existen en dos provincias (D2): el nombre solo no identifica un cantón.

## Supuestos

| Supuesto | Qué se rompe si es falso | Cómo se resolvería |
|---|---|---|
| La versión 2022 sirve para la recaudación de 2025 | un cantón nuevo quedaría en `Sin ubicar` | revisar que ningún nombre del SRI sea uno de los añadidos; comparar con la versión 2025 |
| Un código nunca se reutiliza para otro cantón | la historia mezclaría dos cantones | preguntar al INEC |
| No habrá borrados | un hecho antiguo se quedaría sin dimensión | comparar cada versión nueva |

Ningún campo se verificó con el responsable.
