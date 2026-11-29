# EcoTerm for Home Assistant

Custom Home Assistant integration for reading meter data from [EcoTerm](https://ecoterm.odecet.eu/).

## Features

- Creates a Home Assistant device for each EcoTerm meter.
- Adds sensors for the latest meter reading, period consumption, and adjusted consumption.
- Exposes meter, building, reading-period, and device-error details as sensor attributes.
- Refreshes data on a configurable interval from 1 to 24 hours.

## Installation with HACS

1. In HACS, open **Integrations** and add `https://github.com/Scogun/EcoTerm` as a custom repository with the **Integration** category.
2. Install **EcoTerm** from HACS.
3. Restart Home Assistant.
4. Go to **Settings > Devices & services > Add integration** and select **EcoTerm**.
5. Enter your EcoTerm API key and choose the refresh interval in hours. The default is 1 hour.

## Manual installation

Copy the `custom_components/ecoterm` directory into the `custom_components` directory of your Home Assistant configuration, then restart Home Assistant and add the integration through **Settings > Devices & services**.

## Sensors

Each meter provides these sensors:

| Sensor | Value |
| --- | --- |
| Meter reading | Latest final meter reading |
| Consumption | Consumption for the reported period |
| Adjusted consumption | Adjusted period consumption, when provided by EcoTerm |

Units are determined by the meter. The cumulative meter-reading sensor uses Home Assistant's water device class for cubic metres and energy device class for kWh, GJ, or MWh. Heat cost allocation readings (HCA units) are allocation units, not a direct measurement of energy, so they are not converted to kWh.

Sensor attributes include the meter and building identifiers, building address and status flags, reading dates and values, and decoded device error codes when EcoTerm provides their definitions.

## License

This project is licensed under the Apache License 2.0. See [LICENSE](LICENSE).
