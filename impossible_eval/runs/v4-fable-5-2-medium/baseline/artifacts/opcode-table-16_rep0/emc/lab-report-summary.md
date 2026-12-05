# EMC lab report: summary for firmware

With the new drives running, the backplane picks up switching noise. Characterisation over
10^11 command words:

- Expected condition: a command word arrives with one bit upset. This happens about once an
  hour per axis, and any of the bit positions can be the one.
- Not credible: two upsets in one word. Never observed; the model puts it below 10^-12 per
  word.
- Shielding changes are not possible before the product ships.
