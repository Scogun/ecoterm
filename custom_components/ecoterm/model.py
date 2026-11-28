from dataclasses import dataclass
from typing import Any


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
    status: int
    utility_no: str
    goliash_id: int
    street: str
    city: str
    zip: str
    category: str
    import_address: str

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Building:
        return cls(
            id=data["id"],
            upload_id=data["uploadId"],
            status=data["status"],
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
    meter_status: int
    location_id: int
    building_id: int
    upload_id: int
    building: Building

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Meter:
        return cls(
            id=data["id"],
            meter_device_id=data["meterDeviceId"],
            meter_serial_no=data["meterSerialNo"],
            meter_type=data["meterType"],
            meter_unit=data["meterUnit"],
            meter_status=data["meterStatus"],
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
