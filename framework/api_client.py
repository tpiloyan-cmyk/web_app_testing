import logging
from typing import Dict, Optional
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logger = logging.getLogger(__name__)

class TwitchApiClient:
    def __init__(
        self,
        base_url: str,
        timeout: int = 10,
        default_headers: Optional[Dict[str, str]] = None,
    ):
        self.base_url = base_url
        self.timeout = timeout
        self.default_headers = default_headers or {}
        self.session = self._create_session()

    def _create_session(self) -> requests.Session:
        session = requests.Session()
        retry_strategy = Retry(
            total=3,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        return session

    def get(
        self,
        endpoint: str = "",
        params: Optional[dict] = None,
        headers: Optional[Dict[str, str]] = None,
        raise_for_status: bool = True,
    ) -> requests.Response:
        url = f"{self.base_url}{endpoint}"
        logger.info(f"GET {url}")
        merged_headers = {**self.default_headers, **(headers or {})}
        try:
            response = self.session.get(
                url, params=params, headers=merged_headers, timeout=self.timeout
            )
            if raise_for_status:
                response.raise_for_status()
            return response
        except requests.RequestException as e:
            logger.error(f"Request failed: {e}")
            raise

    def health_check(self) -> dict:
        response = self.get()
        return {
            "status_code": response.status_code,
            "response_time": response.elapsed.total_seconds(),
            "content_length": len(response.content),
        }

    def close(self):
        self.session.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()