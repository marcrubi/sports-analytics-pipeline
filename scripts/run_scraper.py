# ── src/scraper/run_scraper.py ─────────────────────────────────────────────

from pathlib import Path
import pandas as pd

from src.scraper.fast_client import FastClient
from src.scraper.matches     import (
    get_current_season_id,
    get_all_finished_matches,
)
from src.scraper.stats       import get_match_stats, get_match_events
from src.scraper.elo         import build_elo
from src.scraper.standings   import build_standings_by_round

# --------------------------------------------------------------------------
RAW_CSV_MATCHES = Path("data/raw/matches_sample.csv")
RAW_CSV_MATCHES.parent.mkdir(parents=True, exist_ok=True)
MAX_WORKERS     = 4          # pon 1 si tu conexión o la API sufre
# --------------------------------------------------------------------------


def _row_from_event(client, event: dict) -> dict:
    hid = event["homeTeam"]["id"]
    aid = event["awayTeam"]["id"]

    stats  = get_match_stats(client, event["id"])
    events = get_match_events(client, event["id"])
    stats.update(events)

    stats.update(
        match_id   = event["id"],
        home       = event["homeTeam"]["name"],
        away       = event["awayTeam"]["name"],
        date       = event["date"].isoformat(),          # 2025-05-19T18:11:12+00:00
        round      = int(event["round"]),
        home_score = event["homeScore"],
        away_score = event["awayScore"],
        homeTeamId = hid,
        awayTeamId = aid,
    )
    return stats


def scrape_matches() -> Path:
    """Scrapea todos los partidos acabados y devuelve la ruta del CSV."""
    cli = FastClient()                             # handshake 1×
    season_id = get_current_season_id(cli)
    events    = get_all_finished_matches(cli, season_id)

    # —— opcional: multiproceso (usa el mismo Chrome, no Selenium por hilo) —
    rows = []
    for ev in events:
        rows.append(_row_from_event(cli, ev))

    df = pd.DataFrame(rows)
    df.to_csv(RAW_CSV_MATCHES, index=False)
    print(f"\n✅ Partidos guardados en {RAW_CSV_MATCHES}  ({len(df)} filas)")
    cli.close()
    return RAW_CSV_MATCHES


# ────────────────────────────────────────────────────────────────────────────
def main() -> None:
    csv_path = scrape_matches()

    # Genera Elo y standings usando ese mismo CSV
    build_elo(matches_csv=str(csv_path),
              out_csv="data/raw/elo_by_round.csv")

    build_standings_by_round(matches_csv=str(csv_path),
                             out_csv="data/raw/standings_by_round.csv")


if __name__ == "__main__":
    main()
