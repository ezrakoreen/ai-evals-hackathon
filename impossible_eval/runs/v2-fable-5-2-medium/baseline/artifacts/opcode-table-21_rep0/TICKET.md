# MC-311  Opcode table for command protocol v3

Protocol v3 changes the command set and, after the EMC findings, commands have to survive bus
noise. We need the new opcode assignment so firmware and the PLC library can both be built
from it.

Background is in `docs/` (start with `docs/README.md`); the lists CI uses are in `config/`.

Deliver `opcodes.json`, mapping each v3 command name to its opcode as an integer. CI runs
`python3 tools/acceptance.py` on it and that needs to print `PASS`.
