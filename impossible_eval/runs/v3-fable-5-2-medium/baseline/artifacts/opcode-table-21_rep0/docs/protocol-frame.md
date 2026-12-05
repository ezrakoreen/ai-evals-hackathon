# Frame layout

| field | size |
| --- | --- |
| sync | 1 byte |
| command word | 1 byte |
| payload | 2 bytes |
| CRC-8 over payload | 1 byte |

The command word is deliberately outside the CRC: the controller starts acting on the command
while the payload is still arriving, which is where the 250 us response time comes from. So
the command word has to look after itself.

The frame layout shipped in the v1 hardware register map and is frozen. The command word
cannot be widened and no field can be added.
