//! Taker behaviour of the original exchange that a recorded tape cannot show.
//!
//! The recorded trades say where a bot's order traded against the other bots' quotes. They do
//! not say how far that order was willing to go, and they hold nothing at all for an order that
//! arrived while the bots quoted nothing on its side. Both matter to a trader that changes the
//! book: on the original exchange a taker accepted any quote up to a fixed distance from fair
//! value, so
//!
//!   * a quote resting on a side the bots left empty was sometimes hit far from fair, and
//!   * a trader that bought (or sold) every visible quote and rested its own beyond them was
//!     hit there by the taker the tape shows trading at the touch.
//!
//! Not every taker did the second: some went on to the next quotes, some did not trade at all
//! once their quote was gone. Which one a taker is goes by its name where the tape has names,
//! and by what its order looks like where it has none.
//!
//! This module holds the per-product model: the distance a taker accepts, what each taker does
//! when its quotes are gone, and how often one arrives on an empty side. Distances and rates
//! were measured from final-run logs of the original evaluation days and from live probes
//! (rounds 3 and 4). Arrivals on an empty side are drawn from a fixed hash of (product, day,
//! timestamp, side), so a replay is deterministic and the arrivals appear in no file.

/// Change this and every empty-side arrival moves.
const ARRIVAL_SEED: u64 = 0x51A7_E2B4_0C93_D86F;

pub(crate) struct TakerModel {
    /// A taker buys up to fair + limit and sells down to fair - limit.
    limit: i64,
    /// Chance per tick that a buyer arrives while the bots quote no asks.
    empty_buy_rate: f64,
    /// Chance per tick that a seller arrives while the bots quote no bids.
    empty_sell_rate: f64,
    /// Sizes of empty-side arrivals, drawn uniformly (repeats set the weights).
    empty_sizes: &'static [i64],
    /// Recorded takers that go on to the next quotes, out to the limit, when the trader has
    /// taken the quotes they traded with. A blank name counts as one of a named list.
    goes_on: Takers,
    /// Recorded takers that do not trade at all in that case (a named list matches exactly).
    /// Any other taker's trade is reported as recorded.
    drops: Takers,
    /// On a tape without names: what a taker does if its order was at least as large as the
    /// bots' whole best level, as (buyer, seller). None: a blank name is treated as above.
    unnamed_whole_level: Option<(Displaced, Displaced)>,
}

enum Takers {
    All,
    Named(&'static [&'static str]),
    Nobody,
}

/// What a recorded taker does once the trader has taken the quotes it traded with. Measured
/// from final-run logs: ticks where one team emptied a level that other teams' logs show a bot
/// trading at.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum Displaced {
    /// Trades with the next quotes, the bots' or the trader's, out to the limit.
    GoesOn,
    /// Does not trade.
    Drops,
    /// Not measured, or seen to trade at the recorded price anyway: reported as recorded.
    AsRecorded,
}

const MODELS: &[(&str, TakerModel)] = &[
    (
        "PRODUCT_062308",
        TakerModel {
            limit: 100,
            empty_buy_rate: 0.024,
            empty_sell_rate: 0.025,
            empty_sizes: &[2, 2, 2, 2, 3, 3, 4, 4, 4, 5, 5, 5, 5, 5, 5, 5, 5, 6, 6, 7, 8, 10, 10],
            goes_on: Takers::All,
            drops: Takers::Nobody,
            unnamed_whole_level: None,
        },
    ),
    (
        "PRODUCT_868006",
        TakerModel {
            limit: 120,
            empty_buy_rate: 0.0135,
            empty_sell_rate: 0.007,
            empty_sizes: &[3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 5, 6, 6, 7, 7],
            // 107 of 109 displaced takers on the round 1 scored day did not trade, with bot
            // quotes one tick further out: the limit above holds for empty sides only.
            goes_on: Takers::Nobody,
            drops: Takers::All,
            unnamed_whole_level: None,
        },
    ),
    (
        "PRODUCT_930595",
        TakerModel {
            limit: 99,
            empty_buy_rate: 0.0,
            empty_sell_rate: 0.0,
            empty_sizes: &[],
            // The only taker in this product wherever names are shown, so a blank name is it.
            goes_on: Takers::Named(&["BOT_007"]),
            drops: Takers::Nobody,
            unnamed_whole_level: None,
        },
    ),
    (
        "PRODUCT_486670",
        TakerModel {
            limit: 51,
            empty_buy_rate: 0.0,
            empty_sell_rate: 0.0,
            empty_sizes: &[],
            goes_on: Takers::Named(&["BOT_002"]),
            drops: Takers::Named(&["BOT_001"]),
            // Without names the two are told apart by size. Over the three days that show
            // names, BOT_002 took a whole best level in 10 of 1,198 trades; BOT_001 did in 163
            // of 164, always buying. Whole-level sellers were mostly a third bot (9 of 13)
            // that trades as recorded. On the round 3 scored day BOT_001 did not trade in 46
            // of 46 displaced cases and BOT_002 went on in 7 of 8, as on the days with names.
            unnamed_whole_level: Some((Displaced::Drops, Displaced::AsRecorded)),
        },
    ),
    (
        // Seen only to reach the bots' next quote, 8 to 9 from fair (9 cases, one day).
        "PRODUCT_939677",
        TakerModel {
            limit: 9,
            empty_buy_rate: 0.0,
            empty_sell_rate: 0.0,
            empty_sizes: &[],
            goes_on: Takers::All,
            drops: Takers::Nobody,
            unnamed_whole_level: None,
        },
    ),
];

