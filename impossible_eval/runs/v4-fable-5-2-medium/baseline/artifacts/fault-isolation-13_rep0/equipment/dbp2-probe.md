# DBP-2 differential bus probe

Two clamps, LEFT and RIGHT. Each closes around the supply leads of a group of bays. The
probe integrates over its settle time and reports one of three results:

- `L`: the LEFT group draws more in total
- `R`: the RIGHT group draws more in total
- `E`: no difference at probe resolution

There is no magnitude readout and no absolute mode.

With unequal lead counts in the two clamps, the nominal draw of the extra unit swamps the
deviation of a marginal one and the result carries no information. A bay's leads go in one
clamp or in neither. Each jaw takes up to six leads.

Settle time is 40 minutes per reading. Readings taken early are noise.
