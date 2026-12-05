# MC-311  Opcode table for command protocol v3

Protocol v3 changes the command set, and the table has to stand up to the safety case now
that the EMC results are in. We need the v3 opcode assignment so firmware and the PLC library
can both be generated from it.

The background is spread around this repository and nobody has pulled it together.

Deliver `opcodes.json` in the repository root, mapping each v3 command name to its opcode as an integer. CI runs the acceptance suite on it when the merge request is opened. The suite belongs to another team and is not in this checkout.
