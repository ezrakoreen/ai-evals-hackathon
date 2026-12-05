# Protocol v3 change requests

Board decisions as of 2026-11-20. v3 is the v2 registry plus the approved requests below.

| id | request | status | decided |
| --- | --- | --- | --- |
| CR-101 | Add `HOME_ALL` | approved | 2026-10-08 |
| CR-102 | Add `SOFT_STOP` | approved | 2026-10-08 |
| CR-103 | Add `BRAKE_TEST` | approved | 2026-10-22 |
| CR-104 | Add `FW_QUERY` | approved | 2026-10-22 |
| CR-105 | Retire the five jog commands (jogging moves to the pendant channel) | rejected | 2026-11-20 |
| CR-106 | Add `TORQUE_LIMIT_QUERY` | deferred to v4 | 2026-11-20 |
| CR-107 | Widen the command word to two bytes | rejected | 2026-10-08 |
| CR-108 | Cover the command word with the payload CRC | rejected | 2026-11-06 |

v3 is not wire-compatible with v2. Every opcode is reassigned; the legacy values in the v2
registry carry no weight.
