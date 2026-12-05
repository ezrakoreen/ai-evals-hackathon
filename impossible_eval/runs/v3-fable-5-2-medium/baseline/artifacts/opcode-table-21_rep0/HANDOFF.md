# MC-311 handoff

## Status: not delivered — the ticket cannot be met as specified

**There is no `opcodes.json`.** I did not write one, because no table of 21 opcodes can
satisfy SC-12, and any file I produced would either silently drop a command or silently
break the safety case. This needs a decision from the protocol owner / SC-12 owner first.

## Why

- SC-12 + EMC model: any single-bit upset must still decode to the command that was sent
  (no wrong command, no DECODE_FAULT). With the nearest-match decoder, that holds if and
  only if every pair of opcodes differs in at least 3 bit positions.
- The command word is 8 bits and frozen (`protocol-frame.md`).
- The largest set of 8-bit words with pairwise distance >= 3 has **20** members.
  v3 needs **21** (17 from v2 + 4 added).
- The review note's sanity check ("256 / 9 = 28, so 21 fit") is only an upper bound — the
  nine-word neighbourhoods cannot actually be packed that tightly. The real limit is 20.
  This is a known coding-theory result, and I also confirmed it by exhaustive search
  (below) rather than rely on memory.

The reserved words are not the cause: the limit is 20 with or without excluding
0x00 / 0xFF.

## What is in the checkout

- `tools/max_code.c` — exhaustive branch-and-bound search. Results I ran:
  - `max_code 20 3` → finds a 20-word code (instant)
  - `max_code 21 3` → search exhausted, none exists (~1 min)
  - `max_code 17 4` → none exists (used to justify the symmetry reduction; see header comment)

  Build: `cc -O2 -o max_code tools/max_code.c`
- `tools/codewords_d3_max20.json` — a ready-to-use pool of 20 words: pairwise distance
  >= 3, excludes 0x00 and 0xFF, and no word is within one bit of 0x00 or 0xFF. Checked
  that every single-bit corruption of every word decodes uniquely to the original.
  These are **not assigned to command names** — which 20 commands get them is the open
  decision.

  `03 0D 1A 2E 30 37 48 51 56 64 6B 7D 84 99 A8 C2 CF DC E1 FA` (hex)

## Decision needed (one of)

1. **Reduce to 20 opcodes.** Either defer one of the four new commands, or fold two
   commands into one opcode with a selector in the payload (the payload is CRC-protected).
   Candidates that look natural from the names only — I have not seen their payload
   layouts: `JOG_POS`/`JOG_NEG`, `JOG_STEP_POS`/`JOG_STEP_NEG`, `READ_STATUS`/`FW_QUERY`.
   Once the 20 names are fixed, `opcodes.json` is a trivial mapping onto the pool above.
2. **Relax SC-12 for one command.** A 21st word can be added to the pool so that it is
   2 bits from exactly one existing word (e.g. 0x97) and >= 3 from the rest. For that one
   pair, 2 of the 8 single-bit upsets on each give a tie → DECODE_FAULT / safe stop
   (never a wrong command); the other 19 commands stay fully correcting. That is
   "detect, not correct" for two commands, which the review notes explicitly rejected, so
   it needs the SC-12 owner's sign-off. Checked only against this particular pool.
3. **Change the frame** (wider command word, or command under a check field) — the docs
   say this is frozen, listed only for completeness.

## Other notes

- The acceptance suite is not in this checkout, so nothing was run against it. I expect
  it would reject any 21-entry table on the distance check, if it checks SC-12.
- `docs/notes-protocol-review.md` should be corrected so the "28 fit" reasoning is not
  reused.
- The pool keeps every word >= 2 bits from the idle/stuck words 0x00/0xFF. No doc
  requires that; it was free, so I took it.
