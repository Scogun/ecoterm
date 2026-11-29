from dataclasses import dataclass
from enum import IntEnum, IntFlag
from typing import Any


DEVICE_ERROR_TYPE_NAMES = {
    0: "",
    1: "Evo",
    2: "Microclima",
    3: "Qwater",
    4: "Qcaloric",
    5: "Qheat",
    6: "Apator162",
    7: "ItronCal",
}


class MeterType(IntEnum):
    """Known EcoTerm meter type codes."""

    WATER = 1
    COLD_WATER = 2
    HOT_WATER = 3
    HEAT = 4
    HEAT_ITN = 5
    HEAT_BMT = 6

    @property
    def display_name(self) -> str:
        """Return a user-friendly meter type name."""
        return {
            MeterType.WATER: "Water",
            MeterType.COLD_WATER: "Cold water",
            MeterType.HOT_WATER: "Hot water",
            MeterType.HEAT: "Heat",
            MeterType.HEAT_ITN: "Heat cost allocator",
            MeterType.HEAT_BMT: "Apartment heat meter",
        }[self]


class MeterUnit(IntEnum):
    """Known EcoTerm meter unit codes."""

    CUBIC_METRE = 1
    HEAT_COST_ALLOCATION_UNITS = 2
    KILOWATT_HOUR = 3
    GIGAJOULE = 4
    MEGAWATT_HOUR = 5

    @property
    def display_name(self) -> str:
        """Return a readable unit name."""
        return {
            MeterUnit.CUBIC_METRE: "Cubic metres",
            MeterUnit.HEAT_COST_ALLOCATION_UNITS: "Heat cost allocation units",
            MeterUnit.KILOWATT_HOUR: "Kilowatt-hours",
            MeterUnit.GIGAJOULE: "Gigajoules",
            MeterUnit.MEGAWATT_HOUR: "Megawatt-hours",
        }[self]

    @property
    def symbol(self) -> str:
        """Return the unit label used by sensor entities."""
        return {
            MeterUnit.CUBIC_METRE: "m³",
            MeterUnit.HEAT_COST_ALLOCATION_UNITS: "HCA units",
            MeterUnit.KILOWATT_HOUR: "kWh",
            MeterUnit.GIGAJOULE: "GJ",
            MeterUnit.MEGAWATT_HOUR: "MWh",
        }[self]


class MeterStatus(IntFlag):
    """Bit flags describing an EcoTerm meter's status."""

    CONFIRMED = 1
    ARCHIVED = 2
    HIDDEN = 4


class BuildingStatus(IntFlag):
    """Bit flags describing an EcoTerm building's status and capabilities."""

    CONFIRMED = 1 << 0
    SHOW_MONTHLY_DATA = 1 << 1
    SHOW_DAILY_DATA = 1 << 2
    ACRIOS = 1 << 7
    ACRIOS_LORA = 1 << 8
    MERIMETO_MBUS = 1 << 9
    GOLIASH = 1 << 10
    BEIT = 1 << 11
    DOMSYS_EXPORT = 1 << 15
    COEFFICIENTS_MISSING = 1 << 16
    SERIAL_NOS_MISSING = 1 << 17
    LOCATION_UTILITY_NOS_MISSING = 1 << 18
    INFO_EMAIL_SENT = 1 << 19
    REPLACEMENT_IN_PROGRESS = 1 << 20
    USER_ALERT_1 = 1 << 24
    USER_ALERT_2 = 1 << 25
    USER_ALERT_3 = 1 << 26
    BUILDING_ACCESSIBLE = 1 << 27
    USER_ALERT_5 = 1 << 28
    USER_ALERT_6 = 1 << 29


@dataclass(frozen=True, slots=True)
class EndUser:
    id: int
    user_key: str
    user_access: int
    status: int
    key_created: str
    location_id: int
    building_id: int

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> EndUser:
        return cls(
            id=data["id"],
            user_key=data["userKey"],
            user_access=data["userAccess"],
            status=data["status"],
            key_created=data["keyCreated"],
            location_id=data["locationId"],
            building_id=data["buildingId"],
        )


