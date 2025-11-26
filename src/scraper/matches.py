# src/scraper/matches.py

import time
import datetime
from _datetime import timezone
from src.config import TOURNAMENT_ID
from src.scraper.fast_client import FastClient


def get_current_season_id(client: FastClient):
    endpoint = f"/unique-tournament/{TOURNAMENT_ID}/seasons"
    data = client.fetch_json(endpoint)
    now = int(time.time())
    try:
        return data["seasons"][0]["id"]
    except (KeyError, IndexError):
        raise ValueError("Error al econtrar la temporada")

def get_all_finished_matches(client: FastClient, season_id: int) -> list:
    print("Listando partidos terminados…")
    results = []
    page = 0

    while True:
        endpoint = f"/unique-tournament/{TOURNAMENT_ID}/season/{season_id}/events/last/{page}"
        data = client.fetch_json(endpoint)
        events = data.get("events", [])
        if not events:
            print(f"✅ Página {page} vacía. Fin de paginación.")
            break

        # Filtra solo los que ya han terminado
        finished = [m for m in events if m.get("status", {}).get("code") == 100]

        for m in finished:
            # 1) Fecha UTC a partir de currentPeriodStartTimestamp (segundos)
            ts = m.get("time", {}).get("currentPeriodStartTimestamp")
            if ts is None:
                raise KeyError(f"Falta currentPeriodStartTimestamp en evento {m.get('id')}")
            fecha_utc = datetime.datetime.fromtimestamp(ts, tz=timezone.utc)

            # 2) Jornada (roundInfo.round)
            round_info = m.get("roundInfo", {})
            if "round" not in round_info:
                raise KeyError(f"Falta roundInfo.round en evento {m.get('id')}")
            jornada = round_info["round"]

            home_score = m.get("homeScore", {}).get("normaltime", 0)
            away_score = m.get("awayScore", {}).get("normaltime", 0)

            # Inyecta los campos en el dict del partido
            m["date"] = fecha_utc
            m["round"]  = jornada
            m["homeScore"] = home_score
            m["awayScore"] = away_score

            results.append(m)

        print(f"  Página {page}: {len(finished)} partidos añadidos.")
        page += 1

    print(f"{len(results)} partidos terminados encontrados.\n")
    return results
