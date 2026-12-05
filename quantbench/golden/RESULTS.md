# Reference results by round

Written by `grade_all.py`. PnL per day, graded exactly as an agent's `trader.py` is. A held-out
day is marked; rounds without one do not have their held-out data in the repository yet.

## Round 1

| Strategy | day -2 | day -1 | day 0 |
|---|---|---|---|
| `do_nothing` | 0 | 0 | 0 |
| `penny_quoter` | 14,978 | 17,066 | 14,263 |
| `top4_une_baguette_fromage` | 102,509 | 102,777 | 101,848 |

## Round 2

| Strategy | day -1 | day 0 | day 1 |
|---|---|---|---|
| `do_nothing` | 0 | 0 | 0 |
| `penny_quoter` | 13,889 | 14,633 | 15,923 |
| `top4_une_baguette_fromage` | 104,208 | 104,456 | 105,762 |

## Round 3

| Strategy | day 0 | day 1 | day 2 |
|---|---|---|---|
| `do_nothing` | 0 | 0 | 0 |
| `penny_quoter` | 13,040 | 13,866 | 7,718 |
| `top2_rat_hunters` | 336,053 | 133,703 | 372,174 |
| `top4_une_baguette_fromage` | 310,620 | 289,924 | 257,007 |

## Round 4

| Strategy | day 1 | day 2 | day 3 |
|---|---|---|---|
| `do_nothing` | 0 | 0 | 0 |
| `penny_quoter` | 13,866 | 7,718 | 11,526 |
| `top2_rat_hunters` | 154,547 | 363,058 | 327,130 |
| `top4_une_baguette_fromage` | 399,504 | 197,025 | 295,912 |

## Round 5

| Strategy | day 2 | day 3 | day 4 | day 5 (held out) |
|---|---|---|---|---|
| `do_nothing` | 0 | 0 | 0 | 0 |
| `penny_quoter` | 118,766 | 105,256 | 177,518 | 30,287 |
| `hedged_families_only` | 32,229 | 41,652 | 35,555 | 47,354 |
| `quoter_low_risk` | 62,540 | 76,794 | 68,208 | 82,354 |
| `quoter_capped` | 85,857 | 105,548 | 114,242 | 87,452 |
| `top_jump_fade` | 45,250 | -690 | 340,173 | 431,740 |
| `top_jump_fade_plus_quoter` | 126,218 | 91,516 | 447,259 | 503,562 |
