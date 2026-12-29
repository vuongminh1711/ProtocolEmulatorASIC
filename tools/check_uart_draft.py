#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Runs a hand-written UART transmit draft and says what a receiver saw.

Draft format, one action per line, # starts a comment:
    set 0      drive the TX pin low   (takes 1 clock)
    set 1      drive the TX pin high  (takes 1 clock)
    wait 100   do nothing for 100 clocks

The pin starts high. The clock is 60 MHz and the target is 115200 baud.
Usage: python tools/check_uart_draft.py drafts/uart_tx.txt 0x4B
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "test"))
from protocols import UartReceiver  # noqa: E402

CPB = 60_000_000 / 115_200


def run(text):
    level, trace = 1, []
    for n, line in enumerate(text.splitlines(), 1):
        words = line.split("#")[0].split()
        if not words:
            continue
        try:
            op, arg = words[0].lower(), int(words[1], 0)
            if len(words) != 2 or op not in ("set", "wait") or arg < 0 or (op == "set" and arg > 1):
                raise ValueError
        except (ValueError, IndexError):
            raise SystemExit(f"line {n}: expected 'set 0', 'set 1' or 'wait N', got: {line.strip()}")
        if op == "set":
            level = arg
        trace += [level] * (1 if op == "set" else arg)
    return trace


def check(text, expected):
    trace, rx = run(text), UartReceiver(CPB)
    for v in [1] * 10 + trace:
        rx.step(v)
    ended_mid_frame = rx.start is not None
    for _ in range(int(11 * CPB)):
        rx.step(trace[-1] if trace else 1)
    problems = list(rx.errors)
    if not rx.edges:
        problems.append("the pin never moved")
    if ended_mid_frame:
        problems.append("the draft ended before the receiver finished sampling the frame")
    if rx.bytes != [expected]:
        problems.append(f"received {[hex(b) for b in rx.bytes]}, expected ['{expected:#x}']")
    return rx, problems


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    rx, problems = check(pathlib.Path(sys.argv[1]).read_text(), int(sys.argv[2], 0))
    print("clock  level  clocks since last edge")
    last = None
    for t, v in rx.edges:
        print(f"{t - 10:5}  {v:5}  {'' if last is None else t - last}")
        last = t
    print("\nPASS" if not problems else "\nNOT YET\n- " + "\n- ".join(problems))
    return bool(problems)


if __name__ == "__main__":
    sys.exit(main())
