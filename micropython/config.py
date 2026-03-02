# SPDX-License-Identifier: MIT
#
# config.py - BTR-Bridge User Configuration
# Copyright (c) 2023-2026 PenaltyBush
# https://github.com/penaltybush/BTR-Bridge

#
# User Configurations
#

# Debug Mode - Causes Slowdown
DEBUG = False

# CC1101 Pinout - Change these if you have a different wiring setup
_CC1101_SCK  = 18 # Serial Clock (SCK) from RP2040 → CC1101
_CC1101_MISO = 16 # Master In Slave Out (MISO) from CC1101 → RP2040, also known as Serial Data Output (SDO) or GD01
_CC1101_MOSI = 19 # Master Out Slave In (MOSI) from RP2040 → CC1101, also known as Serial Data Input (SDI)
_CC1101_SS   = 17 # Slave Select (SS) from RP2040 → CC1101, also known as Chip Select (CS/CSN)
_CC1101_GDO0 = 20 # General Digital Output 0 (GDO0) from CC1101 → RP2040, used for async serial data output to CC1101
_CC1101_GDO2 = 21 # General Digital Output 2 (GDO2) from CC1101 → RP2040

# Setup RF Commands
# 12-symbol OOK notation: '0' = short-high/long-low (×2), '1' = long-high/short-low (×2),
# 'F' = short-high/long-low then long-high/short-low (floating/tri-state)

# Codes for the Tremblr (FM-T) - Type 'A' Remote (315 MHz)
_BT_DEVICE_NAME = "FM-T"          # BLE advertised name (must match what the app expects)
_RF_SIG_MHZ     = 314.965         # Carrier frequency in MHz
_RF_SIG_BASE_T  = 530             # Base symbol period in microseconds (T) for OOK encoding
_RF_SIG_ON_OFF  = "11FFFF000010"  # OOK code: On/Off
_RF_SIG_SPD_UP  = "11FFFF001000"  # OOK code: Speed Up
_RF_SIG_SPD_DN  = "11FFFF000100"  # OOK code: Speed Down
_RF_SIG_SFC_UP  = "11FFFF010000"  # OOK code: Secondary Function Up
_RF_SIG_SFC_DN  = "11FFFF000001"  # OOK code: Secondary Function Down

# Codes for the Gigolo (FM-G) - Type 'A' Remote (315 MHz)
#_BT_DEVICE_NAME = "FM-G"          # BLE advertised name (must match what the app expects)
#_RF_SIG_MHZ     = 314.965         # Carrier frequency in MHz
#_RF_SIG_BASE_T  = 530             # Base symbol period in microseconds (T) for OOK encoding
#_RF_SIG_ON_OFF  = "FFFFF1110100"  # OOK code: On/Off
#_RF_SIG_SPD_UP  = "11FFFF001000"  # OOK code: Speed Up
#_RF_SIG_SPD_DN  = "FFFFF1110010"  # OOK code: Speed Down
#_RF_SIG_SFC_UP  = None            # OOK code: Secondary Function Up
#_RF_SIG_SFC_DN  = None            # OOK code: Secondary Function Down

# Other remotes 'A' to 'E', may exist and can be added by defining the appropriate OOK codes and RF frequencies based on sniffing with a software defined radio (SDR) and decoding the signals.
# If you have one of the other remotes and can share the OOK codes for the buttons, please open an issue or submit a pull request with the additional remote configuration!
# Also submit a PR to have it added to https://buttplug.io/stpihkal/protocols/f-machine/f-machine-rf

# Export all config variables for import into main.py
__all__ = [
    # Debug Mode
    "DEBUG",
    # CC1101 Pinout
    "_CC1101_SCK",
    "_CC1101_MISO",
    "_CC1101_MOSI",
    "_CC1101_SS",
    "_CC1101_GDO0",
    "_CC1101_GDO2",
    # BLE Settings and RF Commands
    "_BT_DEVICE_NAME",
    "_RF_SIG_MHZ",
    "_RF_SIG_BASE_T",
    "_RF_SIG_ON_OFF",
    "_RF_SIG_SPD_UP",
    "_RF_SIG_SPD_DN",
    "_RF_SIG_SFC_UP",
    "_RF_SIG_SFC_DN",
]