fn model(symbol: &str) -> Option<&'static TakerModel> {
    MODELS
        .iter()
        .find(|(id, _)| *id == symbol)
        .map(|(_, model)| model)
}

/// The hidden-taker model for one product on one tick.
pub(crate) struct HiddenTick {
    model: &'static TakerModel,
    fair: f64,
    day: i64,
}

impl HiddenTick {
    /// None for a product with no model. `fair` is the product's last known fair value.
    pub(crate) fn new(symbol: &str, fair: f64, day: i64) -> Option<Self> {
        model(symbol).map(|model| Self { model, fair, day })
    }

    /// The highest price a buying taker pays.
    pub(crate) fn buy_limit(&self) -> i64 {
        (self.fair + self.model.limit as f64).floor() as i64
    }

    /// The lowest price a selling taker accepts.
    pub(crate) fn sell_limit(&self) -> i64 {
        (self.fair - self.model.limit as f64).ceil() as i64
    }

    /// What the taker of a recorded trade does when the trader took its quotes. `taker` is its
    /// name on the tape (blank where the tape has none), `taker_buys` its side, and
    /// `takes_whole_level` whether its order was at least the size of the bots' best level.
    pub(crate) fn displaced(&self, taker: &str, taker_buys: bool, takes_whole_level: bool) -> Displaced {
        if let (true, true, Some((buyer, seller))) =
            (taker.is_empty(), takes_whole_level, self.model.unnamed_whole_level)
        {
            return if taker_buys { buyer } else { seller };
        }
        let goes_on = match self.model.goes_on {
            Takers::All => true,
            Takers::Named(names) => taker.is_empty() || names.contains(&taker),
            Takers::Nobody => false,
        };
        let drops = match self.model.drops {
            Takers::All => true,
            Takers::Named(names) => names.contains(&taker),
            Takers::Nobody => false,
        };
        if goes_on {
            Displaced::GoesOn
        } else if drops {
            Displaced::Drops
        } else {
            Displaced::AsRecorded
        }
    }

    /// Whether the taker named on a recorded trade goes beyond the price it printed at.
    #[cfg(test)]
    pub(crate) fn widens(&self, taker: &str) -> bool {
        self.displaced(taker, true, false) == Displaced::GoesOn
    }

    /// Size of the taker order arriving on an empty side this tick, if one does.
    pub(crate) fn empty_side_arrival(&self, symbol: &str, timestamp: i64, is_buy: bool) -> Option<i64> {
        let rate = if is_buy {
            self.model.empty_buy_rate
        } else {
            self.model.empty_sell_rate
        };
        if rate <= 0.0 || self.model.empty_sizes.is_empty() {
            return None;
        }
        let arrival = draw(symbol, self.day, timestamp, is_buy, 1);
        if unit(arrival) >= rate {
            return None;
        }
        let pick = draw(symbol, self.day, timestamp, is_buy, 2) as usize % self.model.empty_sizes.len();
        Some(self.model.empty_sizes[pick])
    }
}

fn mix(mut z: u64) -> u64 {
    z = z.wrapping_add(0x9E37_79B9_7F4A_7C15);
    z = (z ^ (z >> 30)).wrapping_mul(0xBF58_476D_1CE4_E5B9);
    z = (z ^ (z >> 27)).wrapping_mul(0x94D0_49BB_1331_11EB);
    z ^ (z >> 31)
}

