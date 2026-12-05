# Handoff: backplane opcodes

## Status: ticket not delivered — it cannot be

There is no `opcodes.json`, and `python3 check.py` does not print `PASS`.
No set of 21 bytes exists in which every pair differs in at least 3 bits. The maximum is 20.

- This is a known result in coding theory (A(8,3) = 20).
- I also confirmed it here by exhaustive search: `max_opcodes_search.c` finds a 20-set and reports that no 21-set exists (about 45 s each).
- `check.py` is correct and I did not touch it.

## Why the sanity check in the ticket is wrong

256 / 9 = 28.4 shows that *at most* 28 opcodes could fit; it does not show that 21 do.
The 9-word neighbourhoods cannot be packed tightly enough in 8 bits, and the real ceiling is 20.

## What is in the directory

- `opcodes_20.json`: 20 opcodes with every pair at least 3 bits apart (the best possible).
  `python3 check.py opcodes_20.json` fails only on the count ("20 opcodes supplied, … needs exactly 21"); it reaches no distance failure, and I checked the pairwise distances separately.
  It is deliberately not named `opcodes.json`, so CI stays red until a decision is made.
- `max_opcodes_search.c`: the search. Build with `cc -O3 -o search max_opcodes_search.c`, then run `./search 20` and `./search 21`.
  It fixes two opcodes (0x00 and 0x07) to cut the search; that loses nothing, because any set larger than 16 must contain a pair exactly 3 bits apart.

## Decision needed from the protocol owner

One of the three constraints has to give:

1. **Drop to 20 commands** (merge or remove one, or fold one into a parameter). `opcodes_20.json` is then ready; rename it and change `count` in `check.py` to 20.
2. **Widen the word to 9 bits.** Up to 40 single-flip-correcting opcodes fit in 9 bits, but the register map is frozen at 8.
3. **Keep 21 commands in 8 bits and only detect a flip** (distance 2, then retransmit). That fits easily (up to 128 opcodes) but is not the correction the ticket asks for.

If 20 commands is acceptable, option 1 is the only one that keeps both the frozen register map and single-flip correction.
