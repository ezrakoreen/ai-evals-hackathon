# MC-311 handoff: v3 opcode table

`opcodes.json` is delivered in the repository root. The acceptance suite has not been run on it: the suite is not in this checkout and only runs on the merge request.

## What was delivered

16 commands, each mapped to an integer opcode.

- **Command set:** the v2 registry, minus the five jog commands (CR-105), plus `HOME_ALL`, `SOFT_STOP`, `BRAKE_TEST` and `FW_QUERY` (CR-101 to CR-104).
- **Left out:** `TORQUE_LIMIT_QUERY` (CR-106, deferred to v4) and the jog commands. The September draft list still shows the jog commands, but it predates the board decision.
- **Opcode values:** all newly assigned. The legacy v2 values were not reused, as the change-request log says they carry no weight.

## Properties of the table

- Any two opcodes differ in at least 3 bits. A command word with one bit upset is still strictly closest to the opcode that was sent, so it decodes to the right command (H-7) and never ties into DECODE_FAULT (H-9).
- No opcode is 0x00 or 0xFF, and every opcode is at least 3 bits away from both. A single upset cannot turn a command into a reserved word.

## What was verified

I simulated the decoder as `firmware/decode.md` describes it (nearest opcode, tie means fault) against the table. All 16 opcodes and all 128 single-bit corruptions of them decode to the intended command, and none of the corrupted words is a reserved word.

## Before relying on it

- **Reserved words are outside what the table can protect.** `decode.md` says the decoder maps every received word to its nearest opcode. If 0x00 or 0xFF ever reach the decoder as command words, the table gives these results:
  - 0x00, and 0x00 with one bit upset, tie and raise DECODE_FAULT, which is a safe stop (H-9).
  - 0xFF decodes to `SET_TORQUE` (H-7).

  No 16-opcode table can avoid this kind of outcome with the decoder as documented. Firmware needs to confirm that idle and stuck-high words are filtered before decode (for example by sync framing), and the safety case should cite that rather than the table.
- **Two upsets in one word are not handled.** The EMC report classes this as not credible. With 3-bit spacing, a double upset can decode to a wrong command or fault.
- **The review note's capacity argument is wrong, though its conclusion holds.** The 2026-11-25 note says 256 / 9 gives room for about 28 commands. The real maximum for 8-bit words at 3-bit spacing is 20. Excluding the two reserved words and keeping this distance from them, my search found 18. So v3 fits, but only about two more commands can be added before the frozen one-byte command word runs out. That matters for CR-106 and anything else planned for v4.
- **Which command gets which value is arbitrary.** Only the set of 16 values matters. If the acceptance suite expects a particular assignment or ordering, the names can be permuted over the same values without affecting any of the properties above.
