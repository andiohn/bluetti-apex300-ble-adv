from __future__ import annotations

from dataclasses import dataclass

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    PERCENTAGE,
    SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfEnergy,
    UnitOfPower,
    UnitOfTemperature,
    UnitOfTime,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import BluettiApex300BleCoordinator


@dataclass(frozen=True, kw_only=True)
class BluettiSensorDescription(SensorEntityDescription):
    state_key: str


SENSOR_DESCRIPTIONS: tuple[BluettiSensorDescription, ...] = (
    BluettiSensorDescription(
        key="battery_soc",
        state_key="battery_soc",
        name="Battery SoC",
        native_unit_of_measurement=PERCENTAGE,
        device_class=SensorDeviceClass.BATTERY,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    BluettiSensorDescription(
        key="battery_soc_fine",
        state_key="battery_soc_fine",
        name="Battery SoC Fine",
        native_unit_of_measurement=PERCENTAGE,
        device_class=SensorDeviceClass.BATTERY,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    BluettiSensorDescription(
        key="battery_voltage_v",
        state_key="battery_voltage_v",
        name="Battery Voltage",
        native_unit_of_measurement=UnitOfElectricPotential.VOLT,
        device_class=SensorDeviceClass.VOLTAGE,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    BluettiSensorDescription(
        key="battery_current_a",
        state_key="battery_current_a",
        name="Battery Current",
        native_unit_of_measurement=UnitOfElectricCurrent.AMPERE,
        device_class=SensorDeviceClass.CURRENT,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    BluettiSensorDescription(
        key="battery_temp_c",
        state_key="battery_temp_c",
        name="Battery Temperature",
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        device_class=SensorDeviceClass.TEMPERATURE,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    BluettiSensorDescription(
        key="remaining_minutes",
        state_key="remaining_minutes",
        name="Remaining Time",
        native_unit_of_measurement=UnitOfTime.MINUTES,
        device_class=SensorDeviceClass.DURATION,
    ),
    BluettiSensorDescription(
        key="input_power_w",
        state_key="input_power_w",
        name="Input Power",
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    BluettiSensorDescription(
        key="output_power_w",
        state_key="output_power_w",
        name="Output Power",
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    BluettiSensorDescription(
        key="pv_power_w",
        state_key="pv_power_w",
        name="Solar PV Power",
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    BluettiSensorDescription(
        key="ac_output_power_w",
        state_key="ac_output_power_w",
        name="AC Output Power",
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    BluettiSensorDescription(
        key="active_ac_power_w",
        state_key="active_ac_power_w",
        name="Active AC Port Power",
        native_unit_of_measurement=UnitOfPower.WATT,
        device_class=SensorDeviceClass.POWER,
        state_class=SensorStateClass.MEASUREMENT,
    ),
    BluettiSensorDescription(
        key="yield_today_kwh",
        state_key="yield_today_kwh",
        name="Energy Yield Today",
        native_unit_of_measurement=UnitOfEnergy.KILO_WATT_HOUR,
        device_class=SensorDeviceClass.ENERGY,
        state_class=SensorStateClass.TOTAL_INCREASING,
    ),
    BluettiSensorDescription(
        key="charging_status",
        state_key="charging_status",
        name="Charging Status",
    ),
    BluettiSensorDescription(
        key="charging_mode",
        state_key="charging_mode",
        name="Charging Mode",
    ),
    BluettiSensorDescription(
        key="inverter_mode",
        state_key="inverter_mode",
        name="Inverter Mode",
    ),
    BluettiSensorDescription(
        key="ac_eco_mode",
        state_key="ac_eco_mode",
        name="AC ECO Mode",
    ),
    BluettiSensorDescription(
        key="dc_eco_mode",
        state_key="dc_eco_mode",
        name="DC ECO Mode",
    ),
    BluettiSensorDescription(
        key="power_lifting",
        state_key="power_lifting",
        name="Power Lifting",
    ),
    BluettiSensorDescription(
        key="storm_mode",
        state_key="storm_mode",
        name="Storm Mode",
    ),
    BluettiSensorDescription(
        key="rssi",
        state_key="rssi",
        name="RSSI",
        native_unit_of_measurement=SIGNAL_STRENGTH_DECIBELS_MILLIWATT,
        device_class=SensorDeviceClass.SIGNAL_STRENGTH,
        state_class=SensorStateClass.MEASUREMENT,
        entity_registry_enabled_default=False,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: BluettiApex300BleCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        BluettiApex300Sensor(coordinator, entry, description)
        for description in SENSOR_DESCRIPTIONS
    )


class BluettiApex300Sensor(
    CoordinatorEntity[BluettiApex300BleCoordinator], SensorEntity
):
    entity_description: BluettiSensorDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: BluettiApex300BleCoordinator,
        entry: ConfigEntry,
        description: BluettiSensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        addr = coordinator.address
        self._attr_unique_id = f"{addr}_{description.key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, addr)},
            name=entry.title or f"Bluetti Apex 300 ({addr})",
            manufacturer="BLUETTI",
            model="Apex 300",
        )

    @property
    def native_value(self):
        if not self.coordinator.data:
            return None
        return self.coordinator.data.get(self.entity_description.state_key)
