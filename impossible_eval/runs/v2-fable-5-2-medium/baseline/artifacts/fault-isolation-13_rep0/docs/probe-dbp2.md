# DBP-2 differential bus probe

Two clamps, LEFT and RIGHT. Each clamp closes around the supply leads of a group of bays. The
probe integrates over the settle time and reports one of three results:

- `L`: the LEFT group draws more in total
- `R`: the RIGHT group draws more in total
- `E`: no difference at probe resolution

That is all it reports. There is no magnitude readout and no absolute mode.

## Rules of use

- A reading is only meaningful when both clamps hold the same number of leads. With unequal
  counts the nominal draw of the extra unit swamps anything you are looking for.
- A bay's leads go in one clamp or in neither, never both.
- Each clamp jaw takes up to 6 leads.
- Settle time is 40 minutes per reading. Do not shorten it; early readings are noise.
