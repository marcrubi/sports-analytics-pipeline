# src/scraper/rest_days.py

from pathlib import Path
import pandas as pd

def build_rest_days(
        matches_csv: str = "data/raw/matches_laliga.csv",
        out_csv:     str = "data/raw/rest_days_by_round.csv"
) -> pd.DataFrame:

    df = (
        pd.read_csv(matches_csv, parse_dates=["date"])
          .sort_values("date")               # cronológico
          .reset_index(drop=True)
    )

    req = {"round", "home", "away", "date"}
    if not req.issubset(df.columns):
        raise ValueError(f"Al CSV de partidos le faltan columnas: {req-df.columns.to_set()}")

    rows = []
    last_played = {}        # team → última fecha

    for _, row in df.iterrows():
        rnd, dt = int(row["round"]), row["date"]

        for side in ("home", "away"):
            team = row[side]
            prev_dt = last_played.get(team)
            rest = (dt - prev_dt).days if prev_dt is not None else None
            rows.append({"round": rnd, "team": team, "rest_days": rest})
            last_played[team] = dt          # actualiza “último partido”

    out_path = Path(out_csv)
    pd.DataFrame(rows).to_csv(out_path, index=False)
    print(f"✅ Rest-days guardado en {out_path} ({len(rows)} filas)")
    return pd.DataFrame(rows)


if __name__ == "__main__":
    build_rest_days()
