# Command decode

At boot the controller builds a lookup from the opcode table. For each received command word
it selects the valid opcode that differs from the word in the fewest bit positions and
executes that command. A word that matches an opcode exactly is simply that command.

If two opcodes are equally close to the received word, the decoder cannot choose. It raises
DECODE_FAULT, and DECODE_FAULT drops the axis into safe stop.

The decoder has no notion of structure in the table. Any set of byte values will do.
