"""Espera a que termine una ejecución de un DAG y muestra sus líneas «S7 |» en orden.

No es parte de ningún DAG: es una ayuda para la clase, para ver en la terminal lo
mismo que se ve en la pestaña Logs de Airflow. ./run.sh la ejecuta dentro del
contenedor de Airflow, justo después de disparar el DAG.
Uso: python wait_and_show.py <dag_id> <run_id> [task_id]
     Con task_id, muestra solo el último intento de esa tarea (lo usa ./run.sh red-demo).

Dos conceptos de Airflow que aparecen aquí:
- DagRun: cada vez que se dispara un DAG, Airflow crea una "ejecución" (DagRun)
  con un identificador (run_id) y un estado: queued, running, success o failed.
  Airflow guarda esos estados en su propia base de datos de metadatos.
- Logs: cada tarea de cada ejecución escribe su propio archivo de log, en
  /opt/airflow/logs/dag_id=…/run_id=…/task_id=…/attempt=N.log (N = número de intento).
"""
import glob
import json
import sys
import time

from airflow.models import DagRun                   # el modelo de una ejecución, en la base de metadatos
from airflow.utils.session import create_session    # abre una sesión con esa base de metadatos

PREFIX = "S7 |"
dag_id, run_id = sys.argv[1], sys.argv[2]
only_task = sys.argv[3] if len(sys.argv) > 3 else None

# 1. Preguntar a Airflow, cada segundo, en qué estado está la ejecución (hasta 5 minutos).
state = None
for _ in range(300):
    with create_session() as session:
        run = session.query(DagRun).filter_by(dag_id=dag_id, run_id=run_id).one_or_none()
        state = run.state if run else None
    if state in ("success", "failed"):
        break
    time.sleep(1)
time.sleep(2)   # dar tiempo a que se terminen de escribir los últimos logs

# 2. Leer los logs de todas las tareas de esa ejecución y quedarse con nuestras líneas.
#    En Airflow 3 cada línea del log es un objeto JSON con "timestamp", "event" (el texto) y "level".
events = []
paths = glob.glob(f"/opt/airflow/logs/dag_id={dag_id}/run_id={run_id}/task_id=*/attempt=*.log")
if only_task:   # solo el intento más reciente de esa tarea (después de un Clear hay más de uno)
    paths = sorted((p for p in paths if f"task_id={only_task}/" in p),
                   key=lambda p: int(p.rsplit("attempt=", 1)[1].split(".")[0]))[-1:]
for path in paths:
    task_name = path.split("task_id=")[1].split("/")[0]
    for line in open(path, encoding="utf-8"):
        try:
            event = json.loads(line)
        except ValueError:
            continue
        text = str(event.get("event", ""))
        if text.startswith(PREFIX):
            events.append((event["timestamp"], text))
        elif event.get("level") == "error" and "failed" in text.lower():   # una tarea falló: mostrar la causa
            detail = event.get("error_detail") or []
            cause = (detail[-1].get("exc_type", "") + ": " + str(detail[-1].get("exc_value", "")).splitlines()[0]) \
                if detail and isinstance(detail[-1], dict) else text   # solo la primera línea: el mensaje
            events.append((event["timestamp"], f"{PREFIX} ✗ la tarea '{task_name}' falló → {cause}"))

# 3. Imprimir en orden de tiempo (las tareas escriben en archivos distintos) y el estado final.
for _, text in sorted(events):
    print(text)
label = {"success": "success (verde)", "failed": "failed (rojo)"}.get(state, f"{state} (no terminó)")
print(f"{PREFIX} Estado de la ejecución en Airflow: {label}")
