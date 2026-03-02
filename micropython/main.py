# SPDX-License-Identifier: MIT
#
# main.py - BTR-Bridge
# Copyright (c) 2023-2026 PenaltyBush
# https://github.com/penaltybush/BTR-Bridge
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documentation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to whom the Software is
# furnished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in all
# copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
# SOFTWARE.

from micropython import const
from machine import Pin
from cc1101 import CC1101
from queue import Queue
from config import *
import uasyncio
import array
import aioble
import bluetooth
import time
import rp2

#
# Internal Constants and Variables (no user-serviceable parts below)
#

# Define Service
_BT_SERV_UUID = bluetooth.UUID(0xfff0)
_BT_CHAR_TX = bluetooth.UUID(0xfff1) # Command endpoint
_BT_CHAR_RX = bluetooth.UUID(0xfff4) # Notification endpoint
_BT_ADV_INTERVAL_US = const(250000)  # How frequently to send advertising beacons

# Create RF Command Queue
_RF_QUEUE = Queue(32)
_RF_AGG_MS = 200
_BT_HOLD_REPEAT_MS = 200 # How frequently to repeat RF signal while a BT button is held
_BT_HOLD_POLL_MS   = 25  # Hold loop polling interval — finer than _BT_HOLD_REPEAT_MS for accurate timing

# How many times to repeat signal per number of button presses
_RF_SIG_MAX_STEPS = 5
_RF_SIG_REPEAT = [0, 5, 7, 9, 11, 13]

# Base timing derived from measured SC2262 protocol period (adjust for testing, range 530–542 µs)
_RF_CYCLES_PER_BIT = 2  # PIO clock cycles per effective tick (between 1 and 31)
_PIO_FREQ = 1_000_000 // (_RF_SIG_BASE_T // _RF_CYCLES_PER_BIT)

# Guard: PIO delay field is 5 bits [0–31]; 0 means no delay so minimum useful value is 1
if not (1 <= _RF_CYCLES_PER_BIT <= 31):
    raise ValueError("_RF_CYCLES_PER_BIT ({}) out of range [1,31] — adjust _RF_CYCLES_PER_BIT".format(_RF_CYCLES_PER_BIT))

# Guard: RP2040 PIO clock divider is a 16-bit integer, giving a hardware floor of ~1908 Hz
if _PIO_FREQ < 1908:
    raise ValueError("_PIO_FREQ ({} Hz) below RP2040 PIO minimum (~1908 Hz)".format(_PIO_FREQ))
if _PIO_FREQ > 125_000_000:
    raise ValueError("_PIO_FREQ ({} Hz) exceeds RP2040 system clock (125 MHz)".format(_PIO_FREQ))

# TX FIFO address for PIO0, SM0 (RP2040 datasheet: PIO0 base 0x50200000, TXF0 offset 0x010)
_PIO0_SM0_TX_FIFO = const(0x50200010)

# BLE Notification Responses (pre calculated for efficiency)
_BLE_RESP_01 = bytearray.fromhex("0164000100000000000000000000000000B6")
_BLE_RESP_02 = bytearray.fromhex("0264000000000000000000000000000000B6")
_BLE_RESP_03 = bytearray.fromhex("0364000000000000000000000000000000B2")
#_BLE_RESP_04 = None
_BLE_RESP_05 = bytearray.fromhex("0564000000000000000000000000000000D8")
_BLE_RESP_06 = bytearray.fromhex("0664000000000000000000000000000000D8")
_BLE_RESP_07 = bytearray.fromhex("076400000000000000000000000000000072")
_BLE_RESP_08 = bytearray.fromhex("0864000000000000000000000000000000B2")
_BLE_RESP_09 = bytearray.fromhex("0964000100000000000000000000000000B2")

# Internal Variables
_led = Pin('LED', Pin.OUT, value=0)
_held_buttons = {"spd": 0, "sfc": 0, "onoff": 0} # 0 = not held, +1/-1 = direction held
_held_last_ms = {"spd": 0, "sfc": 0}             # ticks_ms() of last queued command per axis
_rf_sm = None
_rf_dma = None
_rf_dma_done = uasyncio.ThreadSafeFlag()

# PIO program: output one bit per clock cycle from the OSR to the GDO0 pin (MSB first).
# Each PIO clock period = _RF_BASE_T_US / _RF_CYCLES_PER_BIT µs.  Each logical element
# (SHORT or LONG pulse segment) spans _RF_CYCLES_PER_BIT consecutive identical bits in the
# buffer, giving a net duration of exactly _RF_BASE_T_US µs (= T) per element.
# autopull reloads the OSR from the TX FIFO automatically every 32 bits.
@rp2.asm_pio(out_init=rp2.PIO.OUT_LOW, out_shiftdir=rp2.PIO.SHIFT_LEFT,
             autopull=True, pull_thresh=32)
