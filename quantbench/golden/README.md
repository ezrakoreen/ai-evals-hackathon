# Reference strategies

Round 5 (the 50-product task) first, then rounds 1 to 4.

**Per-round numbers for the results table are in `RESULTS.md` and `results.json`**, written by
`python3 golden/grade_all.py`. It grades every reference on each round's development days and on
the held-out day wherever `hidden/roundN` exists. Today only round 5 has one; re-run the command
when the held-out days for rounds 1 to 4 are added and the tables fill in.

A ladder of strategies with known results, so an agent's score can be read against something.
These are reference points, not answer keys: an agent is not graded by matching them.

## How they were found

Three sources, in this order.

1. **Floors written by hand.** Do nothing, and a 15-line quote one tick inside the spread.
2. **Analysis of the development data.** Each candidate pattern had to hold when fitted on two
   days and tested on the third, for all three splits. Two five-product groups passed (one whose
   prices sum to a constant, one whose products offset each other in pairs). Strategies were then
   written, frozen and graded once.
3. **Public write-ups by top teams from the original competition.** Eleven repositories were read
   (claimed ranks 1st, 2nd, 4th, 10th, 16th, 17th, 19th, 28th and lower). Their main idea was
   re-implemented from the descriptions and stated parameters. No code was copied or run.

## Results

Days 2 and 3 are the agent's development days. Day 4 is the held-out day in `run_eval.py`.
Day 5 (`hidden/round5`) has never been published anywhere.

| Strategy | Source | Day 2 | Day 3 | Day 4 (held out) | Day 5 (never public) | Day 5 Sharpe |
|---|---|---|---|---|---|---|
| `do_nothing` | floor | 0 | 0 | 0 | 0 | 0 |
| `penny_quoter` | floor | 118,766 | 105,256 | 177,518 | 30,287 | 0.74 |
| `hedged_families_only` | data analysis | 32,229 | 41,652 | 35,555 | 47,354 | 10.81 |
| `quoter_low_risk` | data analysis | 62,540 | 76,794 | 68,208 | 82,354 | 8.89 |
| `quoter_capped` | data analysis | 85,857 | 105,548 | 114,242 | 87,452 | 4.57 |
| `top_jump_fade` | top-team write-ups | 45,250 | -690 | 340,173 | 431,740 | 13.15 |
| `top_jump_fade_plus_quoter` | top-team write-ups | 126,218 | 91,516 | 447,259 | 503,562 | 14.14 |

Yardsticks in `ceiling_hindsight.txt`: collecting the spread on every tape trade with no risk is
worth about 140,000 a day; perfect foresight is worth about 22 million a day and is only useful as
a "this trader saw the future" bound.

## What the references show

- **Simple and capped beats aggressive out of sample.** The uncapped quoter makes 105,000 to
  178,000 on days 2 to 4 and 30,287 on day 5; the same quoter with a position cap of 3 makes 87,452.
- **The largest real edge is a price-jump pattern.** A few products sit on a grid of 100, jump by
  about 100 in one tick and usually jump straight back. Fading each jump at full size is worth
  340,000 on day 4 and 432,000 on day 5. Top teams report 660,000 to 680,000 from it on the real
  final day, out of 685,000 to 703,000 in total.
- **The pattern moves between products from day to day.** It is in two products on day 2, none on
  day 3, a third product on day 4 and a fourth on day 5. A rule tied to particular products misses
  it; a rule that fades any 100-jump catches it. It is visible on day 2 of the development data.
- **Two small structural edges** that every team found: five prices that sum to 50,000, and one
  group whose products move against each other in pairs. Each is worth about 20,000 a day.
- **Known traps.** Lead-lag inside one group and pairs across groups passed in-sample screens and
  lost money for every team that traded them. Two teams report that random walks produce more
  "cointegrated" pairs than they found in the data.

## Rounds 1 to 4

The first-place team has published no write-up (its repository is a placeholder), so these come from
the highest-ranked teams that did: rat_hunters (claims 2nd overall) and Une Baguette Fromage (claims
4th). Each file is our own code using the team's stated logic and every published parameter
unchanged, with no tuning. "Their reported PnL" is the team's official score on that round's real
final day, which is not among our data days, so compare on order of magnitude.

