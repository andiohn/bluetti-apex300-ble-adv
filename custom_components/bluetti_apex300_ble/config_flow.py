from __future__ import annotations

from typing import Any
import voluptuous as vol

from homeassistant import config_entries
from homeassistant.components.bluetooth import BluetoothServiceInfoBleak
from homeassistant.data_entry_flow import FlowResult


from .const import CONF_ADDRESS, CONF_AES_KEY, DOMAIN


class BluettiApex300BleConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle onboarding config flow for Bluetti Apex 300 BLE ADV."""

    VERSION = 1

    def __init__(self) -> None:
        self._discovered_address: str | None = None
        self._discovered_name: str | None = None

    async def async_step_bluetooth(
        self, discovery_info: BluetoothServiceInfoBleak
    ) -> FlowResult:
        """Handle Bluetooth discovery and hand off to onboarding."""
        address = discovery_info.address.upper()
        await self.async_set_unique_id(address)
        self._abort_if_unique_id_configured()

        self._discovered_address = address
        self._discovered_name = discovery_info.name or "Bluetti Apex 300"
        return await self.async_step_onboarding()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Start manual setup at the onboarding step."""
        return await self.async_step_onboarding(user_input)

    async def async_step_onboarding(
        self, user_input: dict[str, Any] | None = None
    ) -> FlowResult:
        """Onboarding step: collect Bluetooth MAC address and 16-byte AES encryption key."""
        errors: dict[str, str] = {}

        if user_input is not None:
            address = user_input[CONF_ADDRESS].strip().upper()
            aes_key = user_input[CONF_AES_KEY].strip()

            try:
                key_bytes = bytes.fromhex(aes_key)
                if len(key_bytes) != 16:
                    errors[CONF_AES_KEY] = "invalid_key_length"
            except ValueError:
                errors[CONF_AES_KEY] = "invalid_hex"

            if not errors:
                await self.async_set_unique_id(address)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(
                    title=self._discovered_name or f"Bluetti Apex 300 ({address})",
                    data={
                        CONF_ADDRESS: address,
                        CONF_AES_KEY: aes_key,
                    },
                )

        if user_input and CONF_ADDRESS in user_input:
            address_field = vol.Required(CONF_ADDRESS, default=user_input[CONF_ADDRESS])
        elif self._discovered_address:
            address_field = vol.Required(CONF_ADDRESS, default=self._discovered_address)
        else:
            address_field = vol.Required(CONF_ADDRESS)

        if user_input and CONF_AES_KEY in user_input:
            key_field = vol.Required(CONF_AES_KEY, default=user_input[CONF_AES_KEY])
        else:
            key_field = vol.Required(CONF_AES_KEY)

        schema = vol.Schema({address_field: str, key_field: str})

        return self.async_show_form(
            step_id="onboarding",
            data_schema=schema,
            errors=errors,
            description_placeholders={
                "device_name": self._discovered_name or "Bluetti Apex 300",
            },
        )
