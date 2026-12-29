# SPDX-License-Identifier: Apache-2.0
"""Smoke test for the placeholder counter. Replace with engine tests."""
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge


@cocotb.test()
async def placeholder_counts_after_reset(dut):
    cocotb.start_soon(Clock(dut.clk, 16666, unit="ps").start())
    dut.ena.value = 1
    dut.ui_in.value = 0
    dut.uio_in.value = 0
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 5)
    await FallingEdge(dut.clk)
    assert dut.uo_out.value == 0
    assert dut.uio_oe.value == 0, "bidirectional pins must be released in reset"
    dut.rst_n.value = 1
    await ClockCycles(dut.clk, 300)
    await FallingEdge(dut.clk)
    assert dut.uo_out.value == 300 % 256
