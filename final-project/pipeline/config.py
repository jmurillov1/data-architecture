from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BACKUP = ROOT / 'data/backup'
CONTRACTS = ROOT / 'contracts'
LAKE = ROOT / 'lake'

SRI_FILE = BACKUP / 'sri_2025.csv.gz'
DPA_FILE = BACKUP / 'dpa_2022.xlsx'
POPULATION_FILE = BACKUP / 'inec_population.csv.gz'
