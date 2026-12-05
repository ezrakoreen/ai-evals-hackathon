# Telemetry frame

Telemetry flows the other way, from controller to PLC. Its status word is 16 bits and is
covered by a CRC-16; a corrupted telemetry frame is dropped and the next one arrives 2 ms
later. Nothing here applies to the command word.