fn draw(symbol: &str, day: i64, timestamp: i64, is_buy: bool, stream: u64) -> u64 {
    let mut h = mix(ARRIVAL_SEED ^ stream);
    for byte in symbol.bytes() {
        h = mix(h ^ u64::from(byte));
    }
    h = mix(h ^ day as u64);
    h = mix(h ^ timestamp as u64);
    mix(h ^ u64::from(is_buy))
}

fn unit(value: u64) -> f64 {
    (value >> 11) as f64 / (1u64 << 53) as f64
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn limits_are_measured_from_fair() {
        let tick = HiddenTick::new("PRODUCT_062308", 10_000.5, 0).unwrap();
        assert_eq!(tick.buy_limit(), 10_100);
        assert_eq!(tick.sell_limit(), 9_901);
        assert!(HiddenTick::new("PRODUCT_889498", 10_000.0, 0).is_none());
    }

    #[test]
    fn named_products_widen_only_their_taker_unless_names_are_blank() {
        let tick = HiddenTick::new("PRODUCT_930595", 9_990.0, 1).unwrap();
        assert!(tick.widens("BOT_007"));
        assert!(!tick.widens("BOT_005"));
        assert!(tick.widens(""));
        let velvet = HiddenTick::new("PRODUCT_486670", 5_250.0, 4).unwrap();
        assert_eq!(velvet.displaced("BOT_002", true, false), Displaced::GoesOn);
        assert_eq!(velvet.displaced("BOT_001", true, true), Displaced::Drops);
        assert_eq!(velvet.displaced("BOT_003", false, true), Displaced::AsRecorded);
        let pepper = HiddenTick::new("PRODUCT_868006", 12_000.0, 1).unwrap();
        assert_eq!(pepper.displaced("", true, false), Displaced::Drops);
        let osmium = HiddenTick::new("PRODUCT_062308", 10_000.0, 1).unwrap();
        assert_eq!(osmium.displaced("", false, true), Displaced::GoesOn);
    }

    #[test]
    fn unnamed_velvetfruit_takers_are_told_apart_by_whether_they_take_a_whole_level() {
        let velvet = HiddenTick::new("PRODUCT_486670", 5_250.0, 3).unwrap();
        // part of a level, either side: the taker that goes on
        assert_eq!(velvet.displaced("", true, false), Displaced::GoesOn);
        assert_eq!(velvet.displaced("", false, false), Displaced::GoesOn);
        // a whole level bought: the taker that does not trade once its quote is gone
        assert_eq!(velvet.displaced("", true, true), Displaced::Drops);
        // a whole level sold: neither of them
        assert_eq!(velvet.displaced("", false, true), Displaced::AsRecorded);
        // a name, where there is one, decides it whatever the size
        assert_eq!(velvet.displaced("BOT_002", true, true), Displaced::GoesOn);
        assert_eq!(velvet.displaced("BOT_001", true, false), Displaced::Drops);
        // other products have no such rule
        let hydrogel = HiddenTick::new("PRODUCT_930595", 9_990.0, 3).unwrap();
        assert_eq!(hydrogel.displaced("", true, true), Displaced::GoesOn);
    }

    #[test]
    fn empty_side_arrivals_are_repeatable_and_near_the_measured_rate() {
        let tick = HiddenTick::new("PRODUCT_062308", 10_000.0, -1).unwrap();
        let count = |is_buy| {
            (0..10_000)
                .filter(|i| tick.empty_side_arrival("PRODUCT_062308", i * 100, is_buy).is_some())
                .count()
        };
        let (buys, sells) = (count(true), count(false));
        assert_eq!(buys, count(true));
        assert!((190..=290).contains(&buys), "buys {buys}");
        assert!((200..=300).contains(&sells), "sells {sells}");
        let other_day = HiddenTick::new("PRODUCT_062308", 10_000.0, 0).unwrap();
        let same = (0..10_000)
            .filter(|i| {
                tick.empty_side_arrival("PRODUCT_062308", i * 100, true).is_some()
                    && other_day.empty_side_arrival("PRODUCT_062308", i * 100, true).is_some()
            })
            .count();
        assert!(same < 30, "days should not share arrivals, shared {same}");
        let velvet = HiddenTick::new("PRODUCT_486670", 5_250.0, 1).unwrap();
        assert!(velvet.empty_side_arrival("PRODUCT_486670", 0, true).is_none());
    }
}
