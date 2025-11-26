# src/scraper/browser_client.py

class FastClient:
    def __init__(self, *args, **kwargs):
        print("⚠️  Modo Demostración: Este cliente no conecta a la API real.")

    def fetch_json(self, endpoint: str) -> dict:
        # Retorna una estructura vacía para que el código no rompa inmediatamente
        # o puedes devolver datos falsos si quieres currártelo más.
        return {}

    def close(self):
        pass