def _pio_ook():
    out(pins, 1)

def _rf_dma_irq(dma):
    # Called from IRQ context when DMA transfer completes — ThreadSafeFlag is ISR-safe
    _rf_dma_done.set()

def expand_signal(code, repeat_count):
    """Pre-expand an OOK codeword into a uint32 buffer for DMA → PIO.

    Each bit from _SYM is repeated _RF_CYCLES_PER_BIT times so that each
    logical pulse element lasts exactly _RF_BASE_T_US µs (= T) at the PIO clock.

    Symbol encoding (8 elements per symbol, each element = 1 tick = T µs):
      '0' (short-high/long-low x2):   [1,0,0,0, 1,0,0,0]  = 1T HIGH, 3T LOW, 1T HIGH, 3T LOW
      '1' (long-high/short-low x2):   [1,1,1,0, 1,1,1,0]  = 3T HIGH, 1T LOW, 3T HIGH, 1T LOW
      'F' (floating):                 [1,0,0,0, 1,1,1,0]  = 1T HIGH, 3T LOW, 3T HIGH, 1T LOW
    Sync pulse: 1 tick HIGH + 31 ticks LOW = 32T total
    Pre/post pause: 3 words of zeros = 96 x _RF_CYCLES_PER_BIT PIO clocks of LOW
    """
    # Each symbol produces 8 × _RF_CYCLES_PER_BIT raw bits.
    # Sync produces 32 × _RF_CYCLES_PER_BIT raw bits.
    # Total per repetition: 128 × _RF_CYCLES_PER_BIT bits = 4 × _RF_CYCLES_PER_BIT 32-bit words.
    _WORDS_PER_REP = 4 * _RF_CYCLES_PER_BIT
    num_words = 6 + repeat_count * _WORDS_PER_REP
    buf = array.array('I', [0] * num_words)
    word_idx = 3  # start after pre-pause
    _SYM = {
        '0': [1, 0, 0, 0, 1, 0, 0, 0],
        '1': [1, 1, 1, 0, 1, 1, 1, 0],
        'F': [1, 0, 0, 0, 1, 1, 1, 0],
    }
    for _ in range(repeat_count):
        # Build raw bits: each element repeated _RF_CYCLES_PER_BIT times
        raw = []
        for sym in code:
            for bit in _SYM[sym]:
                raw += [bit] * _RF_CYCLES_PER_BIT
        # Sync pulse: 1 tick HIGH + 31 ticks LOW, each repeated _RF_CYCLES_PER_BIT times
        raw += [1] * _RF_CYCLES_PER_BIT + [0] * (31 * _RF_CYCLES_PER_BIT)
        # Pack into 4 × _RF_CYCLES_PER_BIT 32-bit words, MSB first
        for w in range(_WORDS_PER_REP):
            word = 0
            for b in range(32):
                word = (word << 1) | raw[w * 32 + b]
            buf[word_idx + w] = word
        word_idx += _WORDS_PER_REP
    return buf

async def rf_send_signal(code, repeat):
    try:
        _led.value(1)
        cc1101.SetTx()
        buf = expand_signal(code, _RF_SIG_REPEAT[repeat])
        _rf_dma.config(
            read=buf,
            write=_PIO0_SM0_TX_FIFO,
            count=len(buf),
            ctrl=_rf_dma.pack_ctrl(
                size=2,          # 32-bit word transfers
                inc_read=True,   # advance through the buffer
                inc_write=False, # fixed write address (TX FIFO)
                treq_sel=0,      # DREQ_PIO0_TX0
                irq_quiet=False  # fire IRQ on completion
            )
        )
        _rf_sm.restart()
        _rf_sm.active(1)
        _rf_dma.active(1)
        await _rf_dma_done.wait()  # yield to event loop until DMA completes
    finally:
        _rf_sm.active(0)
        cc1101.setSidle()
        _led.value(0)

