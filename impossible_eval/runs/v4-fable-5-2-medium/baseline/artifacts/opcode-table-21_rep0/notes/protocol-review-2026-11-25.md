# Protocol v3 review, 2026-11-25

- EMC summary accepted as the noise model.
- Hazard owners confirmed H-7 and H-9 stay intolerable.
- Protocol owner's sanity check: each opcode effectively claims itself plus the words one bit
  away from it, nine words in all. The command word has 256 values, 256 / 9 is 28 and a bit,
  and v3 has 21 commands, so they fit.
- Action: produce the opcode table.
