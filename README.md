# BTR-Bridge - An F-Machine BLE to RF Bridge

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

> **Content Advisory:** This project provides Bluetooth Low Energy remote control support for certain intimate interaction hardware that uses proprietary RF protocols. Devices are referred to by their manufacturer trade names. All content in this repository is kept to a general-audience technical level; explicit language is avoided where possible.

Firmware for the **Raspberry Pi Pico W** that bridges BLE (Bluetooth Low Energy) commands to RF signals, enabling smartphone app control of older F-Machine devices that would otherwise require an RF remote.

This firmware implements a BLE GATT server that mimics the BT-R versions of the devices, allowing the official F-Machine app and compatible apps such as those built on [Buttplug.io](https://buttplug.io) via [Intiface](https://intiface.com) or [XToys](https://xtoys.app) to communicate wirelessly with the RF-only machine models via the Pico W. Please note that at the time of writing, the Tremblr (FM-T) and Gigolo (FM-G) BT-R are not yet supported by Buttplug or Intiface - we hope support will be added in the future.

## Supported Devices

| Device | Model Code | Status |
| --- | --- | --- |
| Tremblr | FM-T | Tested and Confirmed |
| Gigolo | FM-G | Untested (but our implementation matches the documented RF protocol) |

## Supported RF Remotes

| RF Remote Code | Frequency | Status |
| --- | --- | --- |
| A | 315 MHz | Supported |
| A2 | 433 MHz | Not Yet |
| B to E | Unknown | Not Yet |

> Other F-Machine remote variants (coded A to E) may be compatible. RF frequencies vary by model and region - the examples in this repository use approximately 315 MHz, however the A2 remote variant is known to use 433 MHz and other variants likely differ. See [Adding a New Remote Config](#adding-a-new-remote-config) to contribute additional codes.

## Hardware Required

- **Raspberry Pi Pico W** - Approximately $6 USD, chosen for its excellent value and built-in wireless.
- **CC1101 RF transceiver module** - Approximately $3 USD, chosen for its versatility across sub-GHz frequencies. CC1101 modules are typically sold as 433 MHz or 868 MHz variants; choose the one closest to your device's operating frequency.
- Jumper wires

> **Note:** The Raspberry Pi Pico W 2 has not been tested with these scripts.

## Wiring

Connect the CC1101 module to the Pico W as follows:

| CC1101 Pin | Pico W GPIO | Description |
| --- | --- | --- |
| SCK | GPIO 18 | SPI Clock |
| MISO (SDO / GDO1) | GPIO 16 | SPI Data Out |
| MOSI (SDI) | GPIO 19 | SPI Data In |
| CSN (SS) | GPIO 17 | Chip Select |
| GDO0 | GPIO 20 | Async serial TX data (driven by PIO) |
| GDO2 | GPIO 21 | General digital output |
| VCC | 3.3V | Power |
| GND | GND | Ground |

> **Note:** The CC1101 is a 3.3 V device. Do not connect it to 5 V supply or signal pins.

## Installation

### Prerequisites

- MicroPython firmware for Raspberry Pi Pico W - [download from micropython.org](https://micropython.org/download/RPI_PICO_W/)
- [`mpremote`](https://docs.micropython.org/en/latest/reference/mpremote.html) **or** [Thonny IDE](https://thonny.org/)

### Steps

1. **Flash MicroPython** onto the Pico W.
   Hold **BOOTSEL** while connecting USB; copy the `.uf2` file to the `RPI-RP2` drive that appears, then wait for the board to reboot.

2. **Install the `aioble` package** (required for BLE support):

   ```shell
   mpremote mip install aioble
   ```

   Alternatively, use Thonny's built-in package manager (*Tools > Manage packages*) and search for `aioble`.

3. **Configure your device** - edit `config.py` to select your machine model and verify your wiring pin numbers.

4. **Copy the script files** from `micropython/` to the Pico W:

   ```shell
   mpremote cp micropython/cc1101.py :cc1101.py
   mpremote cp micropython/queue.py  :queue.py
   mpremote cp micropython/config.py :config.py
   mpremote cp micropython/main.py   :main.py
   ```

5. **Reset** the Pico W. It will advertise over BLE using the name set in `_BT_DEVICE_NAME` (default: `FM-T`) and be ready to pair with the app.

## Adding a New Remote Config

Each supported device is defined by a small block of constants in `config.py`:

```python
_BT_DEVICE_NAME = "FM-T"          # BLE advertised name (must match what the app expects)
_RF_SIG_MHZ     = 314.965         # Carrier frequency in MHz
_RF_SIG_BASE_T  = 530             # Base symbol period in microseconds (T) for OOK encoding
_RF_SIG_ON_OFF  = "11FFFF000010"  # OOK code: On/Off button
_RF_SIG_SPD_UP  = "11FFFF001000"  # OOK code: Speed Up
_RF_SIG_SPD_DN  = "11FFFF000100"  # OOK code: Speed Down
_RF_SIG_SFC_UP  = "11FFFF010000"  # OOK code: Secondary Function Up  (set to None if unused)
_RF_SIG_SFC_DN  = "11FFFF000001"  # OOK code: Secondary Function Down (set to None if unused)
```

OOK codes use a **12-symbol** notation decoded by the `expand_signal` function:

| Symbol | Meaning |
| --- | --- |
| `0` | Short-high / long-low (×2 repetition) |
| `1` | Long-high / short-low (×2 repetition) |
| `F` | Short-high/long-low followed by long-high/short-low (floating/tri-state) |

To capture codes for a new device, use a software-defined radio (SDR) such as an RTL-SDR dongle to record the signal from the original remote at the appropriate frequency, then decode the OOK bit pattern using software such as [Universal Radio Hacker](https://github.com/jopohl/urh) or [rtl_433](https://github.com/merbanan/rtl_433). A useful reference for the F-Machine RF protocol is the [STPIHKAL documentation](https://buttplug.io/stpihkal/protocols/f-machine/f-machine-rf).

If you have a working configuration for a device not listed above, please [open an issue](https://github.com/penaltybush/BTR-Bridge/issues) or submit a pull request; contributions are very welcome!

## Contributing

Contributions are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md) for full details. In brief:

1. Fork the repository and create a descriptive feature branch.
2. Follow the coding style of the existing files.
3. Test changes on real hardware before opening a pull request.
4. For significant changes, open an issue first to discuss the approach.

When adding support for a new device, please include the model name, frequency, and a brief description of how you captured the OOK codes.

## Acknowledgements

- **[ELECHOUSE](https://github.com/LSatan/SmartRC-CC1101-Driver-Lib)** - The ELECHOUSE CC1101 C++ driver, as maintained in the Arduino SmartRC library by LSatan.
- **[secinaction.com](https://www.secinaction.com/2023/01/05/flipper_zero_and_my_patio_lights.html)** - CC1101 + Flipper Zero signal analysis reference.
- **[buttplug.io STPIHKAL](https://buttplug.io/stpihkal/protocols/f-machine/f-machine-rf)** - F-Machine RF protocol documentation.
