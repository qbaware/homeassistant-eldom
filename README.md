[![Discord](https://img.shields.io/discord/1312381782942810192?logo=discord&labelColor=white&label=Discord)](https://discord.gg/4sRmgb9Vph)
[![Validate](https://github.com/qbaware/homeassistant-eldom/actions/workflows/validate.yaml/badge.svg?branch=main)](https://github.com/qbaware/homeassistant-eldom/actions/workflows/validate.yaml)

---

# Eldom Integration For Home Assistant

Connect your [Eldom](https://eldominvest.com/en/index.html) devices to Home Assistant and operate them via Eldom's Cloud APIs with [pyeldom](https://github.com/qbaware/pyeldom).

![eldom-integration](https://github.com/user-attachments/assets/d058d86b-0796-4d2f-b686-e9d4312ecd76)

[!["Buy Me A Coffee"](https://buymeacoffee.com/assets/img/custom_images/yellow_img.png)](https://www.buymeacoffee.com/danielgospodinow), or you can just ⭐️ the repository. I'd love that too. :smile:

---

## Supported devices

Currently, there's primarely support for devices that are managed by the `My Eldom` app (or the `myeldom.com` website).

Devices that are managed via the `Eldom` app (or the `iot.myeldom.com` website) are in experimental support from release [5.0.1](https://github.com/qbaware/homeassistant-eldom/releases/tag/5.0.1). Some of the devices under experimentation are flat boilers and convector heaters.

## Features

This integration allows you to control Eldom devices via Home Assistant.

Note that there's only one way to control your Eldom devices - via their Cloud APIs. There's no support for local network control.

### 1. Flat boilers

- Operational mode selection
  - `Electric` (corresponds to "Heating")
  - `Eco` (corresponds to "Smart")
  - `High Demand` (corresponds to "Study")
  - `Off`
- Set target temperature
- Display current temperature (the average of both chambers)
- Enable `Powerful mode` switch (only works while `Eco` mode is enabled)
- Display sensors
  - Heater is currently on/off
  - Day energy consumption
  - Night energy consumption
  - Saved energy
  - Energy usage reset date
  - Chamber 1 temperature
  - Chamber 2 temperature
- `Reset Energy Usage` button

### 2. Smart boilers

- Operational mode selection
  - `Electric` (corresponds to "Heating")
  - `Eco` (corresponds to "Smart")
  - `High Demand` (corresponds to "Study")
  - `Off`
- Set target temperature
- Display current temperature
- Enable `Powerful mode` switch (only works while `Eco` mode is enabled)
- Display sensors
  - Heater is currently on/off
  - Day energy consumption
  - Night energy consumption
  - Saved energy
  - Energy usage reset date
- `Reset Energy Usage` button

### 3. Naturela boilers

- Operational mode selection
  - `Electric` (corresponds to "On")
  - `Eco` (corresponds to "Holiday")
  - `Off`
- Set target temperature
- Display current temperature
- Enable `Powerful mode` switch (only works while the boiler is not off)
- Display sensors
  - Heater is currently on/off
  - Day energy consumption
  - Night energy consumption
  - Energy usage reset date
  - Solar collector temperature
  - Boiler intake temperature
  - Tank temperature (top, middle, and bottom zones)
  - Electric heater activation temperature
- `Reset Energy Usage` button

### 4. Convector heaters

- Operational mode selection
  - `Heat`
  - `Off`
- Set target temperature
- Display current temperature

### 5. IoT flat boilers

Devices managed via the `Eldom` app (or the `iot.myeldom.com` website) — see the [experimental support note](#supported-devices) above.

- Operational mode selection
  - `Electric` (corresponds to "Extra safe")
  - `Eco` (corresponds to "Eco")
  - `High Demand` (corresponds to "Smart")
  - `Performance` (corresponds to "Powerful")
  - `Off`
- Display current temperature (no target temperature control yet)
- Display sensors
  - Heater is currently on/off
  - Chamber 1 temperature
  - Chamber 2 temperature

### 6. IoT convector heaters

Devices managed via the `Eldom` app (or the `iot.myeldom.com` website) — see the [experimental support note](#supported-devices) above.

- Operational mode selection
  - `Heat`
  - `Off`
- Set target temperature
- Display current temperature
- Display sensors
  - Day energy consumption
  - Night energy consumption

### 7. Electric boilers (My Eldom device type 3)

Classic electric water heaters with a Wi-Fi module, e.g. WV08039EW.

- Operational mode selection
  - `Electric` (corresponds to "On")
  - `Eco` (corresponds to "Smart")
  - `timers` (corresponds to "Timers")
  - `delayed_start` (corresponds to "Delayed Start")
  - `Off`
- Set target temperature
- Display current temperature
- `Powerful mode` switch (corresponds to "Boost")
- `Smart Control Mode` select (`eco`, `normal`, `power`)
- Sensors for heater on/off and day/night energy consumption

### Showcase

![Flat boiler detailed view](./docs/flat-boiler-detailed-view-new.png)

![Flat boiler main view](./docs/flat-boiler-main-view-new.png)

## Installation

### HACS Installation (Recommended)

0. Install HACS if it's not already installed. Look at [this](https://www.youtube.com/watch?v=0hDyVoDGFbc) video.
1. Open HACS.
2. Select `Integrations`, then select the 3-dots in the upper-right corner, then select `Custom Repositories`.
3. Put the reposity URL in the `Repository` field, then select `Integration` in the `Category` dropdown list and click `Add`.
4. Now, you can search for `Eldom` in HACS and install the integration.
5. After the installation, you need to restart Home Assistant.
6. Now, you can proceed with [Usage](#usage).

I've made a video tutorial on YouTube on how to do all this:

[![Watch the video](https://img.youtube.com/vi/57qsCXNVMMA/hqdefault.jpg)](https://youtu.be/57qsCXNVMMA)

### Custom components

1. Download or clone the integration to your local machine.
2. Navigate to the `custom_components` directory in your Home Assistant installation directory.
3. Copy the folder `custom_components/eldom` from the downloaded integration to the Home Assistant `custom_components` directory.
4. Restart Home Assistant.

## Usage

- After installation, go to `Settings > Devices & services > Add integration` and search for `Eldom`.
- Provide an Eldom account `email` and `password` and click `Submit`.

## Custom UI Card

If you find the default card boring, you can try out this custom one.

![image](https://github.com/user-attachments/assets/623fef6c-1c99-4ec2-ae4e-e9db7400e784)

<details>
  <summary>YAML</summary>
  
  ```yaml
  features:
    - type: target-temperature
    - type: water-heater-operation-modes
      operation_modes:
        - "off"
        - eco
        - electric
        - high_demand
  type: tile
  entity: water_heater.flat_boiler_edab63cb2b9c
  color: primary
  name: Flat Boiler
  hide_state: false
  show_entity_picture: false
  vertical: true
  state_content:
    - state
    - last-changed
  ```
</details>

## Community

For additional questions, you can head over to our [Discord channel](https://discord.gg/4sRmgb9Vph).

## Development

Please read the [contribution guidelines](CONTRIBUTING.md) first. Most importantly, code that talks to the Eldom APIs belongs in [`pyeldom`](https://github.com/qbaware/pyeldom), not in this repo.

The tests run a real Home Assistant instance with the real `pyeldom`. Only the replies of the Eldom servers are fake. They need Python 3.14:

```shell
pip install -r requirements_test.txt "$(jq -r '.requirements[]' custom_components/eldom/manifest.json)"
pytest
```
