# main.py

import random
import time
from datetime import datetime

import pandas as pd

from src.config import RAW_DIR, DERBIS
from src.scraper.matches   import get_current_season_id, get_all_finished_matches
from src.scraper.stats     import get_match_stats, get_match_events
from src.scraper.standings import get_current_standings, get_team_position
from src.utils.io          import save_json, save_df

def build_raw_dataset():
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    # 1) Season & standings
    season_id = get_current_season_id()
    standings = get_current_standings(season_id)
    save_json(standings, RAW_DIR / "standings_response.json")
    print(f"→ Temporada actual: {season_id}\n")

    # 2) Matches loop
    matches = get_all_finished_matches(season_id)
    rows = []
    for i, m in enumerate(matches, start=1):
        hid, aid = m["homeTeam"]["id"], m["awayTeam"]["id"]
        stats = get_match_stats(m["id"])
        ev    = get_match_events(m["id"], hid, aid)
        stats.update(ev)

        # goles por mitad
        stats["home_goals_first_half"]  = sum(1 for x in ev["home_goal_minutes"] if x <= 45)
        stats["home_goals_second_half"] = sum(1 for x in ev["home_goal_minutes"] if x > 45)
        stats["away_goals_first_half"]  = sum(1 for x in ev["away_goal_minutes"] if x <= 45)
        stats["away_goals_second_half"] = sum(1 for x in ev["away_goal_minutes"] if x > 45)

        # primer gol/concedido
        all_goals = ev["home_goal_minutes"] + ev["away_goal_minutes"]
        if all_goals:
            mf = min(all_goals)
            stats["minute_first_goal"]     = mf
            stats["minute_first_conceded"] = (
                min(ev["away_goal_minutes"]) if mf in ev["away_goal_minutes"]
                else min(ev["home_goal_minutes"])
            )
        else:
            stats["minute_first_goal"] = stats["minute_first_conceded"] = 0

        # campos básicos y cálculo de derbi
        ts = m.get("startTimestamp", 0)
        dt = datetime.fromtimestamp(ts)
        home, away = m["homeTeam"]["name"], m["awayTeam"]["name"]
        stats.update({
            "match_date":     dt.strftime("%Y-%m-%d"),
            "match_time":     dt.strftime("%H:%M:%S"),
            "match_round":    m.get("seasonRound", {}).get("round", 0),
            "derby":          int((home, away) in DERBIS or (away, home) in DERBIS),
            "home_position":  get_team_position(home, standings),
            "away_position":  get_team_position(away, standings),
            "match_id":       m["id"],
            "home":           home,
            "away":           away,
            "home_goals":     m.get("homeScore", {}).get("current", 0),
            "away_goals":     m.get("awayScore", {}).get("current", 0),
            "home_is_home":   True,
            "away_is_home":   False,
        })

        # evita None
        for k, v in stats.items():
            if v is None:
                stats[k] = 0

        rows.append(stats)

        print(
            f"{home} vs {away} → Corners {stats['home_corners']}-"
            f"{stats['away_corners']} | Goles {stats['home_goals']}-"
            f"{stats['away_goals']} | Pos {stats['home_position']}-"
            f"{stats['away_position']}"
        )

        # guardado parcial cada 30
        if i % 30 == 0 or i == len(matches):
            df = pd.DataFrame(rows)
            save_df(df, RAW_DIR / "full_stats_laliga.csv")
            print(f"\n💾 Guardado parcial: {i} partidos\n")
        if i % 30 == 0:
            print("⏳ Pausa larga…")
            time.sleep(random.uniform(10, 15))

    print("✅ Dataset completo en:", RAW_DIR / "full_stats_laliga.csv")

if __name__ == "__main__":
    build_raw_dataset()