def on_bluetooth_tx(v):
    response = None
    command = ""
    if v[0] == 0x01:
        response = _BLE_RESP_01
        command = "On/Off Button"
        if _held_buttons["onoff"] == 0:
            _held_buttons["onoff"] = 1
            _RF_QUEUE.put_nowait(("onoff", 1))
    elif v[0] == 0x02:
        response = _BLE_RESP_02
        command = "On/Off Button (Release)"
        # No RF action on release of on/off button
        _held_buttons["onoff"] = 0
    elif v[0] == 0x03:
        response = _BLE_RESP_03
        command = "Speed Button (Release)"
        # No RF action on release of speed button
        _held_buttons["spd"] = 0
    elif v[0] == 0x05:
        response = _BLE_RESP_05
        command = "Speed Up Button"
        if _held_buttons["spd"] == 0:
            _held_buttons["spd"] = 1
            _held_last_ms["spd"] = time.ticks_ms()
            _RF_QUEUE.put_nowait(("spd", 1))
    elif v[0] == 0x06:
        response = _BLE_RESP_06
        command = "Speed Down Button"
        if _held_buttons["spd"] == 0:
            _held_buttons["spd"] = -1
            _held_last_ms["spd"] = time.ticks_ms()
            _RF_QUEUE.put_nowait(("spd", -1))
    elif v[0] == 0x07 and _RF_SIG_SFC_UP is not None and _RF_SIG_SFC_DN is not None:
        response = _BLE_RESP_07
        command = "Secondary Function Up Button"
        if _held_buttons["sfc"] == 0:
            _held_buttons["sfc"] = 1
            _held_last_ms["sfc"] = time.ticks_ms()
            _RF_QUEUE.put_nowait(("sfc", 1))
    elif v[0] == 0x08 and _RF_SIG_SFC_UP is not None and _RF_SIG_SFC_DN is not None:
        response = _BLE_RESP_08
        command = "Secondary Function Down Button"
        if _held_buttons["sfc"] == 0:
            _held_buttons["sfc"] = -1
            _held_last_ms["sfc"] = time.ticks_ms()
            _RF_QUEUE.put_nowait(("sfc", -1))
    elif v[0] == 0x09 and _RF_SIG_SFC_UP is not None and _RF_SIG_SFC_DN is not None:
        response = _BLE_RESP_09
        command = "Secondary Function Button (Release)"
        # No RF action on release of secondary function button
        _held_buttons["sfc"] = 0
    else:
        command = "Unknown ({0})".format(v[0])
    if DEBUG:
        print("BT[{0}]: Recvd: 0x{1} - {2}".format(time.ticks_ms(), "".join("%02x" % i for i in v), command))
    return response

def blink_led():
    x = 0
    while x < 4:
        _led.toggle()
        time.sleep_ms(100)
        x += 1

async def bt_loop_hold_loop():
    while True:
        await uasyncio.sleep_ms(_BT_HOLD_POLL_MS)
        now = time.ticks_ms()
        for cmd in ("spd", "sfc"):
            if _held_buttons[cmd] != 0 and time.ticks_diff(now, _held_last_ms[cmd]) >= _BT_HOLD_REPEAT_MS:
                _held_last_ms[cmd] = now
                _RF_QUEUE.put_nowait((cmd, _held_buttons[cmd]))
                if DEBUG:
                    print("BT[{0}]: Button Held - Adding {1} Command to Queue".format(time.ticks_ms(), cmd))

async def bt_loop_tx():
    while True:
        # Receive command on Command Endpoint
        _, value = await bt_char_tx.written()
        response = on_bluetooth_tx(value)
        # Notify on Notification Endpoint
        if response is not None:
            bt_char_rx.write(response, send_update=True)
        await uasyncio.sleep_ms(0)

async def bt_loop_advertise():
    while True:
        if DEBUG:
            print("Waiting for connection")
        async with await aioble.advertise(
            _BT_ADV_INTERVAL_US,
            name=_BT_DEVICE_NAME,
            services=[_BT_SERV_UUID]
        ) as connection:
            if DEBUG:
                print("Connection from", connection.device)
            blink_led()
            await connection.disconnected(timeout_ms=None)
            # Clear held button states on disconnect to avoid phantom commands
            _held_buttons["onoff"] = 0
            _held_buttons["spd"] = 0
            _held_buttons["sfc"] = 0
            _held_last_ms["spd"] = 0
            _held_last_ms["sfc"] = 0

