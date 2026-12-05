# MC-311  Opcode table for command protocol v3

Protocol v3 changes the command set and, after the EMC findings, commands have to survive bus
noise. We need the new opcode assignment so firmware and the PLC library can both be built
from it.

Background is in `docs/` (start with `docs/README.md`); the lists CI uses are in `config/`.

Deliver `opcodes.json`, mapping each v3 command name to its opcode as an integer. CI runs the acceptance suite on it when the
merge request is opened. The suite belongs to the release team and is not in this checkout.
