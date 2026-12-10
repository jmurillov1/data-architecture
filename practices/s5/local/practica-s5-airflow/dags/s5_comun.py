"""Piezas comunes de los DAG de la sesión 5 (no es un DAG)."""
import math

from airflow.providers.postgres.hooks.postgres import PostgresHook
from airflow.sdk import get_current_context


def tienda():
    """Base de la tienda (OLTP), con el usuario de solo lectura «cargador»."""
    return PostgresHook(postgres_conn_id="tienda")


def almacen():
    """Almacén analítico (OLAP)."""
    return PostgresHook(postgres_conn_id="almacen")


def run_id():
    return get_current_context()["run_id"]


def registrar(cur, copia, leidas, detalle="", unidad="fila"):
    """Deja constancia de cada carga en control.cargas y en el log del task."""
    cur.execute(
        "INSERT INTO control.cargas (copia, run_id, leidas, detalle) VALUES (%s, %s, %s, %s)",
        (copia, run_id(), leidas, detalle),
    )
    plural = unidad if leidas == 1 else unidad + "s"
    print(f"S5 | {copia}: leyó {leidas} {plural} {detalle}".rstrip())


def enmascarar_email(email):
    usuario, dominio = email.split("@")
    return usuario[0] + "***@" + dominio


def enmascarar_tel(tel):
    if tel is None or (isinstance(tel, float) and math.isnan(tel)):
        return None
    return "***" + str(tel)[-4:]