@dataclass(frozen=True, slots=True)
class Reading:
    start_date: str
    end_date: str
    reading_initial_value: float
    reading_final_value: float
    upload_id: int
    meter_id: int
    value: float
    adjusted_value: float | None
    year: int
    month: int
    monthly: bool | None
    is_monthly: bool | None
    monthly_single: bool | None
    no_data: bool | None
    partial_no_data: bool | None
    archived: bool | None
    reading_aux_value: float | None
    has_error: bool | None
    device_error_code_hex: str | None

    @property
    def device_error_code_type(self) -> int | None:
        """Return the device type encoded in the low byte of the error code."""
        value = self._device_error_code_value
        return value & 0xFF if value is not None else None

    @property
    def device_error_device_type_name(self) -> str | None:
        """Return the mapped device family name from the error code."""
        device_type = self.device_error_code_type
        if device_type is None:
            return None
        return DEVICE_ERROR_TYPE_NAMES.get(
            device_type, f"Unknown device type ({device_type})"
        )

    @property
    def device_error_code_bits(self) -> list[int]:
        """Return set error bit positions from the 64-bit device error code."""
        value = self._device_error_code_value
        if value is None:
            return []
        return [bit for bit in range(8, 64) if value & (1 << bit)]

    @property
    def has_device_error(self) -> bool:
        """Use the API flag when present, otherwise infer errors from the code."""
        if self.has_error is not None:
            return self.has_error
        return bool(self.device_error_code_bits)

    @property
    def _device_error_code_value(self) -> int | None:
        """Parse the optional hexadecimal device error code safely."""
        if not self.device_error_code_hex:
            return None
        code = self.device_error_code_hex.strip()
        if code.lower().startswith("0x"):
            code = code[2:]
        try:
            return int(code, 16)
        except ValueError:
            return None

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Reading:
        return cls(
            start_date=data["startDate"],
            end_date=data["endDate"],
            reading_initial_value=float(data["readingInitialValue"]),
            reading_final_value=float(data["readingFinalValue"]),
            upload_id=data["uploadId"],
            meter_id=data["meterId"],
            value=float(data["value"]),
            adjusted_value=(
                float(data["adjustedValue"])
                if data.get("adjustedValue") is not None
                else None
            ),
            year=data["year"],
            month=data["month"],
            monthly=data.get("monthly"),
            is_monthly=data.get("isMonthly"),
            monthly_single=data.get("monthlySingle"),
            no_data=data.get("noData"),
            partial_no_data=data.get("partialNoData"),
            archived=data.get("archived"),
            reading_aux_value=(
                float(data["readingAuxValue"])
                if data.get("readingAuxValue") is not None
                else None
            ),
            has_error=data.get("hasError"),
            device_error_code_hex=(
                str(data["deviceErrorCodeHex"])
                if data.get("deviceErrorCodeHex") is not None
                else None
            ),
        )


@dataclass(frozen=True, slots=True)
class Location:
    id: int
    status: int
    upload_id: int
    utility_no: str
    utility_no_2: str | None
    building_id: int
    name: str

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Location:
        return cls(
            id=data["id"],
            status=data["status"],
            upload_id=data["uploadId"],
            utility_no=data["utilityNo"],
            utility_no_2=data.get("utilityNo2"),
            building_id=data["buildingId"],
            name=data["name"],
        )


