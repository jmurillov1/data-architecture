"""El mismo cambio de región (Santo Domingo pasa a Costa) aplicado como SCD tipo 1 o tipo 2.

    prepare  →  apply_change  →  verify  →  report

Trabaja en el esquema scd_demo; no toca la estrella publicada.
Dos conceptos de Airflow nuevos en este archivo:
- params: un parámetro del DAG (aquí scd_type) que se elige al dispararlo; en la interfaz aparece
  como formulario en el botón Trigger, y ./run.sh scd-airflow lo envía con 1 y con 2.
- >>: el orden de las tareas. «a >> b» = b empieza cuando a terminó en verde. Es orden, no datos:
  cada tarea trabaja sobre la tabla scd_demo.dim_sucursal que dejó la anterior.
@dag y @task están explicados en sales_star_etl.py (paso 11).
"""
from airflow.sdk import Param, dag, task

from warehouse import log, run_sql_file, show_query, show_sql_file


@dag(
    schedule=None,              # se dispara a mano
    catchup=False,
    tags=["sesion7"],
    # enum=[1, 2]: en el formulario de Trigger solo se puede elegir 1 o 2.
    params={"scd_type": Param(2, type="integer", enum=[1, 2],
                              description="1 = sobrescribir · 2 = cerrar la versión vigente y activar otra")},
)
def branch_region_scd():

    @task
    def prepare():
        """Deja dim_sucursal como estaba en junio: estado conocido, se puede repetir."""
        run_sql_file("scd/01_prepare.sql")
        log("dim_sucursal como en junio: una fila por sucursal")

    @task
    def apply_change(params=None):              # recibe los params del Trigger (ver sales_star_etl.py)
        """Elige el script según el tipo: 02_apply_type1.sql o 02_apply_type2.sql."""
        scd_type = params["scd_type"]
        run_sql_file(f"scd/02_apply_type{scd_type}.sql")
        log("Tipo 1: se sobrescribe la única fila" if scd_type == 1
            else "Tipo 2: se cierra la versión Sierra y se activa la versión Costa")
        show_query("SELECT sucursal_sk, sucursal_id, region, vigente_desde, vigente_hasta, es_vigente "
                   "FROM scd_demo.dim_sucursal WHERE sucursal_id = 3 ORDER BY vigente_desde")

    @task
    def verify():
        """Si la dimensión quedó mal (dos versiones vigentes, intervalos solapados), la tarea termina en rojo."""
        run_sql_file("scd/03_verify.sql")
        log("✓ Una sola versión vigente por sucursal y sin intervalos solapados")

    @task
    def report(params=None):
        """Lo que vería la gerencia: ventas 2025 por región con esta dimensión."""
        log(f"Ventas 2025 por región con tipo {params['scd_type']} (aprobado: Sierra 24988.20 · Costa 13695.55)")
        show_sql_file("scd/04_report.sql")

    # Cuatro tareas en fila: cada una espera a que la anterior termine en verde.
    prepare() >> apply_change() >> verify() >> report()


branch_region_scd()   # registra el DAG
