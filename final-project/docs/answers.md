# Respuestas a las preguntas de negocio

Cifras de 2025. Se obtienen con `uv run python -m checks.run --questions` (consultas en `checks/questions.sql`).

| Id | Respuesta | Cómo leerla |
|---|---|---|
| Q1 | Encabezan El Pangui (30 167 USD por habitante) y Yantzaza (16 006); Quito queda tercero (3 546) y Cuenca octavo (1 476) | En El Pangui y Yantzaza la minería (sección CIIU B) aporta 90,5 % y 96,8 %: mide dónde se registra la recaudación, no lo que paga cada habitante |
| Q2 | Grandes contribuyentes: Zamora Chinchipe 94,1 %, Guayas 60,7 %, Pichincha 50,6 %, Azuay 44,0 %; 0,0 % en nueve provincias | La recaudación de Zamora depende de muy pocos contribuyentes: es un riesgo para planificar |
| Q3 | El IVA oscila entre 764,5 (febrero) y 1 107,6 millones (enero); la Renta tiene su máximo en abril (1 026,5) | El pico de abril probablemente responde al plazo de la declaración anual; no está verificado |
| Q4 | En los 22 cantones las sociedades recaudan más que las personas naturales; Cuenca: 828,1 frente a 72,8 millones | En cantones pequeños la diferencia es mucho menor (Chordeleg: 682 frente a 516 mil) |
| Q5 | Sin ubicar: cerca del 0,01 % del total, casi todo `NO TIENE` | La conciliación no altera las comparaciones |

## Advertencias para el informe

- `CANTON` es el lugar donde se recaudó el tributo según el diccionario del SRI. Las sedes de empresas inflan el per cápita de su cantón.
- La población es una proyección del INEC, no un conteo.
