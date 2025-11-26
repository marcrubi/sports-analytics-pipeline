# ── src/features/build_features.py ───────────────────────────────
"""
Construye el dataset modelable a partir de los tres CSV que deja
run_scraper.py:

    • data/raw/matches_laliga.csv
    • data/raw/elo_by_round.csv
    • data/raw/standings_by_round.csv

Produce un único archivo limpio en ROLLING_DATA_CSV con:
    · rolling_<W>               (media móvil)
    · trend_                    (último – media)
    · diff_/ratio_              (local-visitante)
    · elo_home / elo_away
    · pts_cum_home / …          (clasificación acumulada)
"""

from pathlib import Path
import pandas as pd
from src.config import (
    RAW_MATCHES_CSV,
    RAW_ELO_CSV,
    RAW_STANDINGS_CSV,
    ROLLING_DATA_CSV,
)

# ───────── CONFIG ────────────────────────────────────────────────
WINDOW           = 5            # partidos para la media móvil
CORNER_THRESHOLD = 9.5          # target ∑corners ≥ 10
STATS_COLS = [
    # -- métricas que vienen del scraper (coinciden con KEY_MAP) --
    "corners", "xg",
    "possession",
    "totalShots", "shotsOnTarget", "shotsOffTarget",
    "blockedShots",
    "shotsInsideBox", "shotsOutsideBox",
    "passes", "accuratePasses",
    "accurateCrosses", "crosses",
    "accurateLongBalls",
    "finalThirdPhase", "finalThirdEntries",
    "interceptions", "recoveries",
    "clearances", "goalKicks", "throwIns",
    "freeKicks", "fouls", "fouledFinalThird",
    "offsides", "yellowCards", "redCards",
    "saves", "diveSaves", "highClaims", "penaltySaves",
    "bigChances", "bigChancesMissed", "bigChanceScored",
    "errorsLeadToGoal", "errorsLeadToShot", "goalsPrevented",
    "punches",
    "duelsPercent", "groundDuelsPercent", "aerialDuelsPercent",
    "dribblesPercent", "tacklesPercent",
    "totalTackles", "dispossessed",
    "hitWoodwork", "touchesBox",
]
# ─────────────────────────────────────────────────────────────────


def _melt_matches(df_matches: pd.DataFrame) -> pd.DataFrame:
    """
    Convierte el CSV de partidos a formato largo:
        (date, team, opponent, home_away, <stats…>)
    """
    home_cols = {f"home_{c}": c for c in STATS_COLS}
    away_cols = {f"away_{c}": c for c in STATS_COLS}

    h_df = df_matches[["date", "round", "home", "away"] + list(home_cols)].copy()
    a_df = df_matches[["date", "round", "away", "home"] + list(away_cols)].copy()

    h_df.rename(columns=home_cols, inplace=True)
    a_df.rename(columns=away_cols, inplace=True)

    h_df.columns = ["date", "round", "team", "opponent"] + STATS_COLS
    a_df.columns = h_df.columns                               # misma orden
    h_df["home_away"] = "home"
    a_df["home_away"] = "away"

    return (
        pd.concat([h_df, a_df], ignore_index=True)
          .sort_values(["team", "date"])
          .reset_index(drop=True)
    )


def _add_rolling_and_trend(long_df: pd.DataFrame) -> pd.DataFrame:
    """
    Para cada métrica crea:
        · <metric>_rolling_<W>
        · trend_<metric>   (último – media W)
    """
    for col in STATS_COLS:
        roll = f"{col}_rolling_{WINDOW}"
        long_df[roll] = (
            long_df.groupby("team")[col]
                   .transform(lambda s: s.shift(1).rolling(WINDOW).mean())
        )
        prev = long_df.groupby("team")[col].shift(1)
        long_df[f"trend_{col}"] = prev - long_df[roll]
    return long_df


def build_features() -> pd.DataFrame:
    # ------------------------------------------------------------------
    matches = pd.read_csv(RAW_MATCHES_CSV, parse_dates=["date"])
    elo     = pd.read_csv(RAW_ELO_CSV)           # round, team, elo
    standings = pd.read_csv(RAW_STANDINGS_CSV)   # round, team, pts_cum…

    # ── target --------------------------------------------------------
    matches["over_9.5"] = (
        (matches["home_corners"] + matches["away_corners"]) >= CORNER_THRESHOLD
    ).astype(int)

    # ── formato largo + rolling/trend --------------------------------
    long_df = _melt_matches(matches)
    long_df = _add_rolling_and_trend(long_df)

    feats_cols = [c for c in long_df.columns if "_rolling_" in c or "trend_" in c]

    # sub-df solo con features
    long_feats = long_df[["date", "round", "team", "home_away"] + feats_cols]

    # ── merge de features a cada partido -----------------------------
    for side in ("home", "away"):
        merged = long_feats.rename(
            columns=lambda c: f"{side}_{c}" if c in feats_cols else c
        )
        matches = matches.merge(
            merged,
            how="left",
            left_on=["date", "round", side],
            right_on=["date", "round", "team"],
            suffixes=("", f"_{side}")
        ).drop(columns=["team"])

    # ── Elo + standings ----------------------------------------------
    for side in ("home", "away"):
        matches = matches.merge(
            elo.rename(columns={"team": side, "elo": f"{side}_elo"}),
            on=["round", side],
            how="left"
        ).merge(
            standings.rename(columns={
                "team": side,
                "pts_cum": f"{side}_pts_cum",
                "gd_cum":  f"{side}_gd_cum",
                "position":f"{side}_rank"}
            ),
            on=["round", side],
            how="left"
        )

    # ── diff / ratio de rolling + trend ------------------------------
    for base in feats_cols:
        h, a = f"home_{base}", f"away_{base}"
        matches[f"diff_{base}"]  = matches[h] - matches[a]
        matches[f"ratio_{base}"] = (matches[h] + 1e-6) / (matches[a] + 1e-6)

    # ── columnas finales ---------------------------------------------
    final_cols = (
        ["round", "date", "home", "away", "over_9.5",
         "home_elo", "away_elo",
         "home_pts_cum", "away_pts_cum",
         "home_rank", "away_rank"] +
        [c for c in matches.columns if
            any(k in c for k in ("_rolling_", "trend_", "diff_", "ratio_"))]
    )

    df_final = (
        matches[final_cols]
            .dropna()
            .sort_values(["round", "date"])
            .reset_index(drop=True)
    )

    # ── guardado -----------------------------------------------------
    Path(ROLLING_DATA_CSV).parent.mkdir(parents=True, exist_ok=True)
    df_final.to_csv(ROLLING_DATA_CSV, index=False)
    print(f"✅  Guardado {len(df_final)} filas con features en '{ROLLING_DATA_CSV}'")
    return df_final


if __name__ == "__main__":
    build_features()