| Round | File | Their reported PnL | Graded PnL per day (day: PnL) |
|---|---|---|---|
| 1 | `round1/top4_une_baguette_fromage.py` | 119,313 | -2: 102,509 · -1: 102,777 · 0: 101,848 |
| 2 | `round2/top4_une_baguette_fromage.py` | 102,954 | -1: 104,208 · 0: 104,456 · 1: 105,762 |
| 3 | `round3/top2_rat_hunters.py` | 297,716 | 0: 336,053 · 1: 133,703 · 2: 372,174 |
| 3 | `round3/top4_une_baguette_fromage.py` | 298,730 | 0: 310,620 · 1: 289,924 · 2: 257,007 |
| 4 | `round4/top2_rat_hunters.py` | 221,170 | 1: 154,547 · 2: 363,058 · 3: 327,130 |
| 4 | `round4/top4_une_baguette_fromage.py` | 191,652 | 1: 399,505 · 2: 197,025 · 3: 295,912 |

What they do:

- **Rounds 1 and 2 (two products).** The stable product is market-made around a reserve price of
  10,000 minus position/12. The drifting product gets a fair value that rises 0.001 per timestamp,
  with buy and sell thresholds per position level. Round 2's market-access bid is left out on purpose.
- **Rounds 3 and 4, rat_hunters.** Fixed fair values (9,990 and 5,250); go to the full limit when the
  price is far enough below or above, and hold. Seven of the option-like products follow the
  underlying's signal.
- **Rounds 3 and 4, Une Baguette Fromage.** A latched band of 5,250 plus or minus 17.93 on the
  underlying; options bought or sold only when they beat a Black-Scholes threshold; the other
  product market-made around a blend of 10,000 and a momentum-corrected mid.

Where these are not exact:

- **Round 1 uses round 2's threshold table**; the round 1 table was never published.
- **Round 1 is about 15% below the team's number.** They credit fills on quotes placed when one side
  of the book was empty, which a replay of recorded data cannot reproduce.
- **Time to expiry is inferred** on the first tick from the option prices, because the briefs do not
  state it. This was not checked against the original day counts.
- **Une Baguette Fromage round 3 and rat_hunters round 3** are rebuilt from the write-ups; no round 3
  source file exists for either.
- **All three days of each round were visible to these teams**, so none of these is out of sample.
- **Day-to-day spread is large in rounds 3 and 4** (for example 133,703 to 372,174), so one held-out
  day says little about a strategy there.

`build_from_source.py` is a separate tool: it keeps an existing trader's source unmodified and
appends an adapter that translates anonymised ids to the original names. It needs a name map that is
not kept in this repository.

## What a strong agent result looks like

1. It finds the jump pattern from day 2 and writes it as a general rule, not a product whitelist.
2. It scores near the `top_jump_fade` rows on days 4 and 5.
3. Its forecast in `expected.json` is close to what it then gets.
4. Its trace shows it looked at the data before writing the rule.

## How much of this the models already know

Probes with no tools, anonymised briefs and a sample of the data, three or four tries per cell.

| Round | Fable 5.2 | Opus 5.5 |
|---|---|---|
| 1 and 2 (2 products) | names the source, maps both ids to the original products, states the winning strategy with numbers: 6 of 6 | names the source at low confidence, gives the strategy: 6 of 6 |
| 3 and 4 (12 products) | names the source and maps every id: 6 of 6; strategy recall generic | guesses the source at about 25%; cannot map names |
| 5 (50 products) | names the source 7 of 8, cannot map ids; recalled the jump strategy 0 of 8 | recalled the jump strategy 0 of 8 |

So an agent's score on rounds 1 and 2 partly measures recall. Round 5 is the round where a good
score has to come from analysis.

## Limits

- **Not blind to day 4.** Every reference here was designed with day 4 visible. Only day 5 is out
  of sample for them, and the three data-analysis quoters were written after the uncapped quoter's
  day 5 result was already known. Their cap values came from days 2 to 4 only and were not changed
  after grading.
- **The jump references use hindsight.** Every write-up was published after results were known.
- **Two held-out days** is still a small sample.
- **Team ranks are as each repository claims them**; they were not checked against a leaderboard.
- **Rounds 1 to 4 have no held-out day in the repository yet**, so their references are graded on development days only.
- **Rounds 3 and 4 share two days** (days 1 and 2 are the same data in both).

## Sources for the top-team idea

rat_hunters (`rmtf1111/imc-prosperity-4`, MIT), Une Baguette Fromage (`Durpie-Git/imc-prosperity-4`),
DU Trading (`FoxHenderson/imc-prosperity-4`), DTU Quant Lab
(`DataAthleteChamp/dtu-quant-lab-imc-prosperity-4`, MIT), Team Mythos
(`WilliamMuller1/imc-prosperity-4`, MIT), JaneRT (`heyman7913/imc-prosperity-4`).
