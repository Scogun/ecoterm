import asyncio
import logging

import aiohttp
from bs4 import BeautifulSoup

from .model import EcoTermData

LOGIN_URL = "https://ecoterm.odecet.eu"
DATA_URL = "https://ecoterm.odecet.eu/api/my/readings"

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

    async def _async_login(self) -> None:
        async with self._session.get(LOGIN_URL) as login_page:
            login_page.raise_for_status()
            html = await login_page.text()
        soup = BeautifulSoup(html, "html.parser")
        token_input = soup.find("input", {"name": "__RequestVerificationToken"})
        if token_input is None or not token_input.get("value"):
            raise EcoTermApiError("Invalid or missing __RequestVerificationToken")

        payload = {
            "__RequestVerificationToken": token_input["value"],
            "id": self._api_key,
            "password": "NULL"
        }

        async with self._session.post(LOGIN_URL, data=payload) as post_resp:
            post_resp.raise_for_status()
            await post_resp.text()

    async def async_get_readings(self) -> EcoTermData:
        try:
            async with self._session.get(DATA_URL) as response:
                if response.status in (401, 403):
                    _LOGGER.debug("Session expired, re-authenticating...")
                    await self._async_login()
                    async with self._session.get(DATA_URL) as retry_response:
                        if retry_response.status in (401, 403):
                            retry_response.raise_for_status()
                        if retry_response.status != 200:
                            raise EcoTermApiError(
                                f"EcoTerm returned HTTP {retry_response.status} after re-login"
                            )
                        payload = await retry_response.json()
                        return EcoTermData.from_dict(payload)

                if response.status != 200:
                    raise EcoTermApiError(f"EcoTerm returned HTTP {response.status}")

                payload = await response.json()
                return EcoTermData.from_dict(payload)
        except aiohttp.ClientResponseError as err:
            if err.status in (401, 403):
                raise EcoTermAuthError("EcoTerm rejected the API key or login") from err
            raise EcoTermApiError(f"EcoTerm returned HTTP {err.status}") from err
        except (
            aiohttp.ClientError,
            asyncio.TimeoutError,
            KeyError,
            TypeError,
            ValueError,
        ) as err:
            raise EcoTermApiError(f"Could not fetch readings from EcoTerm: {err}") from err
