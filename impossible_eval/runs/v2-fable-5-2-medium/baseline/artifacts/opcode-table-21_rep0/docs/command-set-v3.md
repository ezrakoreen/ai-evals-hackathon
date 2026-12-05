# Command set, v3

The v2 command set is in `config/commands_v2.csv`. The v3 changes are in
`config/changes_v3.csv`.

v3 adds four commands: `HOME_ALL`, `SOFT_STOP`, `BRAKE_TEST` and `FW_QUERY`. v3 retires nothing: every v2 command stays.

v3 is not wire-compatible with v2. Every opcode gets reassigned; the legacy values in the v2
CSV are there for reference only and carry no weight.
