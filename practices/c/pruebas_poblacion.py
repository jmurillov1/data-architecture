"""Pruebas del Parquet de población. Uso: python pruebas_poblacion.py ARCHIVO.parquet DPA.xlsx"""
import duckdb, sys
ARCHIVO = sys.argv[1] if len(sys.argv) > 1 else "poblacion.parquet"
DPA = sys.argv[2] if len(sys.argv) > 2 else "CODIFICACION_2022.xlsx"
TOTAL_PUBLICADO, CANTONES_ESPERADOS = 91110, 4
con = duckdb.connect()
con.sql("INSTALL excel; LOAD excel")
fallas = []
# P-01 Conservación: la suma de los cantones es el total publicado
suma = con.execute(f"SELECT SUM(jovenes_18_24) FROM '{ARCHIVO}'").fetchone()[0]
if suma != TOTAL_PUBLICADO:
    fallas.append(f"P-01: suma {suma} distinta de {TOTAL_PUBLICADO}")
# P-02 Cantones: cuatro filas y ningún código repetido
filas, distintos = con.execute(
    f"SELECT COUNT(*), COUNT(DISTINCT cod_canton) FROM '{ARCHIVO}'").fetchone()
if (filas, distintos) != (CANTONES_ESPERADOS, CANTONES_ESPERADOS):
    fallas.append(f"P-02: {filas} filas y {distintos} códigos distintos")
# P-03 Tipo: cod_canton es texto de cuatro dígitos, según el esquema del propio archivo
tipo = con.execute(f"""SELECT column_type FROM (DESCRIBE SELECT * FROM '{ARCHIVO}')
                       WHERE column_name = 'cod_canton'""").fetchone()[0]
if tipo != "VARCHAR":
    fallas.append(f"P-03: cod_canton es {tipo}, se esperaba VARCHAR")
else:
    malos = con.execute(f"""SELECT COUNT(*) FROM '{ARCHIVO}'
                            WHERE NOT regexp_full_match(cod_canton, '[0-9]{{4}}')""").fetchone()[0]
    if malos:
        fallas.append(f"P-03: {malos} códigos que no tienen cuatro dígitos")
# P-04 Cruce: todo código existe en el clasificador DPA (221 cantones), texto con texto
huerfanos = con.execute(f"""
    SELECT COUNT(*) FROM '{ARCHIVO}' p
    WHERE NOT EXISTS (
        SELECT 1 FROM read_xlsx('{DPA}', sheet = 'CANTONES', all_varchar = true) d
        WHERE d.DPA_CANTON = CAST(p.cod_canton AS VARCHAR))""").fetchone()[0]
if huerfanos:
    fallas.append(f"P-04: {huerfanos} cantones sin correspondencia en el DPA")
print("\n".join(fallas) if fallas else "Pasan las cuatro pruebas")
