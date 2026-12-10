# Respuestas · Sesión 3 · Práctica C

## Obligatoria
1. **¿Qué pruebas siguieron pasando en A3 y por qué no bastaban?** P-01 (suma 91.110) y P-02 (4 filas, 4 códigos distintos). Miden total y cardinalidad; pasar de VARCHAR a INTEGER no cambia ninguna de las dos. Solo P-03 (`cod_canton es INTEGER`) y P-04 (`4 cantones sin correspondencia en el DPA`) vieron la rotura.
2. **Consulta más peligrosa:** «provincia derivada». Devuelve `('10', 76919), ('30', 14191)` sin error: cifras verosímiles, pero las provincias 10 y 30 no son Azuay (01) ni Cañar (03); 91.110 personas quedan en provincias equivocadas. «texto con texto» da `(0, None)` (se nota) y la subconsulta IN avisa con BinderException.
3. **¿Dónde queda escrita la decisión?** En `ficha_poblacion.json`, recurso `poblacion-canton`, campo `cod_canton`: `type: string` + `pattern: [0-9]{4}`. El Parquet lo refleja (`BYTE_ARRAY`, mínimo `0101`) y lleva `ficha_poblacion.json v2.0.0` en su pie. Para cambiarlo: editar esa línea y subir la versión mayor; lo aprueba el dueño de la ficha (Oficina de Planificación) tras avisar a quienes cruzan con el DPA.

## Parte libre (las cuatro)
- **Inv. 1.** Dentro del Parquet: tipo de `cod_canton` (BYTE_ARRAY/UTF8), mínimo/máximo (0101/0303), fuente, fecha de referencia (2026-06-30), dueño, versión de la ficha. Solo en la ficha: separador y filas de título del CSV, patrón `[0-9]{4}`, método (proyección), significado de `jovenes_18_24`, licencia. En ninguna parte: qué cambio de esquema rompe a los usuarios y quién lo aprueba → debería quedar en la ficha (política de cambios) o en un registro de cambios.
- **Inv. 2.** Sin indicaciones DuckDB toma el bloque de títulos (A8, B8, C8). Con rango: 22.559 filas y suma BE = 54.731.448 = 3 × 18.243.816: la hoja trae el total nacional (1 fila), el total por cantón (221 filas `F = 'Total'`) y 22.321 filas de edad simple. `WHERE F IS NOT NULL AND F <> 'Total'` da 18.243.816 (igual que `WHERE F = 'Total'`).
- **Inv. 3.** Coma decimal: `fexp` llega VARCHAR y `sum` falla → `decimal_separator=','` da 18.983.704. Espacio como ausencia: `p081` 27.808 → 7.439 con `nullstr=' '`. Cero inicial: `ciudad` BIGINT (5 y 6 dígitos) → `types={'ciudad':'VARCHAR'}`. Codificación: el SRI está en latin-1; `ignore_errors` da 660.978 filas y 23 provincias, `encoding='latin-1'` da 696.289 y 25 (descarta en silencio las filas con Ñ o tilde).
- **Inv. 4.** Paso 1 sí → 2; paso 2 semiestructurado → 3; paso 3 programa propio → 4; paso 4 pocas columnas y muchas filas → Parquet con esquema declarado. Se conserva el JSON crudo (`format=json`) y se trabaja como Parquet con esquema declarado, porque son 66 filas planas con tipos fijos. Sin `format` la API devuelve XML (50 por página, 2 páginas). Metadato que falta: la cifra de 2022 (17.823.897) es una estimación del Banco Mundial (`lastupdated` 2026-11-11), no conteo censal.

## Opcional
- REBPE 2022: lectura inferida cruza 17.560.449 personas; con `cant_res` entero cruzan 9.366.174; se pierden 8.194.275 (provincias 01 a 09); código 99 (185.809) no cruza en ninguna.
- Validador frictionless: `False` y 4 errores `pattern` (101, 103, 301, 303).
- Cuenca: 599.723 (REBPE 2022), 612.574 (proyección 2022, columna AS), 628.740 (proyección 2026, columna BE).
- Dos Parquet juntos: texto primero → VARCHAR, 8 códigos distintos; entero primero → INTEGER, 4 códigos; suma 182.220 (el doble) en ambos casos.
- NYC TLC: `passenger_count` DOUBLE (2019, 2023) → INT64 (2024); `airport_fee` INT32 (2019) → DOUBLE; en 2024 escrito `Airport_fee`.
- Avro: campo nuevo con default OK; sin default → SchemaResolutionError; int→long OK; string→int rechazado; renombre con `aliases` OK.
