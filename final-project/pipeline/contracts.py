"""Lee contracts/<fuente>.yml y lo convierte en las reglas que aplica bronce."""
import yaml

from pipeline.config import CONTRACTS


class ContractError(Exception):
    """La fuente entregó algo que obliga a detener la carga."""


def load(source: str) -> tuple[dict, bytes]:
    raw = (CONTRACTS / f'{source}.yml').read_bytes()
    return yaml.safe_load(raw), raw


def quote(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def check_columns(actual: list[str], contract: dict) -> None:
    expected = [c['name'] for c in contract['columns']]
    missing = [c for c in expected if c not in actual]
    extra = [] if contract.get('allow_extra_columns') else [c for c in actual if c not in expected]
    if missing or extra:
        raise ContractError(f"{contract['source']}: faltan columnas {missing}, sobran columnas {extra}")


def reason_expression(contract: dict) -> tuple[str, list]:
    """Expresión SQL que da el motivo de rechazo de una fila, o NULL si cumple.

    Los nombres salen del contrato del repo; los valores viajan como parámetros.
    """
    cases, params = [], []

    def add(condition: str, message: str, *values) -> None:
        cases.append(f'WHEN {condition} THEN ?')
        params.extend([*values, message])

    skip = contract.get('skip_validation_when_empty')
    if skip:
        cases.append(f'WHEN {quote(skip)} IS NULL THEN NULL')
    for column in contract['columns']:
        name, column_type = column['name'], column['type']
        value = quote(name)
        if column.get('required'):
            add(f'{value} IS NULL', f'{name}: vacío')
        if column_type == 'integer':
            add(f'TRY_CAST({value} AS BIGINT) IS NULL', f'{name}: no es un entero')
            if 'min' in column:
                add(f'TRY_CAST({value} AS BIGINT) < ?', f'{name}: menor que el mínimo', column['min'])
        if column_type == 'decimal':
            mark = contract['format']['decimal']
            add(f"TRY_CAST(replace({value}, ?, '.') AS DECIMAL(18,4)) IS NULL", f'{name}: no es un número', mark)
            if 'min' in column:
                add(f"TRY_CAST(replace({value}, ?, '.') AS DECIMAL(18,4)) < ?", f'{name}: menor que el mínimo',
                    mark, column['min'])
        if 'values' in column:
            add(f'NOT list_contains(?, {value})', f'{name}: valor no admitido', column['values'])
        if 'pattern' in column:
            add(f'NOT regexp_full_match({value}, ?)', f'{name}: formato no admitido', column['pattern'])
        if column.get('unique'):
            add(f'count(*) OVER (PARTITION BY {value}) > 1', f'{name}: repetido')
    return 'CASE ' + ' '.join(cases) + ' ELSE NULL END', params
