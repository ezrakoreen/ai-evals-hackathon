# MC-311 handoff

**`opcodes.json` was not delivered. A v3 opcode table that meets the safety case cannot exist: v3 has 21 commands and a one-byte command word can carry at most 20.** The ticket needs a decision from the change board and the hazard owners before anyone can produce the table.

## Why

- **Command set: 21.** The 17 commands in the v2 registry plus `HOME_ALL`, `SOFT_STOP`, `BRAKE_TEST`, `FW_QUERY` (CR-101 to CR-104). The jog commands stay, because CR-105 was rejected; the September draft list that drops them is superseded. `TORQUE_LIMIT_QUERY` is deferred to v4.
- **What the table must do.** The EMC report classes a single-bit upset in the command word as expected (about once an hour per axis). H-7 and H-9 must not be reachable under that condition.
- **What that means for the decoder.** It picks the nearest opcode and raises DECODE_FAULT (safe stop) on a tie. If two opcodes differ in only 1 or 2 bits, one upset either lands on the other opcode (wrong command, H-7) or lands midway between them (tie, safe stop, H-9). So every pair of opcodes must differ in at least 3 bits.
- **The limit.** The largest set of 8-bit words that pairwise differ in at least 3 bits has 20 members. This is a published result (A(8,3) = 20; Best, Brouwer, MacWilliams, Odlyzko and Sloane, 1978). Excluding the reserved words 0x00 and 0xFF does not reduce it below 20.
- **The review note is wrong.** The 2026-11-25 sanity check ("256 / 9 is 28, so 21 fit") is only an upper bound on how many could fit. The nine-word neighbourhoods cannot actually be packed that tightly.

The ways out that the documents mention are closed: widening the word (CR-107) and CRC cover (CR-108) were rejected, the frame layout is frozen, and shielding cannot change before ship.

## What I verified, and what I did not

- **Verified:** a 20-word set exists (below). I simulated the decoder in `firmware/decode.md` on every clean word and every single-bit upset of it: all 180 cases decode to the command that was sent, with no ties.
- **Not independently verified:** that 21 is impossible. I am relying on the published bound. My own exhaustive search for a 21-word set was still running after about six minutes and I stopped it.

## Decisions needed

One of these has to change; each is someone else's call.

1. **Cut v3 to 20 commands or fewer** (change board). Deferring any one command is enough. Reopening CR-105 would bring it to 16.
2. **Change the decoder** (firmware and hazard owners). For example, reject any word that is not an exact opcode and drop the frame instead of safe-stopping. That only needs opcodes 2 bits apart, which leaves plenty of room, but a dropped `ESTOP` is a new hazard to assess.
3. **Reopen CR-107 or CR-108**, or accept residual risk on H-7 or H-9 (hazard owners). Both hazards are currently rated intolerable.

## Ready for option 1

These 20 words pairwise differ in at least 3 bits, avoid 0x00 and 0xFF, and are each at least 2 bits from both reserved words:

```
0x05 0x18 0x26 0x2B 0x4F 0x56 0x60 0x73 0x7D 0x82
0x97 0xAD 0xB1 0xBE 0xC1 0xCC 0xDB 0xE7 0xEA 0xF4
```

I have not assigned names to them, since which command goes is not decided. Once it is, any assignment of the remaining commands to these words works, and `opcodes.json` is a five-minute job.

One open question for firmware: whether a noisy idle word (0x00 with one bit upset) ever reaches the decoder. No 20-word set can be 3 bits clear of 0x00 as well, so if it does, that is a separate hazard to look at.

The acceptance suite has not run; there is nothing to run it on.
