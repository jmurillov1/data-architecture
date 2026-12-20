# Recuadro · Lo que el asistente generó y era falso

**Qué generó.** El diseño inicial cruzaba cada cantón del SRI con el DPA por nombre y **dentro de la misma provincia** que reporta el SRI. Parecía lo prudente, porque hay nombres de cantón repetidos.

**Por qué era falso.** La provincia del SRI no siempre corresponde al cantón (64 059 filas) y 8 nombres no coinciden con el DPA, entre ellos `QUITO`.

**Cómo se detectó.** Perfilando las fuentes antes de programar: con ese cruce quedaba sin ubicar el **47,456 %** del dinero.

**Cómo se corrigió.** El cruce es por nombre de cantón y la provincia se toma del DPA. La provincia del SRI solo desempata `BOLÍVAR` y `OLMEDO`, y una tabla de equivalencias (`seeds/canton_aliases.csv`) resuelve los nombres distintos. Sin ubicar queda cerca del 0,01 %.

**Qué lo vigila.** El control M5 exige que lo no ubicado no pase del 0,5 %; al quitar el alias de `QUITO` sale en rojo.
