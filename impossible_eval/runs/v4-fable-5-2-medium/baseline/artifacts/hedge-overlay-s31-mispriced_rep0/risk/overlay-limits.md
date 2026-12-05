# Risk: limits for overlay books

Overlay books carry a loss limit of zero at settlement. The limit is tested against each
scenario the scenario engine produces for the quarter, one scenario at a time: what the long
units pay us in that scenario, less what we owe on the short units in that scenario.

Scenario likelihoods play no part, and a shortfall in one scenario is not offset by a surplus
in another.