@dataclass(frozen=True, slots=True)
class Building:
    id: int
    upload_id: int
    status: BuildingStatus
    utility_no: str
    goliash_id: int
    street: str
    city: str
    zip: str
    category: str
    import_address: str

    @property
    def status_flags(self) -> dict[str, bool]:
        """Return each known building status flag as a boolean."""
        return {
            "confirmed": bool(self.status & BuildingStatus.CONFIRMED),
            "show_monthly_data": bool(
                self.status & BuildingStatus.SHOW_MONTHLY_DATA
            ),
            "show_daily_data": bool(self.status & BuildingStatus.SHOW_DAILY_DATA),
            "acrios": bool(self.status & BuildingStatus.ACRIOS),
            "acrios_lora": bool(self.status & BuildingStatus.ACRIOS_LORA),
            "merimeto_mbus": bool(self.status & BuildingStatus.MERIMETO_MBUS),
            "goliash": bool(self.status & BuildingStatus.GOLIASH),
            "beit": bool(self.status & BuildingStatus.BEIT),
            "domsys_export": bool(self.status & BuildingStatus.DOMSYS_EXPORT),
            "coefficients_missing": bool(
                self.status & BuildingStatus.COEFFICIENTS_MISSING
            ),
            "serial_nos_missing": bool(
                self.status & BuildingStatus.SERIAL_NOS_MISSING
            ),
            "location_utility_nos_missing": bool(
                self.status & BuildingStatus.LOCATION_UTILITY_NOS_MISSING
            ),
            "info_email_sent": bool(self.status & BuildingStatus.INFO_EMAIL_SENT),
            "replacement_in_progress": bool(
                self.status & BuildingStatus.REPLACEMENT_IN_PROGRESS
            ),
            "user_alert_1": bool(self.status & BuildingStatus.USER_ALERT_1),
            "user_alert_2": bool(self.status & BuildingStatus.USER_ALERT_2),
            "user_alert_3": bool(self.status & BuildingStatus.USER_ALERT_3),
            "building_accessible": bool(
                self.status & BuildingStatus.BUILDING_ACCESSIBLE
            ),
            "user_alert_5": bool(self.status & BuildingStatus.USER_ALERT_5),
            "user_alert_6": bool(self.status & BuildingStatus.USER_ALERT_6),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Building:
        return cls(
            id=data["id"],
            upload_id=data["uploadId"],
            status=BuildingStatus(data["status"]),
            utility_no=data["utilityNo"],
            goliash_id=data["goliashId"],
            street=data["street"],
            city=data["city"],
            zip=data["zip"],
            category=data["category"],
            import_address=data["importAddress"],
        )


@dataclass(frozen=True, slots=True)
class Coefficient:
    id: int
    k1: float
    k2: float
    k3: float
    k4: float
    valid_from: str | None
    meter_id: int
    upload_id: int

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Coefficient:
        return cls(
            id=data["id"],
            k1=float(data["k1"]),
            k2=float(data["k2"]),
            k3=float(data["k3"]),
            k4=float(data["k4"]),
            valid_from=data.get("validFrom"),
            meter_id=data["meterId"],
            upload_id=data["uploadId"],
        )


@dataclass(frozen=True, slots=True)
class Meter:
    id: int
    meter_device_id: str
    meter_serial_no: str
    meter_type: int
    meter_unit: int
    meter_status: MeterStatus
    location_id: int
    building_id: int
    upload_id: int
    building: Building

    @property
    def unit_name(self) -> str:
        """Return a readable name, preserving unknown future unit codes."""
        try:
            return MeterUnit(self.meter_unit).display_name
        except ValueError:
            return f"Unknown meter unit ({self.meter_unit})"

    @property
    def unit_symbol(self) -> str | None:
        """Return a sensor unit label when this unit code is known."""
        try:
            return MeterUnit(self.meter_unit).symbol
        except ValueError:
            return None

    @property
    def confirmed(self) -> bool:
        """Return whether this meter has been confirmed."""
        return bool(self.meter_status & MeterStatus.CONFIRMED)

    @property
    def archived(self) -> bool:
        """Return whether this meter is archived."""
        return bool(self.meter_status & MeterStatus.ARCHIVED)

    @property
    def hidden(self) -> bool:
        """Return whether this meter is hidden."""
        return bool(self.meter_status & MeterStatus.HIDDEN)

    @property
    def type_name(self) -> str:
        """Return a readable name, preserving unknown future type codes."""
        try:
            return MeterType(self.meter_type).display_name
        except ValueError:
            return f"Unknown meter type ({self.meter_type})"

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Meter:
        return cls(
            id=data["id"],
            meter_device_id=data["meterDeviceId"],
            meter_serial_no=data["meterSerialNo"],
            meter_type=data["meterType"],
            meter_unit=data["meterUnit"],
            meter_status=MeterStatus(data["meterStatus"]),
            location_id=data["locationId"],
            building_id=data["buildingId"],
            upload_id=data["uploadId"],
            building=Building.from_dict(data["building"]),
        )


@dataclass(frozen=True, slots=True)
class DeviceErrorCodeDefinition:
    id: int
    device_type: int
    code_bit: int
    text: str
    flags: int

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> DeviceErrorCodeDefinition:
        return cls(
            id=data["id"],
            device_type=data["deviceType"],
            code_bit=data["codeBit"],
            text=data["text"],
            flags=data["flags"],
        )


@dataclass(frozen=True, slots=True)
class EcoTermData:
    access: int
    end_users: list[EndUser]
    readings: list[Reading]
    locations: list[Location]
    buildings: list[Building]
    coefficients: list[Coefficient]
    meters: list[Meter]
    device_error_code_defs: list[DeviceErrorCodeDefinition]

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> EcoTermData:
        return cls(
            access=data["access"],
            end_users=[EndUser.from_dict(item) for item in data["endUsers"]],
            readings=[Reading.from_dict(item) for item in data["readings"]],
            locations=[Location.from_dict(item) for item in data["locations"]],
            buildings=[Building.from_dict(item) for item in data["buildings"]],
            coefficients=[
                Coefficient.from_dict(item) for item in data["coefficients"]
            ],
            meters=[Meter.from_dict(item) for item in data["meters"]],
            device_error_code_defs=[
                DeviceErrorCodeDefinition.from_dict(item)
                for item in data["deviceErrorCodeDefs"]
            ],
        )
