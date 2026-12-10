"""Espera a que termine una ejecución de un DAG y muestra sus líneas 'S6 |' en orden.
Uso (dentro del contenedor): python esperar_y_mostrar.py <dag_id> <run_id>"""
import sys, time, json, glob, os
from airflow.models import DagRun
from airflow.utils.session import create_session

dag_id, run_id = sys.argv[1], sys.argv[2]
for _ in range(240):                                   # hasta 4 minutos
    with create_session() as s:
        run = s.query(DagRun).filter_by(dag_id=dag_id, run_id=run_id).one_or_none()
        estado = run.state if run else None
    if estado in ("success", "failed"):
        break
    time.sleep(1)

eventos = []
for f in glob.glob(f"/opt/airflow/logs/dag_id={dag_id}/run_id={run_id}/task_id=*/attempt=*.log"):
    for linea in open(f, encoding="utf-8"):
        try:
            e = json.loads(linea)
        except ValueError:
            continue
        ev = str(e.get("event", ""))
        if ev.startswith("S6 |"):
            eventos.append((e["timestamp"], ev))
        elif e.get("level") == "error" and "failed" in ev.lower():   # una tarea falló: mostrar la causa
            det = e.get("error_detail") or []
            causa = (det[-1].get("exc_type", "") + ": " + str(det[-1].get("exc_value", ""))) if det and isinstance(det[-1], dict) else ev
            tarea = f.split("task_id=")[1].split("/")[0]
            intento = f.rsplit("attempt=", 1)[1].split(".")[0]
            eventos.append((e["timestamp"], f"S6 | ✗ la tarea '{tarea}' (intento {intento}) falló → {causa}"))
for _, ev in sorted(eventos):
    print(ev)
color = {"success": "success (verde)", "failed": "failed (rojo)"}.get(estado, f"{estado} (no terminó)")
print(f"S6 | Estado de la ejecución en Airflow: {color}")
