# ProtocolEmulatorASIC

Entry in progress for the [Jane Street protocol emulator ASIC competition](https://blog.janestreet.com/protocol-emulator-asic-competition/).
Deadline: January 18, 2027, 11:59pm AoE.

**Status:** build setup and test models only. `src/project.v` is a placeholder counter; there is no engine yet.

Team plan: [ROADMAP.md](ROADMAP.md). Meeting notes: [MoM.md](MoM.md).

| Path | What it is |
| --- | --- |
| `drafts/uart_tx.txt` | Hand-written UART transmit draft |
| `tools/check_uart_draft.py` | Runs a draft and reports what a receiver saw |
| `test/protocols.py` | UART, SPI and I2C device models |
| `test/check_protocols.py` | Tests of those models (contains working waveforms) |
| `test/test.py` | cocotb test of the chip |

```sh
pip install -r test/requirements.txt          # also needs Icarus Verilog
python tools/check_uart_draft.py drafts/uart_tx.txt 0x4B
cd test && make && python -m pytest check_protocols.py
```



## Licence

`LICENSE` is Apache 2.0, as shipped with the Tiny Tapeout template. The team can choose another open-source licence for its own design files.

## Shared doc

[Team working doc](https://docs.google.com/document/d/18Cwtq78jYpD6vosxAEn7aLrb_8mLdl5NIul8RsC69nk/edit)
