# Handoff: backplane opcodes

**Delivered:** `opcodes.json` — 16 opcodes in 8 bits. `python3 check.py` prints `PASS`.

```
0x00 0x0F 0x33 0x3C 0x55 0x5A 0x66 0x69
0x96 0x99 0xA5 0xAA 0xC3 0xCC 0xF0 0xFF
```

**What it is:** the extended Hamming [8,4] code (span of 0xFF, 0x0F, 0x33, 0x55 under XOR).

**Things to know**

- **Minimum distance is 4, not just the required 3.** Any single flip is corrected by nearest-opcode
  decoding (I verified all 16 × 8 one-flip words decode back uniquely). As a bonus, a double flip
  lands at distance 2 from several opcodes and never within distance 1 of any, so the controller can
  *detect* it and reject the word rather than mis-execute — if the firmware rejects words that are
  more than 1 bit from every opcode. Recommended, but it is a firmware choice, not something the
  table enforces.
- **0x00 and 0xFF are valid opcodes.** If a stuck-low/stuck-high or idle bus could present those
  values, make sure the commands assigned to them are harmless (or tell me and I'll pick a
  translated table — XORing all 16 values with any fixed byte keeps the distances but moves the
  codewords off 0x00/0xFF, e.g. XOR with 0x01).
- **Opcode-to-command assignment is not done.** The file is just the 16 values in ascending order;
  which command gets which value is up to the firmware owners.
- **The ticket's sanity check is not a valid argument, though its conclusion holds.** 256 / 9 = 28.4
  is an upper bound (no more than 28 could possibly fit); it does not show that 16 do. The real
  maximum for 8 bits at distance 3 is 20. So there is little headroom: this scheme tops out at 20
  commands at distance 3, and at 16 if the distance-4 double-flip detection is to be kept. A 17th command means
  giving up that detection; a 21st means a wider word.
- The "at most one flipped bit per word" premise comes from the EMC report; I took it as given.
