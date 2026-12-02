import asyncio
import json
import logging
from typing import Any

import aiohttp
from bs4 import BeautifulSoup

from .model import EcoTermData

LOGIN_URL = "https://ecoterm.odecet.eu"
DATA_URL = "https://ecoterm.odecet.eu/api/my/readings"
REQUEST_TIMEOUT = aiohttp.ClientTimeout(total=30)

_LOGGER = logging.getLogger(__name__)


class EcoTermError(Exception):
    """Base exception for EcoTerm API errors."""


class EcoTermAuthError(EcoTermError):
    """EcoTerm rejected the configured credentials."""


class EcoTermApiError(EcoTermError):
    """EcoTerm could not return valid readings."""


class EcoTermApiClient:

    def __init__(self, api_key, session: aiohttp.ClientSession) -> None:
        self._api_key = api_key
        self._session = session

    async def _request(
        self,
        method: str,
        url: str,
        *,
        json_response: bool = False,
        **kwargs: Any,
    ) -> Any:
        """Perform an HTTP request with consistent status and timeout handling."""
        try:
            async with self._session.request(
                method, url, timeout=REQUEST_TIMEOUT, **kwargs
            ) as response:
                if response.status in (401, 403):
                    raise EcoTermAuthError("EcoTerm rejected the request")
                if response.status != 200:
                    raise EcoTermApiError(f"EcoTerm returned HTTP {response.status}")
                if json_response:
                    body = await response.text()
                    try:
                        return json.loads(body)
                    except json.JSONDecodeError as err:
                        # EcoTerm can redirect failed logins back to its HTML
                        # sign-in page with HTTP 200 instead of returning 401.
                        if "__RequestVerificationToken" in body or "<html" in body.lower():
                            raise EcoTermAuthError("EcoTerm rejected the API key") from err
                        raise EcoTermApiError("EcoTerm returned invalid JSON") from err
                return await response.text()
        except (EcoTermAuthError, EcoTermApiError):
            raise
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError) as err:
            raise EcoTermApiError(f"Could not complete EcoTerm request: {err}") from err

    async def _async_login(self) -> None:
        html = await self._request("GET", LOGIN_URL)
        soup = BeautifulSoup(html, "html.parser")
        token_input = soup.find("input", {"name": "__RequestVerificationToken"})
        if token_input is None or not token_input.get("value"):
            raise EcoTermApiError("Invalid or missing __RequestVerificationToken")

        payload = {
            "__RequestVerificationToken": token_input["value"],
            "id": self._api_key,
            "password": "NULL"
        }

        await self._request("POST", LOGIN_URL, data=payload)

    async def async_get_readings(self) -> EcoTermData:
        try:
            try:
                payload = await self._request(
                    "GET", DATA_URL, json_response=True
                )
            except EcoTermAuthError:
                _LOGGER.debug("Session expired, re-authenticating...")
                await self._async_login()
                payload = await self._request("GET", DATA_URL, json_response=True)
            return EcoTermData.from_dict(payload)
        except (KeyError, TypeError, ValueError) as err:
            raise EcoTermApiError(f"Could not fetch readings from EcoTerm: {err}") from err
