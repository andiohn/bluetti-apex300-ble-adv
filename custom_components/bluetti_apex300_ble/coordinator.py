from __future__ import annotations

import logging

from homeassistant.components import bluetooth
from homeassistant.components.bluetooth import (
    BluetoothCallbackMatcher,
    BluetoothChange,
    BluetoothScanningMode,
    BluetoothServiceInfoBleak,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import CALLBACK_TYPE, HomeAssistant, callback
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .const import CONF_ADDRESS, CONF_AES_KEY, POWEROAK_COMPANY_ID
from .decoder import BluettiAdvDecoder

_LOGGER = logging.getLogger(__name__)


class BluettiApex300BleCoordinator(DataUpdateCoordinator[dict]):
    """Passive BLE ADV coordinator for Bluetti Apex 300."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(
            hass,
            logger=_LOGGER,
            name=f"Bluetti Apex 300 BLE ({entry.data[CONF_ADDRESS]})",
        )
        self.address: str = entry.data[CONF_ADDRESS].strip().upper()
        self.decoder = BluettiAdvDecoder(entry.data[CONF_AES_KEY])
        self._unsub_bt: CALLBACK_TYPE | None = None

    @callback
    def _handle_advertisement(
        self,
        service_info: BluetoothServiceInfoBleak,
        change: BluetoothChange,
    ) -> None:
        raw = service_info.manufacturer_data.get(POWEROAK_COMPANY_ID)
        if not raw:
            return
        state, changed = self.decoder.decode_manufacturer_payload(raw, service_info.rssi)
        if changed or not self.data:
            self.async_set_updated_data(dict(state))

    async def async_start_listening(self) -> None:
        matcher = BluetoothCallbackMatcher(
            address=self.address,
            connectable=False,
        )
        self._unsub_bt = bluetooth.async_register_callback(
            self.hass,
            self._handle_advertisement,
            matcher,
            BluetoothScanningMode.PASSIVE,
        )

    async def async_stop_listening(self) -> None:
        if self._unsub_bt:
            self._unsub_bt()
            self._unsub_bt = None
