import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_API_KEY
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType
)
from .const import DOMAIN, CONF_REQUEST_FREQUENCY

class EcoTermConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):

        if user_input is not None:
            api_key = user_input[CONF_API_KEY]
            request_frequency = user_input[CONF_REQUEST_FREQUENCY]
            await self.async_set_unique_id(api_key)
            self._abort_if_unique_id_configured()
            return self.async_create_entry(
                title=f"Ecoterm",
                data={
                    CONF_REQUEST_FREQUENCY: request_frequency
                }
            )

        schema = vol.Schema({
            vol.Required(CONF_API_KEY): TextSelector (
                TextSelectorConfig(
                    type=TextSelectorType.PASSWORD
                ),
            ),
            vol.Required(CONF_REQUEST_FREQUENCY, default=1): NumberSelector (
                NumberSelectorConfig(
                    min=1,
                    max=24,
                    step=1,
                    mode=NumberSelectorMode.BOX
                )
            )
        })

        return self.async_show_form(step_id="user", data_schema=schema)