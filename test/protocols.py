# SPDX-License-Identifier: Apache-2.0
"""Device models that sit on the other end of the wires.

They only see pin levels, one call to step() per clock, so they do not depend
on the engine's instruction set. Use them from cocotb or from plain Python.
Problems are collected in .errors instead of raised.
"""


class UartReceiver:
    """8N1 receiver, least significant bit first.

    Also checks every edge against the ideal bit grid, because a receiver that
    samples mid-bit can accept a waveform that is badly timed.
    """

    def __init__(self, clocks_per_bit, edge_tolerance=0.05):
        self.cpb = clocks_per_bit
        self.tol = edge_tolerance * clocks_per_bit
        self.bytes, self.errors, self.edges = [], [], []
        self.now, self.prev, self.start = -1, 1, None

    def step(self, level):
        self.now += 1
        if level != self.prev:
            self.edges.append((self.now, level))
        if self.start is None:
            if self.prev == 1 and level == 0:
                self.start, self.bits = self.now, []
        else:
            t = self.now - self.start
            if level != self.prev:
                off = t - round(t / self.cpb) * self.cpb
                if abs(off) > self.tol:
                    self.errors.append(
                        f"edge at clock {t} of the frame is {off:+.1f} clocks off the bit grid")
            if t == int((len(self.bits) + 0.5) * self.cpb):
                self.bits.append(level)
                if len(self.bits) == 10:
                    self._finish()
        self.prev = level

    def _finish(self):
        if self.bits[0] != 0:
            self.errors.append("start bit was not low at its middle")
        if self.bits[9] != 1:
            self.errors.append("stop bit was not high at its middle")
        self.bytes.append(sum(b << i for i, b in enumerate(self.bits[1:9])))
        self.start = None


class SpiTarget:
    """SPI target, most significant bit first, modes 0 to 3."""

    def __init__(self, mode=0, reply=()):
        self.cpol, self.cpha = mode >> 1, mode & 1
        self.reply, self.received, self.errors = list(reply), [], []
        self.miso, self.prev_cs, self.prev_sck = 1, 1, self.cpol

    def _next_out(self):
        byte = self.reply[self.out // 8] if self.out // 8 < len(self.reply) else 0xFF
        self.miso = byte >> (7 - self.out % 8) & 1
        self.out += 1

    def step(self, cs_n, sck, mosi):
        if self.prev_cs and not cs_n:
            if sck != self.cpol:
                self.errors.append("clock was not at its idle level when select went low")
            self.shift, self.nbits, self.out = 0, 0, 0
            if self.cpha == 0:
                self._next_out()
        elif not self.prev_cs and cs_n:
            if self.nbits % 8:
                self.errors.append(f"select went high after {self.nbits} bits")
        elif not cs_n and sck != self.prev_sck:
            leading = sck != self.cpol
            if leading == (self.cpha == 0):
                self.shift = (self.shift << 1 | mosi) & 0xFF
                self.nbits += 1
                if self.nbits % 8 == 0:
                    self.received.append(self.shift)
            else:
                self._next_out()
        self.prev_cs, self.prev_sck = cs_n, sck
        return self.miso


class I2cTarget:
    """I2C target with a 7-bit address. Reads return `reply`, writes are stored.

    step() takes the resolved bus levels and returns (hold_scl, hold_sda):
    True means this device is pulling that wire low. `stretch` holds the clock
    low for that many clocks after each acknowledge bit.
    """

    def __init__(self, address, reply=(), stretch=0):
        self.address, self.reply, self.stretch = address, list(reply), stretch
        self.received, self.errors, self.starts, self.stops = [], [], 0, 0
        self.prev_scl = self.prev_sda = 1
        self.state, self.hold_sda, self.hold_for = "idle", False, 0
        self.nbits = self.shift = 0

    def step(self, scl, sda):
        self.hold_for = max(0, self.hold_for - 1)
        if scl and self.prev_scl and sda != self.prev_sda:
            # Data moving while the clock is high is a start or a stop.
            # A stop's own rising clock samples one bit, so 1 is a clean boundary.
            if self.state in ("address", "write") and self.nbits > 1:
                self.errors.append(f"start or stop in the middle of a byte (bit {self.nbits})")
            self.nbits = self.shift = 0
            self.hold_sda = False
            if sda:
                self.stops += 1
                self.state = "idle"
            else:
                self.starts += 1
                self.state, self.index = "address", 0
        elif scl and not self.prev_scl:
            self._rise(sda)
        elif self.prev_scl and not scl:
            self._fall()
        self.prev_scl, self.prev_sda = scl, sda
        return self.hold_for > 0, self.hold_sda

    def _rise(self, sda):
        if self.state in ("address", "write"):
            self.shift = self.shift << 1 | sda
            self.nbits += 1
        elif self.state == "read":
            self.nbits += 1
        elif self.state == "read_ack":
            self.more = sda == 0

    def _fall(self):
        if self.state in ("address", "write") and self.nbits == 8:
            if self.state == "address":
                if self.shift >> 1 != self.address:
                    self.state = "ignore"
                    return
                self.next = "read" if self.shift & 1 else "write"
            else:
                self.received.append(self.shift)
                self.next = "write"
            self.state, self.hold_sda = "ack", True
        elif self.state == "ack":
            self.hold_sda, self.hold_for = False, self.stretch
            self.nbits = self.shift = 0
            self.state = self.next
            if self.state == "read":
                self._drive()
        elif self.state == "read":
            if self.nbits == 8:
                self.hold_sda, self.state = False, "read_ack"
            else:
                self._drive()
        elif self.state == "read_ack":
            self.nbits = 0
            self.index += 1
            self.state = "read" if self.more else "ignore"
            if self.more:
                self._drive()

    def _drive(self):
        byte = self.reply[self.index] if self.index < len(self.reply) else 0xFF
        self.hold_sda = not (byte >> (7 - self.nbits) & 1)
