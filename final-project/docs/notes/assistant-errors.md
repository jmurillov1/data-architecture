# Registro de errores del asistente

Se anota cuando ocurre (skill `log-assistant-error`).

## 2026-12-14 · Conciliar el cantón dentro de la provincia del SRI
- Qué afirmó o generó: el diseño cruzaba cada cantón con el DPA por nombre y **dentro de la misma provincia** reportada por el SRI.
- Por qué era falso: la provincia del SRI no siempre corresponde al cantón (64 059 filas, 0,05 % del dinero). Además, 8 nombres no coinciden con el DPA, entre ellos `QUITO`.
- Cómo se detectó: perfilado antes de programar. Con ese cruce quedaban 1 883 parejas provincia-cantón sin ubicar, 47,456 % del dinero.
- Cómo se corrigió: en `SPEC.md`, cruce por nombre de cantón, provincia tomada del DPA, tabla de equivalencias y la provincia del SRI solo para desempatar `BOLÍVAR` y `OLMEDO`.

## 2026-12-14 · Plazo de publicación del SRI
- Qué afirmó o generó: el requisito de frescura de la spec suponía que el SRI publica el mes M antes del día 10 del mes siguiente.
- Por qué era falso: el archivo 2026, con datos hasta octubre, tiene fecha de modificación 17 de noviembre de 2026. Es una sola observación.
- Cómo se detectó: cabecera `Last-Modified` del archivo oficial y conteo por mes.
- Cómo se corrigió: declarado en la ficha del SRI; el plazo de la spec está resuelto el 2026-12-14: el plazo pasa al día 20.

## 2026-12-14 · Un control que no se ejecutaba
- Qué afirmó o generó: `checks/run.py` debía ejecutar los cinco controles de bronce.
- Por qué era falso: la expresión que separa los bloques dejaba que el título ocupara varias líneas, y el control I1 quedaba dentro del título de I2. Corrían cuatro y ninguno avisaba de que faltaba uno.
- Cómo se detectó: la salida mostraba «0 de 4 controles» y el SQL de I1 impreso como texto.
- Cómo se corrigió: el título no admite saltos de línea; se comprobó que se leen los bloques I1 e I2 y que ambos pueden salir en verde y en rojo.

## 2026-12-14 · Clave de la dimensión de impuesto contradictoria
- Qué afirmó o generó: la spec definía la clave de `dim_tax` como (grupo, subgrupo, impuesto) y a la vez el grupo como atributo tipo 1.
- Por qué era falso: un atributo que forma parte de la clave no puede sobrescribirse; una reclasificación habría creado otra fila.
- Cómo se detectó: al escribir la dimensión. Se comprobó que hay 143 nombres de impuesto y 143 combinaciones con grupo y subgrupo.
- Cómo se corrigió: la clave es el nombre del impuesto; grupo y subgrupo son atributos tipo 1.

## 2026-12-20 · Fragmentos para IA con SQL y formato erróneos
- Qué afirmó o generó: la consulta de `pipeline/ai_fragments.py` agrupaba con `GROUP BY ALL` y pasaba los montos decimales a `format`.
- Por qué era falso: DuckDB rechaza `GROUP BY ALL` si una columna mezcla agregados y valores sueltos, y `format` perdía el segundo decimal (`921115850.5`).
- Cómo se detectó: la carga falló con `BinderException`; el formato, al leer el ejemplo de Cuenca. El control A2 no lo habría visto, porque compara el valor numérico.
- Cómo se corrigió: `GROUP BY` explícito y montos convertidos a texto antes de la plantilla.
