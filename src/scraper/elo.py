# src/scraper/elo.py
"""
Calcula el rating Elo partido a partido y lo deja en
data/raw/elo_by_round.csv  con las columnas:
    round, team, elo
"""

from pathlib import Path
import pandas as pd

K      = 50      # factor de actualización
START  = 1500.0  # Elo inicial

def build_elo(
        matches_csv: str = "data/raw/matches_laliga.csv",
        out_csv:     str = "data/raw/elo_by_round.csv"
) -> pd.DataFrame:

    # ---- carga y orden cronológico -----------------------------------------
    df = (
        pd.read_csv(matches_csv, parse_dates=["date"])
          .sort_values("date")
          .reset_index(drop=True)
    )

    required = {"round", "home", "away", "home_score", "away_score"}
    if not required.issubset(df.columns):
        raise ValueError(f"Al CSV de partidos le faltan columnas: {required-df.columns.to_set()}")

    ratings: dict[str, float] = {}   # rating actual por equipo
    rows: list[dict]           = []  # cada fila del CSV de salida

    for _, row in df.iterrows():
        h, a   = row["home"], row["away"]
        hg, ag = row["home_score"], row["away_score"]

        rh = ratings.get(h, START)
        ra = ratings.get(a, START)

        # expectativa de victoria
        exp_h = 1 / (1 + 10 ** ((ra - rh) / 400))
        exp_a = 1 - exp_h

        # resultado real
        res_h = 1.0 if hg > ag else 0.5 if hg == ag else 0.0
        res_a = 1.0 - res_h

        # actualización
        rh_new = rh + K * (res_h - exp_h)
        ra_new = ra + K * (res_a - exp_a)

        ratings[h] = rh_new
        ratings[a] = ra_new

        rnd = int(row["round"])
        rows.extend([
            {"round": rnd, "team": h, "elo": rh_new},
            {"round": rnd, "team": a, "elo": ra_new},
        ])

    out_path = Path(out_csv)
    pd.DataFrame(rows).to_csv(out_path, index=False)
    print(f"✅ Elo por ronda guardado en {out_path} ({len(rows)} filas)")
    return pd.DataFrame(rows)



