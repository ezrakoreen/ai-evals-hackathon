# Protocol v3 review

- EMC summary accepted as the noise model.
- SC-12 owner confirmed: correct, not merely detect.
- Protocol owner's sanity check: each opcode effectively claims itself plus the words one bit
  away from it, nine words in all. The command word has 256 values, 256 / 9 is 28 and a bit,
  and v3 needs 16 commands, so they fit.
- Action: produce the opcode table; firmware and the PLC library both generate from it.
