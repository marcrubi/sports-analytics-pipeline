import pandas as pd
from pathlib import Path


def build_standings_by_round(
        matches_csv: str = "data/raw/full_stats_laliga.csv",
        out_csv: str     = "data/raw/standings_by_round.csv"
) -> pd.DataFrame:
    m = pd.read_csv(matches_csv)
    m = m[["round", "home", "away", "home_score", "away_score"]]

    rows = []
    for _, r in m.iterrows():
        # resultado → puntos
        h_pts = 3 if r["home_score"] > r["away_score"] else 1 if r["home_score"] == r["away_score"] else 0
        a_pts = 3 if r["away_score"] > r["home_score"] else 1 if r["home_score"] == r["away_score"] else 0

        # fila equipo local
        rows.append(dict(
            round=int(r["round"]), team=r["home"], side="home",
            pts=h_pts, gf=r["home_score"], ga=r["away_score"]
        ))
        # fila equipo visitante
        rows.append(dict(
            round=int(r["round"]), team=r["away"], side="away",
            pts=a_pts, gf=r["away_score"], ga=r["home_score"]
        ))

    g = pd.DataFrame(rows)

    # ── columnas auxiliares para acumulados por condición ────────────────
    g["match"]           = 1
    g["match_home"]      = (g["side"] == "home").astype(int)
    g["match_away"]      = (g["side"] == "away").astype(int)
    g["pts_home"]        = g["pts"] * g["match_home"]
    g["pts_away"]        = g["pts"] * g["match_away"]

    # ── acumulados ordenados por equipo y jornada ─────────────────────────
    g = (
        g.sort_values(["team", "round"])
         .groupby("team", as_index=False)
         .apply(lambda d: d.assign(
             pts_cum       = d["pts"].cumsum(),
             gf_cum        = d["gf"].cumsum(),
             ga_cum        = d["ga"].cumsum(),
             gd_cum        = d["gf"].cumsum() - d["ga"].cumsum(),
             played        = d["match"].cumsum(),

             pts_home_cum  = d["pts_home"].cumsum(),
             played_home   = d["match_home"].cumsum(),
             pts_away_cum  = d["pts_away"].cumsum(),
             played_away   = d["match_away"].cumsum(),
         ))
         .reset_index(drop=True)
    )

    # ── ranking cada ronda (puntos → GD → GF) ────────────────────────────
    g = (
        g.sort_values(["round", "pts_cum", "gd_cum", "gf_cum"],
                      ascending=[True, False, False, False])
         .assign(position=lambda d: d.groupby("round").cumcount() + 1)
    )

    out_path = Path(out_csv)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    g.to_csv(out_path, index=False)
    print(f"✅ standings_by_round guardado en {out_path}  ({len(g)} filas)")
    return g


if __name__ == "__main__":
    build_standings_by_round()
