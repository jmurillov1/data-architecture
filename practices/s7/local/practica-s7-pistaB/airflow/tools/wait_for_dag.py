"""Espera a que Airflow haya leído la versión actual de un DAG antes de dispararlo.

Airflow no ejecuta el archivo directamente: primero lo lee (lo «serializa») y guarda en su base
la lista de tareas. Si se acaba de guardar una versión nueva del archivo y se dispara enseguida,
la ejecución podría usar la lista de tareas anterior. Este script compara las tareas del archivo
con las que Airflow tiene guardadas y espera (hasta 2 minutos) a que coincidan.
Uso (dentro del contenedor): python wait_for_dag.py <dag_id>
"""
import logging
import sys
import time

sys.path.insert(0, "/opt/airflow/dags")   # para que los DAG encuentren warehouse.py, como dentro de Airflow
logging.disable(logging.CRITICAL)        # sin los mensajes internos de Airflow al leer la carpeta

from airflow.dag_processing.dagbag import DagBag
from airflow.models.serialized_dag import SerializedDagModel
from airflow.utils.session import create_session

dag_id = sys.argv[1]
in_file = DagBag(dag_folder="/opt/airflow/dags").dags.get(dag_id)
if in_file is None:
    print(f"S7 | ✗ No encuentro el DAG {dag_id} en airflow/dags/ (¿error de Python o nombre distinto?)")
    sys.exit(1)
expected = sorted(in_file.task_ids)
in_order = [t.task_id for t in in_file.tasks]            # en el orden en que están escritas

warned = False
for _ in range(60):
    with create_session() as session:
        stored = SerializedDagModel.get_dag(dag_id, session=session)
    if stored is not None and sorted(stored.task_ids) == expected:
        sys.exit(0)
    if not warned:
        print(f"S7 | Esperando a que Airflow lea la versión nueva del DAG (tareas: {' → '.join(in_order)})…", flush=True)
        warned = True
    time.sleep(2)
print("S7 | ✗ Airflow no leyó la versión nueva en 2 minutos. Mire el error en la lista de Dags de Airflow.")
sys.exit(1)
