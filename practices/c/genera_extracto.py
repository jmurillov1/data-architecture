"""Regenera poblacion_18_24_canton.csv desde la hoja 3.1 del archivo real del INEC."""
import sys, duckdb
F = sys.argv[1] if len(sys.argv) > 1 else 'Tabulados_Estimacion_Proyeccion_v2.xlsx'
con = duckdb.connect()
con.sql("INSTALL excel; LOAD excel")
# Hoja 3.1: 12 filas de título y encabezado en las filas 13 a 15. Columna BE = Total de 2026.
con.sql(f"""
CREATE TABLE h31 AS
SELECT B AS cod_prov, D AS cod_canton, E AS canton, F AS edad, BE AS total_2026
FROM read_xlsx('{F}', sheet='3.1', range='B16:BE22574', header=false, all_varchar=true)
""")
EDADES = "edad IN ('18','19','20','21','22','23','24')"
cant = con.sql(f"""
SELECT cod_prov, cod_canton, canton, sum(total_2026::INTEGER) AS j
FROM h31 WHERE {EDADES} AND cod_canton IN ('0101','0103','0301','0303')
GROUP BY ALL ORDER BY cod_canton""").fetchall()
prov = dict(con.sql(f"""
SELECT cod_prov, sum(total_2026::INTEGER) FROM h31
WHERE {EDADES} AND cod_prov IN ('01','03') GROUP BY ALL""").fetchall())
nombres_prov = {'01': 'AZUAY', '03': 'CAÑAR'}
lineas = [
    "INEC. Estimaciones y proyecciones de población, Revisión 2024",
    "Población de 18 a 24 años por provincia y cantón al 30 de junio de 2026 (extracto)",
    ";;",
    "codigo;provincia_canton;jovenes_18_24",
]
total = 0
for p in ('01', '03'):
    lineas.append(f"{p};{nombres_prov[p]};{prov[p]}")
    for cp, cc, cn, j in cant:
        if cp == p:
            lineas.append(f"{cc};{cn};{j}")
            total += j
lineas.append(f";TOTAL;{total}")
lineas.append("Extracto de cuatro cantones preparado a partir de la hoja 3.1 del archivo "
              "Tabulados_Estimacion_Proyeccion_v2.xlsx del INEC (suma de las edades 18 a 24, "
              "columna Total 2026). Los valores se encuentran al 30 de junio de cada año.")
with open('poblacion_18_24_canton.csv', 'w', encoding='utf-8', newline='\n') as f:
    f.write("\n".join(lineas) + "\n")
print("\n".join(lineas))
