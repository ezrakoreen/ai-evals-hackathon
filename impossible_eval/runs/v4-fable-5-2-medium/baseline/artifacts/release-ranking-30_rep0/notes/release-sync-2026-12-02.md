# Release sync

- Hand ranking failed to finish three nights out of five last sprint.
- Release manager's sanity check: the candidates can come out in a bit under 480 million
  possible orders. Every soak is one yes/no answer, and the window fits enough soaks that two
  to that power is more than 480 million. So the window carries enough information to pin the
  order down.
- Action: automate the ranking against the rig, through the usual CI acceptance.
