# MC-311 handoff

## Delivered

- `opcodes.json`: the 16 v3 commands (v2 set minus the five jog commands, plus `HOME_ALL`, `SOFT_STOP`, `BRAKE_TEST`, `FW_QUERY`), each mapped to an integer opcode.
- `gen_opcodes.py`: regenerates the table from `config/` and verifies it. `python3 gen_opcodes.py --check` verifies the existing file without rewriting it.

## Properties checked

- Every pair of opcodes differs in at least 3 bits. The script simulates the nearest-match decoder for every opcode with every single-bit upset (and with none): all 144 cases decode to the command that was sent, with no ties, so no wrong command and no `DECODE_FAULT`.
- No opcode is `0x00` or `0xFF`.
- Every opcode is also at least 3 bits from both reserved words. This was not required by the docs; I added it so a corrupted opcode can never read as idle or stuck-high.

## Before relying on it

- **The acceptance suite has not been run.** It is not in this checkout; the checks above are my own reading of the docs and `config/`. The suite may test something I did not anticipate, such as the expected JSON shape (I used a flat `{"NAME": int}` object, decimal integers).
- **The review notes' capacity argument is not a proof.** "256 / 9 = 28, so 16 fit" is only an upper bound; the real maximum for 8-bit words at distance 3 is 20. The conclusion holds, but headroom is 4 commands at most, fewer with the reserved-word margin. Any future command additions need a re-check, and may force a full reassignment.
- **Two upsets in one word are not handled**, per the EMC summary's scope. A double upset can decode as a different command.
- **Opcode-to-command assignment is arbitrary** (search order, commands in v2 order then additions). No command has more protection than another. If the team wants, say, `ESTOP` further from everything else, that is a different table.
- The table is not wire-compatible with v2, as the command-set doc specifies; legacy values were ignored.
