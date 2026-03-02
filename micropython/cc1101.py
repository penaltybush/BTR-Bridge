# SPDX-License-Identifier: MIT
#
# cc1101.py - MicroPython CC1101 driver
# Copyright (c) 2023-2026 PenaltyBush
# https://github.com/penaltybush/BTR-Bridge
#
# MicroPython port of the ELECHOUSE CC1101 C++ driver:
#   https://github.com/LSatan/SmartRC-CC1101-Driver-Lib
#   Original C++ driver by ELECHOUSE, maintained for Arduino by LSatan.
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

from machine import SPI, Pin
from micropython import const
import time

class CC1101:
    # CC1101 CONFIG REGISTER
    CC1101_IOCFG2       = const(0x00)        # GDO2 output pin configuration
    CC1101_IOCFG1       = const(0x01)        # GDO1 output pin configuration
    CC1101_IOCFG0       = const(0x02)        # GDO0 output pin configuration
    CC1101_FIFOTHR      = const(0x03)        # RX FIFO and TX FIFO thresholds
    CC1101_SYNC1        = const(0x04)        # Sync word, high INT8U
    CC1101_SYNC0        = const(0x05)        # Sync word, low INT8U
    CC1101_PKTLEN       = const(0x06)        # Packet length
    CC1101_PKTCTRL1     = const(0x07)        # Packet automation control
    CC1101_PKTCTRL0     = const(0x08)        # Packet automation control
    CC1101_ADDR         = const(0x09)        # Device address
    CC1101_CHANNR       = const(0x0A)        # Channel number
    CC1101_FSCTRL1      = const(0x0B)        # Frequency synthesizer control
    CC1101_FSCTRL0      = const(0x0C)        # Frequency synthesizer control
    CC1101_FREQ2        = const(0x0D)        # Frequency control word, high INT8U
    CC1101_FREQ1        = const(0x0E)        # Frequency control word, middle INT8U
    CC1101_FREQ0        = const(0x0F)        # Frequency control word, low INT8U
    CC1101_MDMCFG4      = const(0x10)        # Modem configuration
    CC1101_MDMCFG3      = const(0x11)        # Modem configuration
    CC1101_MDMCFG2      = const(0x12)        # Modem configuration
    CC1101_MDMCFG1      = const(0x13)        # Modem configuration
    CC1101_MDMCFG0      = const(0x14)        # Modem configuration
    CC1101_DEVIATN      = const(0x15)        # Modem deviation setting
    CC1101_MCSM2        = const(0x16)        # Main Radio Control State Machine configuration
    CC1101_MCSM1        = const(0x17)        # Main Radio Control State Machine configuration
    CC1101_MCSM0        = const(0x18)        # Main Radio Control State Machine configuration
    CC1101_FOCCFG       = const(0x19)        # Frequency Offset Compensation configuration
    CC1101_BSCFG        = const(0x1A)        # Bit Synchronization configuration
    CC1101_AGCCTRL2     = const(0x1B)        # AGC control
    CC1101_AGCCTRL1     = const(0x1C)        # AGC control
    CC1101_AGCCTRL0     = const(0x1D)        # AGC control
    CC1101_WOREVT1      = const(0x1E)        # High INT8U Event 0 timeout
    CC1101_WOREVT0      = const(0x1F)        # Low INT8U Event 0 timeout
    CC1101_WORCTRL      = const(0x20)        # Wake On Radio control
    CC1101_FREND1       = const(0x21)        # Front end RX configuration
    CC1101_FREND0       = const(0x22)        # Front end TX configuration
    CC1101_FSCAL3       = const(0x23)        # Frequency synthesizer calibration
    CC1101_FSCAL2       = const(0x24)        # Frequency synthesizer calibration
    CC1101_FSCAL1       = const(0x25)        # Frequency synthesizer calibration
    CC1101_FSCAL0       = const(0x26)        # Frequency synthesizer calibration
    CC1101_RCCTRL1      = const(0x27)        # RC oscillator configuration
    CC1101_RCCTRL0      = const(0x28)        # RC oscillator configuration
    CC1101_FSTEST       = const(0x29)        # Frequency synthesizer calibration control
    CC1101_PTEST        = const(0x2A)        # Production test
    CC1101_AGCTEST      = const(0x2B)        # AGC test
    CC1101_TEST2        = const(0x2C)        # Various test settings
    CC1101_TEST1        = const(0x2D)        # Various test settings
    CC1101_TEST0        = const(0x2E)        # Various test settings

    # CC1101 Strobe commands
    CC1101_SRES         = const(0x30)        # Reset chip.
    CC1101_SFSTXON      = const(0x31)        # Enable and calibrate frequency synthesizer (if MCSM0.FS_AUTOCAL=1).
                                             # If in RX/TX: Go to a wait state where only the synthesizer is
                                             # running (for quick RX / TX turnaround).
    CC1101_SXOFF        = const(0x32)        # Turn off crystal oscillator.
    CC1101_SCAL         = const(0x33)        # Calibrate frequency synthesizer and turn it off
                                             # (enables quick start).
    CC1101_SRX          = const(0x34)        # Enable RX. Perform calibration first if coming from IDLE and
                                             # MCSM0.FS_AUTOCAL=1.
    CC1101_STX          = const(0x35)        # In IDLE state: Enable TX. Perform calibration first if
                                             # MCSM0.FS_AUTOCAL=1. If in RX state and CCA is enabled:
                                             # Only go to TX if channel is clear.
    CC1101_SIDLE        = const(0x36)        # Exit RX / TX, turn off frequency synthesizer and exit
                                             # Wake-On-Radio mode if applicable.
    CC1101_SAFC         = const(0x37)        # Perform AFC adjustment of the frequency synthesizer
    CC1101_SWOR         = const(0x38)        # Start automatic RX polling sequence (Wake-on-Radio)
    CC1101_SPWD         = const(0x39)        # Enter power down mode when CSn goes high.
    CC1101_SFRX         = const(0x3A)        # Flush the RX FIFO buffer.
    CC1101_SFTX         = const(0x3B)        # Flush the TX FIFO buffer.
    CC1101_SWORRST      = const(0x3C)        # Reset real time clock.
    CC1101_SNOP         = const(0x3D)        # No operation. May be used to pad strobe commands to two
                                             # INT8Us for simpler software.
    # CC1101 STATUS REGSITER
    CC1101_PARTNUM      = const(0x30)
    CC1101_VERSION      = const(0x31)
    CC1101_FREQEST      = const(0x32)
    CC1101_LQI          = const(0x33)
    CC1101_RSSI         = const(0x34)
    CC1101_MARCSTATE    = const(0x35)
    CC1101_WORTIME1     = const(0x36)
    CC1101_WORTIME0     = const(0x37)
    CC1101_PKTSTATUS    = const(0x38)
    CC1101_VCO_VC_DAC   = const(0x39)
    CC1101_TXBYTES      = const(0x3A)
    CC1101_RXBYTES      = const(0x3B)

    # CC1101 PATABLE,TXFIFO,RXFIFO
    CC1101_PATABLE      = const(0x3E)
    CC1101_TXFIFO       = const(0x3F)
    CC1101_RXFIFO       = const(0x3F)

    # CC1101 Transfer types
    WRITE_SINGLE        = const(0x00)        # write single
    WRITE_BURST         = const(0x40)        # write burst
    READ_SINGLE         = const(0x80)        # read single
    READ_BURST          = const(0xC0)        # read burst
    BYTES_IN_RXFIFO     = const(0x7F)        # byte number in RXfifo
    #max_modul = 6

    # Global Variables
    modulation = 2
    frend0 = 0
    chan = 0
    pa = 12
    last_pa = 0
    SCK_PIN = 0
    MISO_PIN = 0
    MOSI_PIN = 0
    SS_PIN = 0
    GDO0_PIN = 0
    GDO2_PIN = 0
    SCK_PIN_M = []
    MISO_PIN_M = []
    MOSI_PIN_M = []
    SS_PIN_M = []
    GDO0_PIN_M = []
    GDO2_PIN_M = []
    gdo_set = 0
    spi = 0
    ccmode = 0
    MHz = 433.92
    m4RxBw = 0
    m4DaRa = 0
    m2DCOFF = 0
    m2MODFM = 0
    m2MANCH = 0
    m2SYNCM = 0
    m1FEC = 0
    m1PRE = 0
    m1CHSP = 0
    pc1PQT = 0
    pc1CRC_AF = 0
    pc1APP_ST = 0
    pc1ADRCHK = 0
    pc0WDATA = 0
    pc0PktForm = 0
    pc0CRC_EN = 0
    pc0LenConf = 0
    trxstate = 0
    clb1 = [24,28]
    clb2 = [31,38]
    clb3 = [65,76]
    clb4 = [77,79]

    # PA Tables
    PA_TABLE     = [0x00,0xC0,0x00,0x00,0x00,0x00,0x00,0x00]
    #               -30  -20  -15  -10   0    5    7    10
    PA_TABLE_315 = bytes([0x12,0x0D,0x1C,0x34,0x51,0x85,0xCB,0xC2,])           # 300 - 348
    PA_TABLE_433 = bytes([0x12,0x0E,0x1D,0x34,0x60,0x84,0xC8,0xC0,])           # 387 - 464
    #               -30  -20  -15  -10  -6    0    5    7    10   12
    PA_TABLE_868 = bytes([0x03,0x17,0x1D,0x26,0x37,0x50,0x86,0xCD,0xC5,0xC0,]) # 779 - 899.99
    #               -30  -20  -15  -10  -6    0    5    7    10   11
    PA_TABLE_915 = bytes([0x03,0x0E,0x1E,0x27,0x38,0x8E,0x84,0xCC,0xC3,0xC0,]) # 900 - 928

    def _spi_start(self):
        self._miso = Pin(self.MISO_PIN)
        self._mosi = Pin(self.MOSI_PIN)
        self._sck = Pin(self.SCK_PIN)
        self._ss = Pin(self.SS_PIN, mode=Pin.OUT, value=1)
        self._spi = SPI(self.SPI_ID,
                        baudrate=1000000,
                        sck=self._sck,
                        mosi=self._mosi,
                        miso=self._miso)

    def _spi_end(self):
        self._spi.deinit()

    def _gdo_set(self):
        self._gdo0 = Pin(self.GDO0_PIN, mode=Pin.OUT, value=0)
        self._gdo2 = Pin(self.GDO2_PIN, mode=Pin.IN)

    def _gdo0_set(self):
        self._gdo0 = Pin(self.GDO0_PIN, mode=Pin.IN)

    def _select(self):
        self._ss.value(0)

    def _deselect(self):
        self._ss.value(1)

    def _spi_wait_miso(self):
        while self._miso.value() != 0:
            pass

    def _reset(self):
        self._select()
        time.sleep_ms(1)
        self._deselect()
        time.sleep_ms(1)
        self._select()
        self._spi_wait_miso()
        self._spi.write(bytearray([CC1101.CC1101_SRES]))
        self._spi_wait_miso()
        self._deselect()

    def Init(self):
        self._set_spi()
        self._spi_start()
        self._deselect()
        self._reset()
        self._regConfigSettings()
        self._spi_end()

    def SpiWriteReg(self, addr, value):
        buf = bytearray(2)
        buf[0] = addr | CC1101.WRITE_SINGLE
        buf[1] = value
        self._spi_start()
        self._select()
        self._spi_wait_miso()
        self._spi.write(buf)
        self._deselect()
        self._spi_end()

    def SpiWriteBurstReg(self, addr, buffer, num):
        buf = bytearray(1)
        buf[0] = addr | CC1101.WRITE_BURST
        buf.extend(buffer[:num])
        self._spi_start()
        self._select()
        self._spi_wait_miso()
        self._spi.write(buf)
        self._deselect()
        self._spi_end()

    def SpiStrobe(self, strobe):
        buf = bytearray(1)
        buf[0] = strobe | CC1101.WRITE_SINGLE
        self._spi_start()
        self._select()
        self._spi_wait_miso()
        self._spi.write(buf)
        self._deselect()
        self._spi_end()

    def SpiReadReg(self, addr):
        buf = bytearray(2)
        buf[0] = addr | CC1101.READ_SINGLE
        self._spi_start()
        self._select()
        self._spi_wait_miso()
        self._spi.write_readinto(buf, buf)
        """ CC1101 SPI/26 Mhz synchronization bug - see CC1101 errata
            When reading the following registers two consecutive reads
            must give the same result to be OK. """
        if addr in [CC1101.CC1101_FREQEST, CC1101.CC1101_MARCSTATE, CC1101.CC1101_RXBYTES,
                    CC1101.CC1101_TXBYTES, CC1101.CC1101_WORTIME0, CC1101.CC1101_WORTIME1]:
            value = buf[1]
            while True:
                buf[0] = addr | CC1101.READ_SINGLE
                self._spi.write_readinto(buf, buf)
                if value == buf[1]:
                    break
                value = buf[1]
        self._deselect()
        self._spi_end()
        return buf[1]

    def SpiReadBurstReg(self, addr, num):
        buf = bytearray(num + 1)
        buf[0] = addr | CC1101.READ_BURST
        self._spi_start()
        self._select()
        self._spi_wait_miso()
        self._spi.write_readinto(buf, buf)
        self._deselect()
        self._spi_end()
        return buf[1:]

    def SpiReadStatus(self, addr):
        buf = bytearray(2)
        buf[0] = addr | CC1101.READ_BURST
        self._spi_start()
        self._select()
        self._spi_wait_miso()
        self._spi.write_readinto(buf, buf)
        self._deselect()
        self._spi_end()
        return buf[1]

    def _set_spi(self):
        if self.spi == 0:
            self.SPI_ID = 0
            self.SCK_PIN = 18
            self.MISO_PIN = 16
            self.MOSI_PIN = 19
            self.SS_PIN = 17

    def setSpiPin(self, id, sck, miso, mosi, ss):
        self.spi = 1
        self.SPI_ID = id
        self.SCK_PIN = sck
        self.MISO_PIN = miso
        self.MOSI_PIN = mosi
        self.SS_PIN = ss

    def addSpiPin(self, sck, miso, mosi, ss, modul):
        self.spi = 1
        self.SCK_PIN_M[modul] = sck
        self.MISO_PIN_M[modul] = miso
        self.MOSI_PIN_M[modul] = mosi
        self.SS_PIN_M[modul] = ss

    def setGDO(self, gdo0, gdo2):
        self.GDO0_PIN = gdo0
        self.GDO2_PIN = gdo2
        self._gdo_set()

    def setGDO0(self, gdo0):
        self.GDO0_PIN = gdo0
        self._gdo0_set()

    def addGDO(self, gdo0, gdo2, modul):
        self.GDO0_PIN_M[modul] = gdo0
        self.GDO2_PIN_M[modul] = gdo2
        self.gdo_set = 2
        self._gdo_set()

    def addGDO0(self, gdo0, modul):
        self.GDO0_PIN_M[modul] = gdo0
        self.gdo_set = 1
        self._gdo0_set()

    def setModul(self, modul):
        self.SCK_PIN = self.SCK_PIN_M[modul]
        self.MISO_PIN = self.MISO_PIN_M[modul]
        self.MOSI_PIN = self.MOSI_PIN_M[modul]
        self.SS_PIN = self.SS_PIN_M[modul]
        if self.gdo_set == 1:
            self.GDO0_PIN = self.GDO0_PIN_M[modul]
        elif self.gdo_set == 2:
            self.GDO0_PIN = self.GDO0_PIN_M[modul]
            self.GDO2_PIN = self.GDO2_PIN_M[modul]

    def setCCMode(self, s):
        self.ccmode = s
        if self.ccmode == 1:
            self.SpiWriteReg(CC1101.CC1101_IOCFG2, 0x0B)
            self.SpiWriteReg(CC1101.CC1101_IOCFG0, 0x06)
            self.SpiWriteReg(CC1101.CC1101_PKTCTRL0, 0x05)
            self.SpiWriteReg(CC1101.CC1101_MDMCFG3, 0xF8)
            self.SpiWriteReg(CC1101.CC1101_MDMCFG4, 11+self.m4RxBw)
        else:
            self.SpiWriteReg(CC1101.CC1101_IOCFG2, 0x0D)
            self.SpiWriteReg(CC1101.CC1101_IOCFG0, 0x0D)
            self.SpiWriteReg(CC1101.CC1101_PKTCTRL0, 0x32)
            self.SpiWriteReg(CC1101.CC1101_MDMCFG3, 0x93)
            self.SpiWriteReg(CC1101.CC1101_MDMCFG4, 7+self.m4RxBw)
        self.setModulation(self.modulation)

    def setModulation(self, m):
        if m > 4: m = 4
        self.modulation = m
        self._split_MDMCFG2()
        if m == 0: # 2-FSK
            self.m2MODFM = 0x00
            self.frend0 = 0x10
        elif m == 1: # GFSK
            self.m2MODFM = 0x10
            self.frend0 = 0x10
        elif m == 2: # ASK
            self.m2MODFM = 0x30
            self.frend0 = 0x11
        elif m == 3: # 4-FSK
            self.m2MODFM = 0x40
            self.frend0 = 0x10
        elif m == 4: # MSK
            self.m2MODFM = 0x70
            self.frend0 = 0x10
        self.SpiWriteReg(CC1101.CC1101_MDMCFG2, self.m2DCOFF + self.m2MODFM + self.m2MANCH + self.m2SYNCM)
        self.SpiWriteReg(CC1101.CC1101_FREND0, self.frend0)
        self.setPA(self.pa)

    def setPA(self, p):
        a = 0
        self.pa = p
        if self.MHz >= 300 and self.MHz <= 340:
            if self.pa <= -30: a = CC1101.PA_TABLE_315[0]
            elif self.pa > -30 and self.pa <= -20: a = CC1101.PA_TABLE_315[1]
            elif self.pa > -20 and self.pa <= -15:  a = CC1101.PA_TABLE_315[2]
            elif self.pa > -15 and self.pa <= -10: a = CC1101.PA_TABLE_315[3]
            elif self.pa > -10 and self.pa <= 0: a = CC1101.PA_TABLE_315[4]
            elif self.pa > 0 and self.pa <= 5: a = CC1101.PA_TABLE_315[5]
            elif self.pa > 5 and self.pa <= 7: a = CC1101.PA_TABLE_315[6]
            elif self.pa > 7: a = CC1101.PA_TABLE_315[7]
            self.last_pa = 1
        elif self.MHz >= 378 and self.MHz <= 464:
            if self.pa <= -30: a = CC1101.PA_TABLE_433[0]
            elif self.pa > -30 and self.pa <= -20: a = CC1101.PA_TABLE_433[1]
            elif self.pa > -20 and self.pa <= -15: a = CC1101.PA_TABLE_433[2]
            elif self.pa > -15 and self.pa <= -10: a = CC1101.PA_TABLE_433[3]
            elif self.pa > -10 and self.pa <= 0: a = CC1101.PA_TABLE_433[4]
            elif self.pa > 0 and self.pa <= 5: a = CC1101.PA_TABLE_433[5]
            elif self.pa > 5 and self.pa <= 7: a = CC1101.PA_TABLE_433[6]
            elif self.pa > 7: a = CC1101.PA_TABLE_433[7]
            self.last_pa = 2
        elif self.MHz >= 779 and self.MHz <= 899.99:
            if self.pa <= -30: a = CC1101.PA_TABLE_868[0]
            elif self.pa > -30 and self.pa <= -20: a = CC1101.PA_TABLE_868[1]
            elif self.pa > -20 and self.pa <= -15: a = CC1101.PA_TABLE_868[2]
            elif self.pa > -15 and self.pa <= -10: a = CC1101.PA_TABLE_868[3]
            elif self.pa > -10 and self.pa <= -6: a = CC1101.PA_TABLE_868[4]
            elif self.pa > -6 and self.pa <= 0: a = CC1101.PA_TABLE_868[5]
            elif self.pa > 0 and self.pa <= 5: a = CC1101.PA_TABLE_868[6]
            elif self.pa > 5 and self.pa <= 7: a = CC1101.PA_TABLE_868[7]
            elif self.pa > 7 and self.pa <= 10: a = CC1101.PA_TABLE_868[8]
            elif self.pa > 10: a = CC1101.PA_TABLE_868[9]
            self.last_pa = 3
        elif self.MHz >= 900 and self.MHz <= 928:
            if self.pa <= -30: a = CC1101.PA_TABLE_915[0]
            elif self.pa > -30 and self.pa <= -20: a = CC1101.PA_TABLE_915[1]
            elif self.pa > -20 and self.pa <= -15: a = CC1101.PA_TABLE_915[2]
            elif self.pa > -15 and self.pa <= -10: a = CC1101.PA_TABLE_915[3]
            elif self.pa > -10 and self.pa <= -6: a = CC1101.PA_TABLE_915[4]
            elif self.pa > -6 and self.pa <= 0: a = CC1101.PA_TABLE_915[5]
            elif self.pa > 0 and self.pa <= 5: a = CC1101.PA_TABLE_915[6]
            elif self.pa > 5 and self.pa <= 7: a = CC1101.PA_TABLE_915[7]
            elif self.pa > 7 and self.pa <= 10: a = CC1101.PA_TABLE_915[8]
            elif self.pa > 10: a = CC1101.PA_TABLE_915[9]
            self.last_pa = 4
        if self.modulation == 2:
            self.PA_TABLE[0] = 0
            self.PA_TABLE[1] = a
        else:
            self.PA_TABLE[0] = a
            self.PA_TABLE[1] = 0
        self.SpiWriteBurstReg(CC1101.CC1101_PATABLE, bytes(self.PA_TABLE), 8)

    def setMHZ(self, mhz):
        freq2 = 0
        freq1 = 0
        freq0 = 0
        self.MHz = mhz
        i = 0
        while i == 0:
            if mhz >= 26:
                mhz -= 26
                freq2 += 1
            elif mhz >= 0.1015625:
                mhz -= 0.1015625
                freq1 += 1
            elif mhz >= 0.00039675:
                mhz -= 0.00039675
                freq0 += 1
            else: i = 1
        if freq0 > 255:
            freq1 += 1
            freq0 -= 256
        self.SpiWriteReg(CC1101.CC1101_FREQ2, freq2)
        self.SpiWriteReg(CC1101.CC1101_FREQ1, freq1)
        self.SpiWriteReg(CC1101.CC1101_FREQ0, freq0)
        self._calibrate()

    def _calibrate(self):
        if self.MHz >= 300 and self.MHz <= 348:
            self.SpiWriteReg(CC1101.CC1101_FSCTRL0, self._map(self.MHz, 300, 348, self.clb1[0], self.clb1[1]))
            if self.MHz < 322.88: self.SpiWriteReg(CC1101.CC1101_TEST0, 0x0B)
            else:
                self.SpiWriteReg(CC1101.CC1101_TEST0, 0x09)
                s = self.SpiReadStatus(CC1101.CC1101_FSCAL2)
                if s < 32: self.SpiWriteReg(CC1101.CC1101_FSCAL2, s+32)
                if self.last_pa != 1: self.setPA(self.pa)
        elif self.MHz >= 378 and self.MHz <= 464:
            self.SpiWriteReg(CC1101.CC1101_FSCTRL0, self._map(self.MHz, 378, 464, self.clb2[0], self.clb2[1]))
            if self.MHz < 430.5: self.SpiWriteReg(CC1101.CC1101_TEST0, 0x0B)
            else:
                self.SpiWriteReg(CC1101.CC1101_TEST0, 0x09)
                s = self.SpiReadStatus(CC1101.CC1101_FSCAL2)
                if s < 32: self.SpiWriteReg(CC1101.CC1101_FSCAL2, s+32)
                if self.last_pa != 2: self.setPA(self.pa)
        elif self.MHz >= 779 and self.MHz <= 899.99:
            self.SpiWriteReg(CC1101.CC1101_FSCTRL0, self._map(self.MHz, 779, 899, self.clb3[0], self.clb3[1]))
            if self.MHz < 861: self.SpiWriteReg(CC1101.CC1101_TEST0, 0x0B)
            else:
                self.SpiWriteReg(CC1101.CC1101_TEST0, 0x09)
                s = self.SpiReadStatus(CC1101.CC1101_FSCAL2)
                if s < 32: self.SpiWriteReg(CC1101.CC1101_FSCAL2, s+32)
                if self.last_pa != 3: self.setPA(self.pa)
        elif self.MHz >= 900 and self.MHz <= 928:
            self.SpiWriteReg(CC1101.CC1101_FSCTRL0, self._map(self.MHz, 900, 928, self.clb4[0], self.clb4[1]))
            self.SpiWriteReg(CC1101.CC1101_TEST0, 0x09)
            s = self.SpiReadStatus(CC1101.CC1101_FSCAL2)
            if s < 32: self.SpiWriteReg(CC1101.CC1101_FSCAL2, s+32)
            if self.last_pa != 4: self.setPA(self.pa)

    def setClb(self, b, s, e):
        if b == 1:
            self.clb1[0]=s
            self.clb1[1]=e
        elif b == 2:
            self.clb2[0]=s
            self.clb2[1]=e
        elif b == 3:
            self.clb3[0]=s
            self.clb3[1]=e
        elif b == 4:
            self.clb4[0]=s
            self.clb4[1]=e

    def getCC1101(self):
        self._set_spi()
        if self.SpiReadStatus(CC1101.CC1101_VERSION) > 0:
            return 1
        else:
            return 0

    def getMode(self):
        return self.trxstate

    def setSyncWord(self, sh, sl):
        self.SpiWriteReg(CC1101.CC1101_SYNC1, sh)
        self.SpiWriteReg(CC1101.CC1101_SYNC0, sl)

    def setAddr(self, v):
        self.SpiWriteReg(CC1101.CC1101_ADDR, v)

    def setPQT(self, v):
        self._split_PKTCTRL1()
        self.pc1PQT = 0
        if v > 7: v = 7
        self.pc1PQT = v * 32
        self.SpiWriteReg(CC1101.CC1101_PKTCTRL1, self.pc1PQT + self.pc1CRC_AF + self.pc1APP_ST + self.pc1ADRCHK)

    def setCRC_AF(self, v):
        self._split_PKTCTRL1()
        self.pc1CRC_AF = 0
        if v == 1: self.pc1CRC_AF = 8
        self.SpiWriteReg(CC1101.CC1101_PKTCTRL1, self.pc1PQT + self.pc1CRC_AF + self.pc1APP_ST + self.pc1ADRCHK)

    def setAppendStatus(self, v):
        self._split_PKTCTRL1()
        self.pc1APP_ST = 0
        if v == 1: self.pc1APP_ST = 4
        self.SpiWriteReg(CC1101.CC1101_PKTCTRL1, self.pc1PQT + self.pc1CRC_AF + self.pc1APP_ST + self.pc1ADRCHK)

    def setAdrChk(self, v):
        self._split_PKTCTRL1()
        self.pc1ADRCHK = 0
        if v > 3: v = 3
        self.pc1ADRCHK = v
        self.SpiWriteReg(CC1101.CC1101_PKTCTRL1, self.pc1PQT + self.pc1CRC_AF + self.pc1APP_ST + self.pc1ADRCHK)

    def setWhiteData(self, v):
        self._split_PKTCTRL0()
        self.pc0WDATA = 0
        if v == 1: self.pc0WDATA = 64
        self.SpiWriteReg(CC1101.CC1101_PKTCTRL0, self.pc0WDATA + self.pc0PktForm + self.pc0CRC_EN + self.pc0LenConf)

    def setPktFormat(self, v):
        self._split_PKTCTRL0()
        self.pc0PktForm = 0
        if v > 3: v = 3
        self.pc0PktForm = v * 16
        self.SpiWriteReg(CC1101.CC1101_PKTCTRL0, self.pc0WDATA + self.pc0PktForm + self.pc0CRC_EN + self.pc0LenConf)

    def setCrc(self, v):
        self._split_PKTCTRL0()
        self.pc0CRC_EN = 0
        if v == 1: self.pc0CRC_EN = 4
        self.SpiWriteReg(CC1101.CC1101_PKTCTRL0, self.pc0WDATA + self.pc0PktForm + self.pc0CRC_EN + self.pc0LenConf)

    def setLengthConfig(self, v):
        self._split_PKTCTRL0()
        self.pc0LenConf = 0
        if v > 3: v = 3
        self.pc0LenConf = v
        self.SpiWriteReg(CC1101.CC1101_PKTCTRL0, self.pc0WDATA + self.pc0PktForm + self.pc0CRC_EN + self.pc0LenConf)

    def setPacketLength(self, v):
        self.SpiWriteReg(CC1101.CC1101_PKTLEN, v)

    def setDcFilterOff(self, v):
        self._split_MDMCFG2()
        self.m2DCOFF = 0
        if v == 1: self.m2DCOFF = 128
        self.SpiWriteReg(CC1101.CC1101_MDMCFG2, self.m2DCOFF + self.m2MODFM + self.m2MANCH + self.m2SYNCM)

    def setManchester(self, v):
        self._split_MDMCFG2()
        self.m2MANCH = 0
        if v == 1: self.m2MANCH = 8
        self.SpiWriteReg(CC1101.CC1101_MDMCFG2, self.m2DCOFF + self.m2MODFM + self.m2MANCH + self.m2SYNCM)

    def setSyncMode(self, v):
        self._split_MDMCFG2()
        self.m2SYNCM = 0
        if v > 7: v = 7
        self.m2SYNCM = v
        self.SpiWriteReg(CC1101.CC1101_MDMCFG2, self.m2DCOFF + self.m2MODFM + self.m2MANCH + self.m2SYNCM)

    def setFEC(self, v):
        self._split_MDMCFG1()
        self.m1FEC = 0
        if v == 1: self.m1FEC = 128
        self.SpiWriteReg(CC1101.CC1101_MDMCFG1, self.m1FEC + self.m1PRE + self.m1CHSP)

    def setPRE(self, v):
        self._split_MDMCFG1()
        self.m1PRE = 0
        if v > 7: v = 7
        self.m1PRE = v * 16
        self.SpiWriteReg(CC1101.CC1101_MDMCFG1, self.m1FEC + self.m1PRE + self.m1CHSP)

    def setChannel(self, ch):
        self.chan = ch
        self.SpiWriteReg(CC1101.CC1101_CHANNR, self.chan)

    def setChsp(self, f):
        self._split_MDMCFG1()
        MDMCFG0 = 0
        self.m1CHSP = 0
        if f > 405.456543: f = 405.456543
        if f < 25.390625: f = 25.390625
        i = 0
        while i < 5:
            if f <= 50.682068:
                f -= 25.390625
                f /= 0.0991825
                MDMCFG0 = f
                s1 = (f - MDMCFG0) *10
                if s1 >= 5: MDMCFG0 += 1
                i = 5
            else:
                self.m1CHSP += 1
                f /= 2
            i += 1
        self.SpiWriteReg(CC1101.CC1101_MDMCFG1, self.m1FEC + self.m1PRE + self.m1CHSP)
        self.SpiWriteReg(CC1101.CC1101_MDMCFG0, MDMCFG0)

    def setRxBW(self, f):
        self._split_MDMCFG4()
        s1 = 3
        s2 = 3
        i = 0
        while i < 3:
            if f > 101.5625: f /= 2; s1 -= 1
            else: i = 3
            i += 1
        i = 0
        while i < 3:
            if f > 58.1: f /= 1.25; s2-= 1
            else: i = 3
            i += 1
        s1 *= 64
        s2 *= 16
        self.m4RxBw = s1 + s2
        self.SpiWriteReg(CC1101.CC1101_MDMCFG4, self.m4RxBw + self.m4DaRa)

    def setDRate(self, d):
        self._split_MDMCFG4()
        c = d
        MDMCFG3 = 0
        if c > 1621.83: c = 1621.83
        if c < 0.0247955: c = 0.0247955
        self.m4DaRa = 0
        i = 0
        while i < 20:
            if c <= 0.0494942:
                c = c - 0.0247955
                c = c / 0.00009685
                MDMCFG3 = c
                s1 = (c - MDMCFG3) *10
                if s1 >= 5: MDMCFG3 += 1
                i = 20
            else:
                self.m4DaRa += 1
                c = c / 2
            i += 1
        self.SpiWriteReg(CC1101.CC1101_MDMCFG4, self.m4RxBw + self.m4DaRa)
        self.SpiWriteReg(CC1101.CC1101_MDMCFG3, MDMCFG3)

    def setDeviation(self, d):
        f = 1.586914
        v = 0.19836425
        c = 0
        if d > 380.859375: d = 380.859375
        if d < 1.586914: d = 1.586914
        i = 0
        while i < 255:
            f += v
            if c == 7: v *= 2; c -= 1; i += 8
            if f >= d: c = i; i = 255
            c += 1
            i += 1
        self.SpiWriteReg(CC1101.CC1101_DEVIATN, c)

    def _split_PKTCTRL1(self):
        calc = self.SpiReadStatus(CC1101.CC1101_PKTCTRL1)
        self.pc1PQT = 0
        self.pc1CRC_AF = 0
        self.pc1APP_ST = 0
        self.pc1ADRCHK = 0
        i = 0
        while i == 0:
            if calc >= 32: calc -= 32; self.pc1PQT += 32
            elif calc >= 8: calc -= 8; self.pc1CRC_AF += 8
            elif calc >= 4: calc -= 4; self.pc1APP_ST += 4
            else: self.pc1ADRCHK = calc; i = 1

    def _split_PKTCTRL0(self):
        calc = self.SpiReadStatus(CC1101.CC1101_PKTCTRL0)
        self.pc0WDATA = 0
        self.pc0PktForm = 0
        self.pc0CRC_EN = 0
        self.pc0LenConf = 0
        i = 0
        while i == 0:
            if calc >= 64: calc -= 64; self.pc0WDATA += 64
            elif calc >= 16: calc -= 16; self.pc0PktForm += 16
            elif calc >= 4: calc -= 4; self.pc0CRC_EN += 4
            else: self.pc0LenConf = calc; i = 1

    def _split_MDMCFG1(self):
        calc = self.SpiReadStatus(CC1101.CC1101_MDMCFG1)
        self.m1FEC = 0
        self.m1PRE = 0
        self.m1CHSP = 0
        i = 0
        while i == 0:
            if calc >= 128: calc -= 128; self.m1FEC += 128
            elif calc >= 16: calc -= 16; self.m1PRE += 16
            else: self.m1CHSP = calc; i=1

    def _split_MDMCFG2(self):
        calc = self.SpiReadStatus(CC1101.CC1101_MDMCFG2)
        self.m2DCOFF = 0
        self.m2MODFM = 0
        self.m2MANCH = 0
        self.m2SYNCM = 0
        i = 0
        while i == 0:
            if calc >= 128: calc -= 128; self.m2DCOFF += 128
            elif calc >= 16: calc -= 16; self.m2MODFM += 16
            elif calc >= 8: calc -= 8; self.m2MANCH += 8
            else: self.m2SYNCM = calc; i = 1

    def _split_MDMCFG4(self):
        calc = self.SpiReadStatus(CC1101.CC1101_MDMCFG4)
        self.m4RxBw = 0
        self.m4DaRa = 0
        i = 0
        while i == 0:
            if calc >= 64: calc -= 64; self.m4RxBw += 64
            elif calc >= 16: calc -= 16; self.m4RxBw += 16
            else: self.m4DaRa = calc; i = 1

    def _regConfigSettings(self):
        self.SpiWriteReg(CC1101.CC1101_FSCTRL1,  0x06)
        self.setCCMode(self.ccmode)
        self.setMHZ(self.MHz)
        self.SpiWriteReg(CC1101.CC1101_MDMCFG1,  0x02)
        self.SpiWriteReg(CC1101.CC1101_MDMCFG0,  0xF8)
        self.SpiWriteReg(CC1101.CC1101_CHANNR,   self.chan)
        self.SpiWriteReg(CC1101.CC1101_DEVIATN,  0x47)
        self.SpiWriteReg(CC1101.CC1101_FREND1,   0x56)
        self.SpiWriteReg(CC1101.CC1101_MCSM0 ,   0x18)
        self.SpiWriteReg(CC1101.CC1101_FOCCFG,   0x16)
        self.SpiWriteReg(CC1101.CC1101_BSCFG,    0x1C)
        self.SpiWriteReg(CC1101.CC1101_AGCCTRL2, 0xC7)
        self.SpiWriteReg(CC1101.CC1101_AGCCTRL1, 0x00)
        self.SpiWriteReg(CC1101.CC1101_AGCCTRL0, 0xB2)
        self.SpiWriteReg(CC1101.CC1101_FSCAL3,   0xE9)
        self.SpiWriteReg(CC1101.CC1101_FSCAL2,   0x2A)
        self.SpiWriteReg(CC1101.CC1101_FSCAL1,   0x00)
        self.SpiWriteReg(CC1101.CC1101_FSCAL0,   0x1F)
        self.SpiWriteReg(CC1101.CC1101_FSTEST,   0x59)
        self.SpiWriteReg(CC1101.CC1101_TEST2,    0x81)
        self.SpiWriteReg(CC1101.CC1101_TEST1,    0x35)
        self.SpiWriteReg(CC1101.CC1101_TEST0,    0x09)
        self.SpiWriteReg(CC1101.CC1101_PKTCTRL1, 0x04)
        self.SpiWriteReg(CC1101.CC1101_ADDR,     0x00)
        self.SpiWriteReg(CC1101.CC1101_PKTLEN,   0x00)

    def SetTx(self, mhz = None):
        self.SpiStrobe(CC1101.CC1101_SIDLE)
        if mhz != None: self.setMHZ(mhz)
        self.SpiStrobe(CC1101.CC1101_STX)
        self.trxstate = 1

    def SetRx(self, mhz = None):
        self.SpiStrobe(CC1101.CC1101_SIDLE)
        if mhz != None: self.setMHZ(mhz)
        self.SpiStrobe(CC1101.CC1101_SRX)
        self.trxstate = 2

    def getRssi(self):
        rssi = self.SpiReadStatus(CC1101.CC1101_RSSI)
        if rssi >= 128: rssi = (rssi-256)/2-74
        else: rssi = (rssi/2)-74
        return rssi

    def getLqi(self):
        lqi = self.SpiReadStatus(CC1101.CC1101_LQI)
        return lqi

    def setSres(self):
        self.SpiStrobe(CC1101.CC1101_SRES)
        self.trxstate = 0

    def setSidle(self):
        self.SpiStrobe(CC1101.CC1101_SIDLE)
        self.trxstate = 0

    def goSleep(self):
        self.trxstate = 0
        self.SpiStrobe(CC1101.CC1101_SIDLE) # Exit RX / TX, turn off frequency synthesizer and exit.
        self.SpiStrobe(CC1101.CC1101_SPWD) # Enter power down mode when CSn goes high.

    def SendData(self, txBuffer, size = None, t = None):
        if size == None: size = len(txBuffer)
        buf = bytearray(txBuffer)
        self.SpiWriteReg(CC1101.CC1101_TXFIFO, size)
        self.SpiWriteBurstReg(CC1101.CC1101_TXFIFO, buf, size) # write data to send
        self.SpiStrobe(CC1101.CC1101_SIDLE)
        self.SpiStrobe(CC1101.CC1101_STX) # start send
        if t == None:
            while not self._gdo0.value(): pass # Wait for GDO0 to be set -> sync transmitted
            while     self._gdo0.value(): pass # Wait for GDO0 to be cleared -> end of packet
        else:
            time.sleep_ms(t)
        self.SpiStrobe(CC1101.CC1101_SFTX) # flush TXfifo
        self.trxstate = 1

    def CheckCRC(self):
        lqi = self.SpiReadStatus(CC1101.CC1101_LQI)
        crc_ok = lqi & 0x80 # Read bit 7

        if crc_ok == 0x80:
            return True
        else:
            self.SpiStrobe(CC1101.CC1101_SFRX)
            self.SpiStrobe(CC1101.CC1101_SRX)
            return False

    def CheckRxFifo(self, t):
        if self.trxstate != 2: self.SetRx()
        if self.SpiReadStatus(CC1101.CC1101_RXBYTES) & CC1101.BYTES_IN_RXFIFO:
            time.sleep_ms(t)
            return True
        else:
            return False

    def CheckReceiveFlag(self):
        if self.trxstate != 2: self.SetRx()
        if self._gdo0.value(): # receive data
            while self._gdo0.value(): pass
            return True
        else: # no data
            return False

    def ReceiveData(self, rxBuffer):
        if self.SpiReadStatus(CC1101.CC1101_RXBYTES) & CC1101.BYTES_IN_RXFIFO:
            size = self.SpiReadReg(CC1101.CC1101_RXFIFO)
            rxBuffer[:size] = self.SpiReadBurstReg(CC1101.CC1101_RXFIFO, size)
            status = self.SpiReadBurstReg(CC1101.CC1101_RXFIFO, 2)
            self.SpiStrobe(CC1101.CC1101_SFRX)
            self.SpiStrobe(CC1101.CC1101_SRX)
            return size
        else:
            self.SpiStrobe(CC1101.CC1101_SFRX)
            self.SpiStrobe(CC1101.CC1101_SRX)
            return 0

    def _map(self, x, in_min, in_max, out_min, out_max):
        return int((int(x) - int(in_min)) * (int(out_max) - int(out_min)) / (int(in_max) - int(in_min)) + int(out_min))

    def SelfTest(self):
        part_number = self.SpiReadStatus(CC1101.CC1101_PARTNUM)
        component_version = self.SpiReadStatus(CC1101.CC1101_VERSION)
        # These asserts are based on the documentation
        # Section 29.3 "Status Register Details"
        # On reset PARTNUM == 0x00
        # On reset VERSION == 0x14
        print("Part Number (0x00): 0x{:02X}".format(part_number))
        print("Component Version (0x14): 0x{:02X}".format(component_version))

    def SetGdo0Value(self, v):
        self._gdo0.value(v)

if __name__ == "__main__":
    cc1101 = CC1101()
    cc1101.setSpiPin(0, 16, 19, 18, 17)
    cc1101.setGDO(20, 21)

    if cc1101.getCC1101():
        print("Connection OK.")
    else:
        print("Connection Error.")
    cc1101.SelfTest()
