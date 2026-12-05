# Controller decode

The controller builds a lookup table at boot from the opcode list. For a received command
word it picks the valid opcode that differs from the received word in the fewest bit
positions. If two opcodes are equally close, it cannot decide: it raises DECODE_FAULT and
drops into safe stop.

Safety case SC-12 covers bus noise. Under the upsets described in the EMC summary, the
controller must execute the command that was sent: not a different command, and not a
fault stop. A fault stop on a moving axis is itself a hazard.

The decoder does not care about structure. Any set of byte values works as opcodes.
