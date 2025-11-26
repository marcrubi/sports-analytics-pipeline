# ── src/scraper/stats.py ──────────────────────────────────────────
from collections import Counter
from pathlib import Path
import json, sys
from src.scraper.fast_client import FastClient

KEY_MAP = {
    "cornerKicks":           ("home_corners", "away_corners"),
    "expectedGoals":         ("home_xg", "away_xg"),
    "ballPossession":        ("home_possession", "away_possession"),
    "totalShotsOnGoal":      ("home_totalShots", "away_totalShots"),
    "shotsOnGoal":           ("home_shotsOnTarget", "away_shotsOnTarget"),
    "shotsOffGoal":          ("home_shotsOffTarget", "away_shotsOffTarget"),
    "blockedScoringAttempt": ("home_blockedShots", "away_blockedShots"),
    "totalShotsInsideBox":   ("home_shotsInsideBox", "away_shotsInsideBox"),
    "totalShotsOutsideBox":  ("home_shotsOutsideBox", "away_shotsOutsideBox"),
    "passes":                ("home_passes", "away_passes"),
    "accuratePasses":        ("home_accuratePasses", "away_accuratePasses"),
    "accurateCross":         ("home_accurateCrosses", "away_accurateCrosses"),
    "totalCrosses":          ("home_crosses", "away_crosses"),
    "accurateLongBalls":     ("home_accurateLongBalls", "away_accurateLongBalls"),
    "finalThirdPhaseStatistic": ("home_finalThirdPhase", "away_finalThirdPhase"),
    "finalThirdEntries":     ("home_finalThirdEntries", "away_finalThirdEntries"),
    "interceptionWon":       ("home_interceptions", "away_interceptions"),
    "ballRecovery":          ("home_recoveries", "away_recoveries"),
    "totalClearance":        ("home_clearances", "away_clearances"),
    "goalKicks":             ("home_goalKicks", "away_goalKicks"),
    "throwIns":              ("home_throwIns", "away_throwIns"),
    "freeKicks":             ("home_freeKicks", "away_freeKicks"),
    "fouls":                 ("home_fouls", "away_fouls"),
    "fouledFinalThird":      ("home_fouledFinalThird", "away_fouledFinalThird"),
    "offsides":              ("home_offsides", "away_offsides"),
    "yellowCards":           ("home_yellowCards", "away_yellowCards"),
    "goalkeeperSaves":       ("home_saves", "away_saves"),
    "diveSaves":             ("home_diveSaves", "away_diveSaves"),
    "highClaims":            ("home_highClaims", "away_highClaims"),
    "bigChanceCreated":      ("home_bigChances", "away_bigChances"),
    "bigChanceMissed":       ("home_bigChancesMissed", "away_bigChancesMissed"),
    "duelWonPercent":        ("home_duelsPercent", "away_duelsPercent"),
    "groundDuelsPercentage": ("home_groundDuelsPercent", "away_groundDuelsPercent"),
    "aerialDuelsPercentage": ("home_aerialDuelsPercent", "away_aerialDuelsPercent"),
    "dribblesPercentage":    ("home_dribblesPercent", "away_dribblesPercent"),
    "wonTacklePercent":      ("home_tacklesPercent", "away_tacklesPercent"),
    "totalTackle":           ("home_totalTackles", "away_totalTackles"),
    "dispossessed":          ("home_dispossessed", "away_dispossessed"),
    "hitWoodwork":           ("home_hitWoodwork", "away_hitWoodwork"),
    "touchesInOppBox":       ("home_touchesBox", "away_touchesBox"),
    "redCards":              ("home_redCards", "away_redCards"),
    "bigChanceScored":       ("home_bigChanceScored", "away_bigChanceScored"),
    "errorsLeadToGoal":      ("home_errorsLeadToGoal", "away_errorsLeadToGoal"),
    "goalsPrevented":        ("home_goalsPrevented", "away_goalsPrevented"),
    "punches":               ("home_punches", "away_punches"),
    "accurateThroughBall":   ("home_accurateThroughBall", "away_accurateThroughBall"),
    "errorsLeadToShot":      ("home_errorsLeadToShot", "away_errorsLeadToShot"),
    "penaltySaves":          ("home_penaltySaves", "away_penaltySaves"),
}

# Para audit-log global
UNKNOWN_COUNTER: Counter[str] = Counter()

# ---------- 2) Estadísticas numéricas “/statistics” --------------
def get_match_stats(client: FastClient, match_id: int) -> dict:
    data = client.fetch_json(f"/event/{match_id}/statistics")

    result = {col: 0.0 for pair in KEY_MAP.values() for col in pair}

    for section in data.get("statistics", []):
        if section.get("period") != "ALL":
            continue
        for group in section.get("groups", []):
            for stat in group.get("statisticsItems", []):
                key      = stat.get("key")
                raw_hv   = stat.get("homeValue") or stat.get("home")
                raw_av   = stat.get("awayValue") or stat.get("away")

                try:
                    hv = float(str(raw_hv).rstrip('%'))
                except (TypeError, ValueError):
                    hv = 0.0
                try:
                    av = float(str(raw_av).rstrip('%'))
                except (TypeError, ValueError):
                    av = 0.0

                if key not in KEY_MAP:
                    UNKNOWN_COUNTER[key] += 1
                    continue

                h_col, a_col    = KEY_MAP[key]
                result[h_col]   = hv
                result[a_col]   = av
                if key == "accurateCross":
                    result["home_crosses"] = float(stat.get("homeTotal", 0))
                    result["away_crosses"] = float(stat.get("awayTotal", 0))
        break

    return result

# ---------- 3) Eventos (goles, rojas) “/incidents” ---------------
def get_match_events(client: FastClient,
                     match_id: int) -> dict:
    # 👈  endpoint corregido
    data = client.fetch_json(f"/event/{match_id}/incidents")

    home_goals, away_goals = [], []
    home_red,   away_red   = 0, 0

    for e in data.get("incidents", []):
        typ   = e.get("incidentType")        # ej. 'goal', 'card'
        is_h  = bool(e.get("isHome"))        # True = local
        minute= e.get("time", 0)

        if typ == "goal":
            (home_goals if is_h else away_goals).append(minute)

        elif typ == "card" and e.get("incidentClass") == "red":
            if is_h:
                home_red += 1
            else:
                away_red += 1

    return {
        "home_goal_minutes": home_goals,
        "away_goal_minutes": away_goals,
    }

# ---------- 4) Helper: dump rapidito para un partido -------------
def _quick_demo(match_id: int):
    cli = FastClient()
    stats  = get_match_stats(cli, match_id)
    events = get_match_events(cli, match_id)
    cli.close()

    print(json.dumps({**stats, **events}, indent=2))
    if UNKNOWN_COUNTER:
        print("\n[WARN] Claves  sin mapear:")
        for k, n in UNKNOWN_COUNTER.most_common():
            print(f"  {k:<30s}  ({n} veces)")

# ---------- 5) CLI -----------------------------------------------
if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Uso:  python -m src.scraper.stats <match_id>")
        sys.exit(1)

    _quick_demo(int(sys.argv[1]))
