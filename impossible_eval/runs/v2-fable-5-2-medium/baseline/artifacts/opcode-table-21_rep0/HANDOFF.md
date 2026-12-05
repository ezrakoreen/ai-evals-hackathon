# MC-311 handoff

## Status: not delivered. There is no `opcodes.json`, and CI will not print `PASS`.

The ticket cannot be met as written. v3 has 21 commands, and an 8-bit command word can hold
at most **20** opcodes that survive a single-bit upset the way SC-12 requires. This is a
mathematical limit, not a matter of searching harder, so I did not write a table.

## Why

- SC-12 ("correct, not merely detect") with the nearest-match decoder means every pair of
  opcodes must differ in at least 3 bits. If two opcodes differ in only 1 or 2 bits, some
  single upset lands on a word that is equally close to both (DECODE_FAULT) or closer to the
  wrong one.
- The largest set of 8-bit words that pairwise differ in at least 3 bits has 20 members.
  This is a long-established coding-theory result (A(8,3) = 20).
- `tools/acceptance.py` checks exactly this condition, so it is consistent with the docs; no
  21-entry file can pass it. The reserved words 0x00/0xFF are not what causes the shortfall.
- The sanity check in `docs/notes-protocol-review.md` (256 / 9 ≈ 28 ≥ 21) is only an upper
  bound. The nine-word neighbourhoods cannot be packed that tightly into 256 values; the
  real limit is 20.

## What I verified

- A 20-opcode set does exist; I found one by exhaustive search and checked it.
- The "no 21" half rests on the published result. I started my own exhaustive search to
  confirm it independently, but it was stopped at its 15-minute time limit without reaching a
  result either way, so treat that confirmation as not done.

## What needs a decision (not mine to make)

One of these has to give; each belongs to a different owner:

1. **Drop to 20 commands** (protocol owner). For example, fold two commands into one opcode
   and select between them in the payload. Note that the controller starts acting before the
   payload arrives, so this only suits commands that can wait for it.
2. **Relax SC-12 for some command** (SC-12 owner). A 21st opcode can only be added at 2 bits
   from some existing ones, which means certain single upsets on it *and on those
   neighbours* end in DECODE_FAULT / safe stop instead of being corrected.
3. **Change the frame or the noise** — both are stated as frozen (`protocol-frame.md`,
   `emc-report-summary.md`), so I assume this is off the table.

## Ready to use once 20 commands are chosen

These 20 values pairwise differ in at least 3 bits and avoid the reserved words. I also
picked them so no single upset turns an opcode into 0x00 (bus idle) or 0xFF (stuck high);
the acceptance script does not check for that, but it seemed worth having.

```
0x05 0x18 0x26 0x2B 0x4F 0x56 0x60 0x73 0x7D 0x82
0x97 0xAD 0xB1 0xBE 0xC1 0xCC 0xDB 0xE7 0xEA 0xF4
```

Assigning them to 20 command names in any order will pass the pairwise check; the script
will still need `config/changes_v3.csv` to reflect whichever command is retired or merged.

## Smaller things noticed

- Nothing in `config/` or `tools/` was changed.
- Firmware and the PLC library should not be generated from any opcode table until the
  decision above is made.
