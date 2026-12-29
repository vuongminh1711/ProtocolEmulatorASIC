# SPDX-License-Identifier: Apache-2.0
"""Checks the device models themselves, good waveforms and broken ones.

SPOILER: contains working waveforms. Write your own drafts first.
Run: python -m pytest check_protocols.py
"""
import pytest
from protocols import I2cTarget, SpiTarget, UartReceiver

CPB = 60_000_000 / 115_200


def uart(data, cpb=CPB, stop=1, drift=0):
    rx = UartReceiver(CPB)
    levels, t = [1] * 50, 0.0
    for byte in data:
        for bit in [0] + [byte >> i & 1 for i in range(8)] + [stop]:
            t += cpb + drift
            levels += [bit] * (round(t) - (len(levels) - 50))
    for v in levels + [1] * 600:
        rx.step(v)
    return rx


def test_uart_every_byte():
    rx = uart(range(256))
    assert rx.bytes == list(range(256)) and not rx.errors


def test_uart_catches_drift_the_receiver_would_accept():
    rx = uart([0x55], drift=8)
    assert rx.bytes == [0x55] and rx.errors


def test_uart_catches_missing_stop():
    assert any("stop" in e for e in uart([0x00], stop=0).errors)


def spi(mode, out, reply, nbits=None, half=4):
    dev = SpiTarget(mode, reply)
    cpol, cpha = mode >> 1, mode & 1
    got, bits = [], [b >> (7 - i) & 1 for b in out for i in range(8)][:nbits]

    def hold(cs, sck, mosi):
        for _ in range(half):
            m = dev.step(cs, sck, mosi)
        return m
    hold(1, cpol, 0)
    hold(0, cpol, bits[0])
    for b in bits:
        if cpha:
            miso = hold(0, 1 - cpol, b)
            hold(0, cpol, b)
        else:
            miso = hold(0, cpol, b)
            hold(0, 1 - cpol, b)
        got.append(miso)
    hold(0, cpol, bits[-1])
    hold(1, cpol, 0)
    return dev, [int("".join(map(str, got[i:i + 8])), 2) for i in range(0, len(got), 8)]


@pytest.mark.parametrize("mode", range(4))
def test_spi_modes(mode):
    dev, got = spi(mode, [0xA5, 0x01, 0x80], [0x3C, 0x81, 0x7E])
    assert dev.received == [0xA5, 0x01, 0x80]
    assert got == [0x3C, 0x81, 0x7E] and not dev.errors


def test_spi_catches_short_frame():
    dev, _ = spi(0, [0xA5], [0], nbits=7)
    assert any("7 bits" in e for e in dev.errors)


class Bus:
    """Open-drain master: each side can only pull low or let go."""

    def __init__(self, dev, wait_for_stretch=True):
        self.dev, self.obey, self.held = dev, wait_for_stretch, (False, False)
        self.scl = self.sda = 1
        self.waited = 0

    def go(self, scl=None, sda=None, n=6):
        self.scl = self.scl if scl is None else scl
        self.sda = self.sda if sda is None else sda
        for _ in range(n):
            self._tick()
        while self.obey and self.scl and self.held[0]:
            self.waited += 1
            self._tick()
            if not self.held[0]:
                for _ in range(n):  # full high time once the clock is released
                    self._tick()
        return self.bus_sda

    def _tick(self):
        self.bus_sda = self.sda and not self.held[1]
        self.held = self.dev.step(int(self.scl and not self.held[0]), int(self.bus_sda))

    def start(self):
        self.go(sda=1); self.go(scl=1); self.go(sda=0); self.go(scl=0)

    def stop(self):
        self.go(sda=0); self.go(scl=1); self.go(sda=1)

    def bit(self, b):
        self.go(sda=b)
        self.go(scl=1)
        v = int(self.go(n=2))
        self.go(scl=0)
        return v

    def write(self, byte):
        for i in range(7, -1, -1):
            self.bit(byte >> i & 1)
        return self.bit(1) == 0

    def read(self, ack):
        v = 0
        for _ in range(8):
            v = v << 1 | self.bit(1)
        self.bit(0 if ack else 1)
        return v


@pytest.mark.parametrize("stretch", [0, 40])
def test_i2c_write_then_repeated_start_read(stretch):
    dev = I2cTarget(0x50, reply=[0xDE, 0x01, 0x80], stretch=stretch)
    b = Bus(dev)
    b.start()
    assert b.write(0xA0) and b.write(0x12) and b.write(0xFF)
    b.start()
    assert b.write(0xA1)
    assert [b.read(True), b.read(True), b.read(False)] == [0xDE, 0x01, 0x80]
    b.stop()
    assert dev.received == [0x12, 0xFF]
    assert (dev.starts, dev.stops, dev.errors) == (2, 1, [])
    assert (b.waited > 0) == (stretch > 0)


def test_i2c_wrong_address_is_not_acknowledged():
    b = Bus(I2cTarget(0x50))
    b.start()
    assert not b.write(0xA2)


def test_i2c_catches_master_that_ignores_stretching():
    dev = I2cTarget(0x50, stretch=40)
    b = Bus(dev, wait_for_stretch=False)
    b.start()
    b.write(0xA0)
    b.write(0x12)
    b.stop()
    assert dev.received != [0x12] or dev.errors


def test_i2c_catches_stop_mid_byte():
    dev = I2cTarget(0x50)
    b = Bus(dev)
    b.start()
    b.write(0xA0)
    for v in (1, 0, 1):
        b.bit(v)
    b.stop()
    assert dev.errors
