# Station software: procedure file

The station loads `procedure.json` and walks the operator through it. The file is a decision
tree. A probe step looks like

    {"left": ["A1", "B2"], "right": ["C1", "C3"], "L": <next>, "E": <next>, "R": <next>}

where `left` and `right` are the bays to put in each clamp, and `L`, `E`, `R` say what to do
for each probe result. `<next>` is another probe step, a verdict such as

    {"unit": "B2", "fault": "high"}

(`"high"` or `"low"`), or `null` for a result that cannot occur. The station refuses a
procedure that can run out of allocation before it reaches a verdict.
