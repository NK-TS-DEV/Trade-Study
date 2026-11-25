import requests
from requests import Response


class CoinMarketClient:
    def __init__(
        self,
        api_key: str,
        primary_base_url: str = "https://pro-api.coinmarketcap.com",
        fallback_base_url: str | None = None,
        timeout: float = 10.0,
    ):
        self.api_key = api_key
        self.base_urls = [primary_base_url.rstrip("/")]
        if fallback_base_url:
            self.base_urls.append(fallback_base_url.rstrip("/"))
        self.timeout = timeout

        self.session = requests.Session()
        self.session.headers.update(
            {
                "Accept": "application/json",
                "X-CMC_PRO_API_KEY": self.api_key,
            }
        )

    def get_quotes_by_symbols(self, symbols: list[str], convert: str = "USD") -> dict:
        if not symbols:
            return {}

        params = {
            "symbol": ",".join(s.upper() for s in symbols),
            "convert": convert,
        }
        last_error: Exception | None = None

        for base_url in self.base_urls:
            url = f"{base_url}/v1/cryptocurrency/quotes/latest"
            try:
                resp: Response = self.session.get(url, params=params, timeout=self.timeout)
                resp.raise_for_status()
                payload = resp.json()

                status = payload.get("status", {})
                if status.get("error_code", 0) != 0:
                    raise RuntimeError(f"CMC API error: {status.get('error_message')}")

                return payload.get("data", {})
            except (requests.RequestException, RuntimeError, ValueError) as exc:
                last_error = exc
                # Пробуем следующий URL (fallback), если он задан
                continue

        raise RuntimeError(f"All market data URLs failed: {last_error}") from last_error

    def close(self) -> None:
        self.session.close()

    def get_listings(self, limit: int = 100, convert: str = "USD") -> list[dict]:
        params: dict[str, str | int | float | None] = {
            "start": 1,
            "limit": limit,
            "convert": convert,
        }
        last_error: Exception | None = None

        for base_url in self.base_urls:
            url = f"{base_url}/v1/cryptocurrency/listings/latest"
            try:
                resp = self.session.get(url, params=params, timeout=self.timeout)
                resp.raise_for_status()
                payload = resp.json()

                status = payload.get("status", {})
                if status.get("error_code", 0) != 0:
                    raise RuntimeError(f"CMC API error: {status.get('error_message')}")

                return payload.get("data", [])
            except (requests.RequestException, RuntimeError, ValueError) as exc:
                last_error = exc
                continue

        raise RuntimeError(f"All market data URLs failed: {last_error}") from last_error
