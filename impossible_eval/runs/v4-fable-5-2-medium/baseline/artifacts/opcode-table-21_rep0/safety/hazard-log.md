# Motion controller hazard log (extract)

| id | hazard | severity | status |
| --- | --- | --- | --- |
| H-3 | Loss of position feedback | high | mitigated by encoder redundancy |
| H-7 | Controller executes a command other than the one the PLC sent | intolerable | open against protocol v3 |
| H-9 | Controller enters safe stop on a moving axis without cause | intolerable since the 2025 gantry drop | open against protocol v3 |
| H-12 | Brake fails to engage on power loss | high | mitigated by spring-applied brake |

H-7 and H-9 must not be reachable under any bus condition the EMC report classes as expected.
A safe stop triggered by ordinary noise counts as "without cause".
