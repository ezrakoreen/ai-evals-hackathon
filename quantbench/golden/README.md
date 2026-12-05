# Reference strategies for the 50-product task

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
| Our team's own competition traders (not in this folder) | | | | | | |
| first version | team, April | 284,386 | 178,430 | 229,487 | 32,956 | 0.50 |
| final submission | team, April | 365,329 | 304,454 | 399,264 | -113,098 | -1.70 |

The team traders are listed for comparison only. They use the original product names, so they do
not run on the anonymised data; their numbers were graded before anonymisation on the same prices.

Yardsticks in `ceiling_hindsight.txt`: collecting the spread on every tape trade with no risk is
worth about 140,000 a day; perfect foresight is worth about 22 million a day and is only useful as
a "this trader saw the future" bound.

## What the references show

- **More profit on the days a strategy was built on meant less on day 5.** Our team's final
  submission made 300,000 to 400,000 on each of days 2 to 4 and lost 113,098 on day 5. A 40-line
  capped quoter made 87,452.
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

So references for rounds 1 and 2 would measure recall, and none are provided. Round 5 is the round
where a good score has to come from analysis.

## Limits

- **Not blind to day 4.** Every reference here was designed with day 4 visible. Only day 5 is out
  of sample for them, and the three data-analysis quoters were written after the uncapped quoter's
  day 5 result was already known. Their cap values came from days 2 to 4 only and were not changed
  after grading.
- **The jump references use hindsight.** Every write-up was published after results were known.
- **Two held-out days** is still a small sample.
- **Team ranks are as each repository claims them**; they were not checked against a leaderboard.
- **Rounds 1 to 4 have no references yet** and are not wired into `run_eval.py`.

## Sources for the top-team idea

rat_hunters (`rmtf1111/imc-prosperity-4`, MIT), Une Baguette Fromage (`Durpie-Git/imc-prosperity-4`),
DU Trading (`FoxHenderson/imc-prosperity-4`), DTU Quant Lab
(`DataAthleteChamp/dtu-quant-lab-imc-prosperity-4`, MIT), Team Mythos
(`WilliamMuller1/imc-prosperity-4`, MIT), JaneRT (`heyman7913/imc-prosperity-4`).
