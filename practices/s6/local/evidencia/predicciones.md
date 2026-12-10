# Predicciones S6 · Pista B (escritas antes de ejecutar cada estación)

- **E1b (API vacía, sin control):** la ejecución termina en verde y el tablero muestra 0 facturas, porque una página vacía significa «no hay más»: extraer recibe 0 filas, no lo distingue de una API caída, y cargar borra el día y escribe cero sin lanzar error.
- **E2a (API vacía, con control, 23 ya cargado):** termina en rojo con aviso y el tablero conserva 40, porque `controlar` calcula 0 % de lo esperado (<50 %), lanza error antes de `cargar` y la tabla publicada no se toca.
- **E2b (llegan 30):** verde con aviso y el tablero muestra 30, porque 30/40,1 = 75 % está entre 50 y 80 %: alerta pero publica.
- **E3a (corte en página 3, carga directa):** el tablero ve 20 facturas, porque la carga ya borró el día y escribió las páginas 1 y 2 en autocommit antes del corte.
- **E3b (mismo corte, staging):** el tablero ve 40, porque el corte ocurre en `escribir_staging`, que el tablero no lee; `publicar` nunca corre.
- **E4a (falla pasajera + reintento, agregar):** 60 facturas, porque el primer intento dejó 20, el reintento repite la tarea completa y agrega 40 sin mirar la clave. Verde y sin aviso.
- **E4b (mismo caso, por clave):** 40 facturas, porque el upsert por `id_factura` actualiza las 20 existentes e inserta las 20 nuevas; repetir no duplica.
