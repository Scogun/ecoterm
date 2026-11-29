"""Config flow for EcoTerm."""

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_API_KEY
from homeassistant.core import callback
from homeassistant.helpers.aiohttp_client import async_create_clientsession
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import EcoTermApiClient, EcoTermApiError, EcoTermAuthError
from .const import CONF_REQUEST_FREQUENCY, DOMAIN


def _frequency_selector() -> NumberSelector:
    return NumberSelector(
        NumberSelectorConfig(min=1, max=24, step=1, mode=NumberSelectorMode.BOX)
    )


def _api_key_selector() -> TextSelector:
    return TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))


async def _validate_api_key(hass, api_key: str) -> None:
    """Raise an API error if the key cannot read EcoTerm data."""
    client = EcoTermApiClient(api_key, async_create_clientsession(hass))
    await client.async_get_readings()


class EcoTermConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle setup and credential recovery."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            api_key = user_input[CONF_API_KEY]
            await self.async_set_unique_id(api_key)
            self._abort_if_unique_id_configured()
            try:
                await _validate_api_key(self.hass, api_key)
            except EcoTermAuthError:
                errors["invalid_auth"] = "invalid_auth"
            except EcoTermApiError:
                errors["cannot_connect"] = "cannot_connect"
            else:
                return self.async_create_entry(
                    title="EcoTerm",
                    data={
                        CONF_REQUEST_FREQUENCY: user_input[CONF_REQUEST_FREQUENCY],
                    },
                )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_API_KEY): _api_key_selector(),
                    vol.Required(CONF_REQUEST_FREQUENCY, default=1): _frequency_selector(),
                }
            ),
            errors=errors,
        )

    async def async_step_reauth(self, entry_data):
        """Start reauthentication for an existing entry."""
        self._reauth_entry = self.hass.config_entries.async_get_entry(
            self.context["entry_id"]
        )
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None):
        """Validate and store a replacement API key."""
        errors = {}
        if user_input is not None:
            api_key = user_input[CONF_API_KEY]
            try:
                await _validate_api_key(self.hass, api_key)
            except EcoTermAuthError:
                errors["invalid_auth"] = "invalid_auth"
            except EcoTermApiError:
                errors["cannot_connect"] = "cannot_connect"
            else:
                return self.async_update_reload_and_abort(
                    self._reauth_entry,
                    unique_id=api_key,
                    data=dict(self._reauth_entry.data),
                    reason="reauth_successful",
                )

        return self.async_show_form(
            step_id="reauth_confirm",
            data_schema=vol.Schema({vol.Required(CONF_API_KEY): _api_key_selector()}),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return EcoTermOptionsFlow()


class EcoTermOptionsFlow(config_entries.OptionsFlowWithReload):
    """Allow changing the polling interval after setup."""

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            return self.async_create_entry(title="", data=user_input)

        frequency = self.config_entry.options.get(
            CONF_REQUEST_FREQUENCY,
            self.config_entry.data.get(CONF_REQUEST_FREQUENCY, 1),
        )
        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required(
                        CONF_REQUEST_FREQUENCY, default=frequency
                    ): _frequency_selector(),
                }
            ),
        )
