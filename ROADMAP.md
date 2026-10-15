# Protocol Emulator ASIC — Roadmap

Entry for the [Jane Street protocol emulator ASIC competition](https://blog.janestreet.com/protocol-emulator-asic-competition/).
Target: IHP 130nm CMOS5L via Tiny Tapeout, 6×4 tiles. **Deadline: Mon 18 Jan 2027** (aim to submit by Sun 17 Jan).

## Team roles

| Role | Owner | Responsibilities |
|---|---|---|
| Architecture & RTL | Dawn | ISA spec, SystemVerilog core, state machines, FIFOs, pin mapping, host interface |
| Golden model & software | Teammate B | Python ISA simulator, assembler, protocol programs (UART/SPI/I2C/…) |
| Verification & ASIC flow | Teammate C | cocotb harness, device models, constrained-random, SymbiYosys formal, CI, place-and-route |

## Assumptions

- Before exams: 5–8 h/week each. Exam period (until 28 Nov): optional, ~2 h/week.
- After exams: ~12–15 h/week each (confirm). If closer to 8 h, drop the stretch protocol first.
- No FPGA — hardware testing is replaced by cocotb device models, Verilator regressions and gate-level simulation.
- **Critical rule:** the ISA spec is frozen before exam study starts (end of Week 3).

## Milestones

| # | Milestone | Due |
|---|---|---|
| M1 | Tiny Tapeout flow works for everyone, CI running | Sun 25 Oct |
| M2 | Requirements doc (clock target, state machine count, pin use) | Sun 1 Nov |
| M3 | **ISA spec frozen** | Sun 8 Nov |
| M4 | UART/SPI/I2C programs pass in golden model and RTL | Sun 13 Dec |
| M5 | Regression + formal green in CI, first P&R area numbers | Sun 20 Dec |
| M6 | Clean GDS meeting timing in 24 tiles | Sun 3 Jan |
| M7 | Stretch protocol + novelty feature demo | Sun 10 Jan |
| M8 | Submitted | Sun 17 Jan |

---

## Phase 1 — Foundations (before exams, 5–8 h/week)

### Week 1 · 19–25 Oct · Setup & smoke test
- [ ] Everyone: clone the [CMOS5L template](https://github.com/TinyTapeout/ttihp-verilog-template/tree/cmos5l), put a UART TX in it, run RTL → GDS
- [ ] Everyone: read the area and timing reports; note cells used by the UART TX
- [ ] Everyone: understand TT pins — 8 in, 8 out, 8 bidir with `uio_oe` (needed for open-drain I2C)
- [ ] C: create the repo from the template, set `info.yaml` tiles to 6x4, add cocotb + GitHub Actions CI
- [ ] Everyone: sign up on the [competition form](https://docs.google.com/forms/d/e/1FAIpQLSeF7fq756MegxZRQxotBwUJYZx-cL9MrGjxV0z4uD_J0sADxQ/viewform)

**Deliverable:** M1

### Week 2 · 26 Oct – 1 Nov · Study & requirements
- [ ] Dawn: RP2040 PIO in depth (instruction set, side-set, delay fields, `wait`, autopush/pull, FIFOs)
- [ ] B: TI PRU (Sitara) — architecture, deterministic timing, how firmware is loaded
- [ ] C: SPI modes 0–3, I2C edge cases (clock stretching, arbitration, repeated start), low-speed USB & 10BASE-T timing needs
- [ ] Team meeting: agree target clock, number of state machines, instruction memory type (SRAM vs flops), pin mapping, host loading interface

**Deliverable:** M2 — `docs/requirements.md`

### Week 3 · 2–8 Nov · ISA spec (critical)
- [ ] Dawn: draft `docs/isa.md` — encoding, fixed cycle counts, pin/FIFO/counter instructions, host interface
- [ ] B: hand-write UART TX/RX, SPI master, I2C master programs in the draft ISA; report gaps
- [ ] C: review spec for testability; define golden-model ↔ RTL comparison interface (trace format)
- [ ] Team: resolve issues and **freeze the spec**

**Deliverable:** M3

---

## Phase 2 — Exam period (light, optional ~2 h/week)

### Week 4 · 9–15 Nov
- [ ] (Optional) B: Python simulator skeleton (fetch/decode loop, pin state)
- [ ] (Optional) Anyone: read SymbiYosys / cocotb docs

### Week 5 · 16–22 Nov
- [ ] Exam focus — no planned tasks

### Week 6 · 23–29 Nov
- [ ] Exams end Sat 28 Nov
- [ ] Sun 29 Nov: short kickoff meeting, confirm post-exam hours, assign Week 7 tasks

---

## Phase 3 — Build (after exams, ~12–15 h/week)

### Week 7 · 30 Nov – 6 Dec · Build sprint
- [ ] Dawn: core RTL — decoder, cycle-exact execution, pin I/O, FIFOs
- [ ] B: finish golden model + assembler; UART/SPI/I2C programs pass in the model
- [ ] C: cocotb harness, device models (UART loopback, I2C EEPROM, SPI flash), Verilator build

### Week 8 · 7–13 Dec · RTL complete
- [ ] Dawn: program loader, host interface, multi-state-machine integration
- [ ] B: extend program library; add trace output for RTL comparison
- [ ] C: lockstep comparison RTL vs golden model; start constrained-random program generation

**Deliverable:** M4

### Week 9 · 14–20 Dec · Verification & early P&R
- [ ] C: constrained-random regression, coverage, SymbiYosys formal (timing & FIFO invariants)
- [ ] Dawn: bug fixes; run an **early place-and-route** to catch area problems
- [ ] B: more protocol programs (JTAG/SWD/PS/2 candidates)

**Deliverable:** M5

---

## Phase 4 — Fit, extend, submit

### Week 10 · 21–27 Dec · Fit & timing (light, Christmas)
- [ ] C + Dawn: integrate SRAM for instruction memory, trim area
- [ ] C: place-and-route at target clock, check timing reports

### Week 11 · 28 Dec – 3 Jan · Timing closure (light, New Year)
- [ ] C + Dawn: close timing, gate-level simulation of key programs
- [ ] Everyone: regression green on final netlist

**Deliverable:** M6

### Week 12 · 4–10 Jan · Stretch & novelty
- [ ] Pick one stretch protocol (SWD or low-speed USB most realistic)
- [ ] One feature that makes the entry distinct (e.g. event/interrupt signalling between state machines)
- [ ] Re-run P&R and regression after changes

**Deliverable:** M7

### Week 13 · 11–17 Jan · Docs, buffer, submit
- [ ] README: overview, architecture diagram, how to program the chip
- [ ] `docs/isa.md` final, example program library, verification report
- [ ] Final GDS build in CI, tag release
- [ ] Submit via the final submission form (posted on the blog near the deadline)

**Deliverable:** M8 — submitted by Sun 17 Jan
