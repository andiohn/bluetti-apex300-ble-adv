from __future__ import annotations

import struct
from Crypto.Cipher import AES

STRUCT_0X80 = struct.Struct("<BHHHB")
STRUCT_0X0B = struct.Struct("<HhHHHHH")
STRUCT_0X81_HEAD = struct.Struct("<IB")

CHARGE_STATES = ("Idle", "Charging", "Discharging", "Reserved")
INV_MODES = {
    0: "Default",
    1: "Advanced",
    2: "PV Priority",
    3: "UPS Online",
    4: "UPS Backup",
    5: "Peak-Valley",
    6: "Off-Grid VPP",
    7: "Idle (VPP)",
    8: "Self-Use Charge Only",
    9: "Charging-Discharging",
}
CHARGE_MODES = {
    0: "Standard",
    1: "Mute",
    2: "Turbo",
    3: "Super Turbo",
    4: "User-Defined",
}
ECO_MODES = {0: "Off", 1: "Normal ECO", 2: "Deep ECO"}


class BluettiAdvDecoder:
    """Decrypts and merges Bluetti BLE ADV records 0x02, 0x0B, 0x80, and 0x81."""

    def __init__(self, aes_key_hex: str) -> None:
        self.aes_key = bytes.fromhex(aes_key_hex.strip())
        self.state: dict[str, int | float | str] = {}

    def _decrypt(self, nonce_2b: bytes, ciphertext: bytes) -> bytes:
        counter_block = nonce_2b + (b"\x00" * 14)
        cipher = AES.new(self.aes_key, AES.MODE_CTR, initial_value=counter_block)
        return cipher.decrypt(ciphertext)

    def decode_manufacturer_payload(
        self, raw: bytes, rssi: int | None = None
    ) -> tuple[dict[str, int | float | str], bool]:
        """Return (merged_state, changed_flag) from raw Poweroak manufacturer payload."""
        if len(raw) < 9 or raw[7] != self.aes_key[0]:
            return self.state, False

        record_type = raw[4]
        plain = self._decrypt(raw[5:7], raw[8:])
        before = dict(self.state)

        if record_type == 0x02:
            self._parse_0x02(plain)
        elif record_type == 0x0B:
            self._parse_0x0B(plain)
        elif record_type == 0x80:
            self._parse_0x80(plain)
        elif record_type == 0x81:
            self._parse_0x81(plain)
        else:
            return self.state, False

        if rssi is not None:
            self.state["rssi"] = rssi

        before_no_rssi = {k: v for k, v in before.items() if k != "rssi"}
        after_no_rssi = {k: v for k, v in self.state.items() if k != "rssi"}
        return self.state, before_no_rssi != after_no_rssi

    def _parse_0x02(self, plain: bytes) -> None:
        if len(plain) < 16:
            return
        val = int.from_bytes(plain[:16], byteorder="little", signed=False)
        discharge_min = val & 0xFFFF
        volt_raw = (val >> 16) & 0xFFFF
        alarm_code = (val >> 32) & 0xFFFF
        temp_k_raw = (val >> 48) & 0xFFFF
        curr_raw = (val >> 68) & 0x3FFFFF
        if curr_raw & 0x200000:
            curr_raw -= 1 << 22
        soc_01 = (val >> 110) & 0x3FF

        if discharge_min != 0xFFFF:
            self.state["battery_discharge_min"] = discharge_min
        if volt_raw != 0x7FFF:
            volt_signed = volt_raw - 0x10000 if volt_raw & 0x8000 else volt_raw
            self.state["battery_voltage_v"] = round(volt_signed * 0.1, 1)
        self.state["battery_alarm_code"] = alarm_code
        if temp_k_raw != 0xFFFF:
            self.state["battery_temp_c"] = round((temp_k_raw * 0.01) - 273.15, 1)
        if curr_raw != 0x1FFFFF:
            self.state["battery_current_a"] = round(curr_raw * 0.001, 2)
        if soc_01 <= 1000:
            self.state["battery_soc_fine"] = round(soc_01 * 0.1, 1)

    def _parse_0x0B(self, plain: bytes) -> None:
        if len(plain) < STRUCT_0X0B.size:
            return
        alarm_code, bat_curr_raw, volt_port, active_ac_w, ac_out_w, pv_in_w, yield_raw = (
            STRUCT_0X0B.unpack_from(plain, 0)
        )
        self.state["inverter_alarm_code"] = alarm_code
        if bat_curr_raw != 0x7FFF:
            self.state["inverter_bat_current_a"] = round(bat_curr_raw * 0.1, 1)
        volt_raw = volt_port & 0x3FFF
        if volt_raw != 0x3FFF:
            self.state["inverter_bat_voltage_v"] = round(volt_raw * 0.1, 1)
        self.state["active_ac_port"] = (volt_port >> 14) & 0x03
        if active_ac_w != 0x7FFF:
            self.state["active_ac_power_w"] = active_ac_w
        if ac_out_w != 0x7FFF:
            self.state["ac_output_power_w"] = ac_out_w
        if pv_in_w != 0xFFFF:
            self.state["pv_power_w"] = pv_in_w
        if yield_raw != 0xFFFF:
            self.state["yield_today_kwh"] = round(yield_raw * 0.1, 2)

    def _parse_0x80(self, plain: bytes) -> None:
        if len(plain) < STRUCT_0X80.size:
            return
        soc, rem_min, event_line, in_w, out_w, flags = STRUCT_0X80.unpack_from(plain, 0)
        if soc <= 100:
            self.state["battery_soc"] = soc
        if rem_min != 0xFFFF:
            self.state["remaining_minutes"] = rem_min
        self.state["event_line"] = event_line
        if in_w != 0xFFFF:
            self.state["input_power_w"] = in_w
        if out_w != 0xFFFF:
            self.state["output_power_w"] = out_w
        self.state["charging_status"] = CHARGE_STATES[(flags >> 2) & 0x03]
        self.state["storm_mode"] = "Enabled" if ((flags >> 4) & 0x03) == 1 else "Off"

    def _parse_0x81(self, plain: bytes) -> None:
        if len(plain) < 13:
            return
        _, inv_mode = STRUCT_0X81_HEAD.unpack_from(plain, 0)
        val = int.from_bytes(plain[:13], byteorder="little", signed=False)
        ac_eco = (val >> 88) & 0x03
        dc_eco = (val >> 90) & 0x03
        charge_mode = (val >> 92) & 0x07
        power_lifting = (val >> 95) & 0x01
        output_memory = (val >> 96) & 0x01

        self.state["inverter_mode"] = INV_MODES.get(inv_mode, f"Mode {inv_mode}")
        self.state["ac_eco_mode"] = ECO_MODES.get(ac_eco, f"Unknown ({ac_eco})")
        self.state["dc_eco_mode"] = ECO_MODES.get(dc_eco, f"Unknown ({dc_eco})")
        self.state["charging_mode"] = CHARGE_MODES.get(charge_mode, f"Mode {charge_mode}")
        self.state["power_lifting"] = "On" if power_lifting else "Off"
        self.state["output_memory"] = "On" if output_memory else "Off"
