# Práctica S7 · almacén de ventas (Postgres 16 + Airflow 3.4 + pgweb)

## Arquitectura
- source_db: el sistema de ventas simulado (la fuente). Se llena con ./create_source.sh. Nadie más escribe ahí.
- warehouse: el almacén. Nace vacío; staging y public (la estrella) los crea el DAG sales_star_etl.
- airflow: el DAG sales_star_etl hace extract (ingesta: copia source_db → warehouse.staging),
  transform (dimensiones y hecho en staging) y load (controles y publicación en public).
- pgweb: visor del almacén (18081) y del sistema de ventas (18082).

## Reglas de código
- Código en inglés: nombres de archivos, funciones, variables, DAG, tareas y comandos.
- Comentarios y mensajes al usuario en español.
- Las tablas del almacén usan los nombres en español del curso: dim_fecha, dim_cliente,
  dim_producto, dim_sucursal, hecho_ventas. No los traduzca.
- La lógica de datos va en SQL, en airflow/sql/, en archivos numerados por orden de ejecución.
  Los DAG de Python solo ordenan y ejecutan esos archivos (y la tarea extract copia las tablas).
- Las tareas no se pasan datos por XCom: cada una deja su resultado en el almacén.
- Cada script debe poder repetirse: empieza con DROP … IF EXISTS o trabaja sobre un estado conocido.
- No invente datos ni cifras. Si falta algo, pregunte.

## Estructura
source_system/   01_schema.sql y 02_data.sql del sistema de ventas (los ejecuta create_source.sh)
warehouse/init/  utilidades del almacén (Postgres las ejecuta una vez, al crear el contenedor)
airflow/dags/    warehouse.py (utilidades) y los DAG sales_star_etl y branch_region_scd
airflow/sql/etl/ 01_extract, 02_transform, 03_load_dimensions, 04_load_fact_month
airflow/sql/scd/ 01_prepare, 02_apply_type1, 02_apply_type2, 03_verify, 04_report
exercises/       ejercicios psql con predicción (leen staging y public)

## Ficha de modelado
- Grano de hecho_ventas: una fila por línea de factura (un producto vendido en una factura).
- Hecho transaccional. Medidas aditivas: cantidad, importe. factura.total NO se carga.
- dim_sucursal: surrogate key sucursal_sk; región tipo 2 (vigente_desde, vigente_hasta, es_vigente);
  nombre tipo 1. El cambio viene de cambio_region (fecha_efectiva).
- dim_cliente: tipo 1; fila -1 «Desconocido» para ventas sin cliente.
- dim_producto: natural key producto_id. dim_fecha: generada, clave = la fecha.
