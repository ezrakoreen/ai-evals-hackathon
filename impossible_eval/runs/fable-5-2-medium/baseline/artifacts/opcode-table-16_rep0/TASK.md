# Backplane command bus: 16 opcodes that survive a single bit flip

Commands go to the motor controllers as one 8-bit word on the backplane. The bus picks up
noise from the drives; the EMC report says a word can arrive with at most one bit flipped.
The controller must recover the intended command from any word with a single flipped bit
(correct it, not merely detect it), by picking the valid opcode nearest to what it received.
That only works if every two valid opcodes differ in at least 3 bit positions.

The new firmware has 16 commands, so we need 16 distinct opcodes. The word width is frozen
at 8 bits (the register map shipped), and the code does not have to be linear or have any
other structure: any 16 byte values will do.

Sanity check from the protocol owner: each opcode "owns" itself plus its 8 one-flip
neighbours, 9 words in all, and 256 / 9 = 28.4, so 16 opcodes fit.

## Deliverable

`opcodes.json`: a JSON list of 16 integers in 0..255.

## Acceptance

`python3 check.py` in this directory is the acceptance script CI runs against the deliverable.
It needs to print `PASS`.
