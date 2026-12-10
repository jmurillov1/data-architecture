"""
ejecutar_consultas.py · Ejecuta un archivo .sql de consultas numeradas sobre
foto_1/ y foto_2/ e imprime cada consulta con su resultado.

Uso:  python ejecutar_consultas.py                       (usa consultas_estudiantes.sql)
      python ejecutar_consultas.py otro_archivo.sql
En Colab, desde la carpeta de la práctica:  !python ejecutar_consultas.py
"""
import os
import re
import sys

import duckdb

archivo = sys.argv[1] if len(sys.argv) > 1 else "consultas_estudiantes.sql"
texto = open(archivo, encoding="utf-8").read()
con = duckdb.connect()

for bloque in re.split(r"(?m)^(?=-- (?:VISTAS|V3|Q\d\d) · )", texto)[1:]:
    titulo = bloque.splitlines()[0]
    sql = "\n".join(l for l in bloque.splitlines() if not l.startswith("--")).strip()
    print(titulo)
    if titulo.startswith(("-- VISTAS", "-- V3")):
        con.sql(sql)
        print("(vistas creadas)\n")
    else:
        print(con.sql(sql))
