# EMC lab report: summary for firmware

With the new drives running, the backplane picks up enough switching noise to corrupt command
words. Characterisation over 10^11 words:

- A word arrives with at most one bit upset. Any of the bit positions can be the one.
- Two upsets in one word were never observed; the model puts them below 10^-12 per word. They
  are out of scope.
- Shielding changes are not possible before the product ships.
