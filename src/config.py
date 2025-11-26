# config.py
from pathlib import Path

# —————— Rutas de tu proyecto ——————
from pathlib import Path
import os

ROOT_DIR       = Path(__file__).parent.parent
DATA_DIR       = ROOT_DIR / "data"
RAW_DIR        = DATA_DIR / "raw"
PROCESSED_DIR  = DATA_DIR / "processed"
PREDICTIONS_DIR = DATA_DIR / "predictions"


RAW_MATCHES_CSV     = RAW_DIR / "matches_sample.csv"
RAW_STANDINGS_CSV = RAW_DIR / "standings_by_round.csv"
RAW_ELO_CSV = RAW_DIR / "elo_by_round.csv"
ROLLING_DATA_CSV  = PROCESSED_DIR / "rolling_corners_sample.csv"



BASE_URL       = "https://api.example-sports-provider.com"
TOURNAMENT_ID = 1

PROXIES = []

# —————— Derbis que quieres marcar ——————
DERBIS = {

}