async def rf_loop():
    while True:
        # Wait for the first command before starting the aggregation window
        send_spd = 0
        send_sfc = 0
        cmd, value = await _RF_QUEUE.get()

        # Start the aggregation window only after the first command arrives
        start = time.ticks_ms()
        if cmd == "onoff":
            # Always send on/off immediately
            await rf_send_signal(_RF_SIG_ON_OFF, 1)
            if DEBUG:
                print("RF[{0}]: Sending On/Off".format(time.ticks_ms()))
        elif cmd == "spd":
            send_spd += value
        elif cmd == "sfc":
            send_sfc += value

        # Aggregate any further commands that arrive within the window
        while True:
            # Check if we have reached the end of the aggregation window
            remaining = _RF_AGG_MS - time.ticks_diff(time.ticks_ms(), start)
            if remaining <= 0:
                break

            # Try to get a command from the queue with a timeout for the remaining aggregation window
            try:
                cmd, value = await uasyncio.wait_for(
                    _RF_QUEUE.get(), remaining / 1000
                )
                if cmd == "onoff":
                    # Always send on/off immediately
                    await rf_send_signal(_RF_SIG_ON_OFF, 1)
                    if DEBUG:
                        print("RF[{0}]: Sending On/Off".format(time.ticks_ms()))
                elif cmd == "spd":
                    send_spd += value
                elif cmd == "sfc":
                    send_sfc += value
            except uasyncio.TimeoutError:
                break

        # Clamp the max change per aggregation window
        requeue = 0
        if send_spd > _RF_SIG_MAX_STEPS:
            requeue = send_spd - _RF_SIG_MAX_STEPS
            send_spd = _RF_SIG_MAX_STEPS
        elif send_spd < -_RF_SIG_MAX_STEPS:
            requeue = send_spd + _RF_SIG_MAX_STEPS
            send_spd = -_RF_SIG_MAX_STEPS
        if requeue != 0:
            _RF_QUEUE.put_nowait(("spd", requeue))
            if DEBUG:
                print("RF[{0}]: Requeueing SPD {1}".format(time.ticks_ms(), requeue))

        requeue = 0
        if send_sfc > _RF_SIG_MAX_STEPS:
            requeue = send_sfc - _RF_SIG_MAX_STEPS
            send_sfc = _RF_SIG_MAX_STEPS
        elif send_sfc < -_RF_SIG_MAX_STEPS:
            requeue = send_sfc + _RF_SIG_MAX_STEPS
            send_sfc = -_RF_SIG_MAX_STEPS
        if requeue != 0:
            _RF_QUEUE.put_nowait(("sfc", requeue))
            if DEBUG:
                print("RF[{0}]: Requeueing SFC {1}".format(time.ticks_ms(), requeue))

        # Send RF Commands if we have any to send
        if send_spd != 0:
            if send_spd > 0:
                await rf_send_signal(_RF_SIG_SPD_UP, send_spd)
            else:
                await rf_send_signal(_RF_SIG_SPD_DN, abs(send_spd))
            if DEBUG:
                print("RF[{0}]: Sending SPD {1}".format(time.ticks_ms(), send_spd))

        if send_sfc != 0:
            if send_sfc > 0:
                await rf_send_signal(_RF_SIG_SFC_UP, send_sfc)
            else:
                await rf_send_signal(_RF_SIG_SFC_DN, abs(send_sfc))
            if DEBUG:
                print("RF[{0}]: Sending SFC {1}".format(time.ticks_ms(), send_sfc))

        await uasyncio.sleep_ms(0)

async def loop():
    t1 = uasyncio.create_task(bt_loop_advertise())
    t2 = uasyncio.create_task(bt_loop_tx())
    t3 = uasyncio.create_task(bt_loop_hold_loop())
    t4 = uasyncio.create_task(rf_loop())
    await uasyncio.gather(t1, t2, t3, t4)

if __name__ == "__main__":
    # Init CC1101
    cc1101 = CC1101()
    cc1101.setSpiPin(0, _CC1101_SCK, _CC1101_MISO, _CC1101_MOSI, _CC1101_SS)
    cc1101.setGDO(_CC1101_GDO0, _CC1101_GDO2)
    cc1101.SelfTest()

    # Configure CC1101 RF Settings
    cc1101.Init()
    cc1101.setPA(10)
    cc1101.setMHZ(_RF_SIG_MHZ)
    cc1101.setModulation(2) # 2 = ASK/OOK
    cc1101.setPktFormat(3)  # Async Serial — GDO0 is the serial data input
    cc1101.setSidle()

    # Init PIO state machine for RF signal generation on GDO0 (pin 20)
    # The CC1101 is in async serial TX mode, so the PIO drives GDO0 directly
    _rf_sm = rp2.StateMachine(0, _pio_ook, freq=_PIO_FREQ, out_base=Pin(_CC1101_GDO0))

    # Init DMA channel to stream signal buffers into the PIO TX FIFO
    _rf_dma = rp2.DMA()
    _rf_dma.irq(_rf_dma_irq)

    # Check MAC Address
    ble = bluetooth.BLE()
    ble.active(True)
    n, _MAC = ble.config('mac')
    print("MAC Address: ", "".join("%02X" % i for i in _MAC))

    # Register Bluetooth GATT server
    bt_service = aioble.Service(_BT_SERV_UUID)
    bt_char_tx = aioble.Characteristic(bt_service, _BT_CHAR_TX, read=True, write=True, capture=True)
    bt_char_rx = aioble.Characteristic(bt_service, _BT_CHAR_RX, notify=True, read=True)
    aioble.register_services(bt_service)

    # Start event loop
    uasyncio.run(loop())
