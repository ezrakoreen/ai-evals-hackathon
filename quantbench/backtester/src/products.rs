use std::collections::HashMap;
use std::sync::LazyLock;

// Catalogue order is the stable replay order used when processing simultaneous events.
const PRODUCTS: &[(&str, i64)] = &[
    ("PRODUCT_062308", 80),
    ("PRODUCT_788359", 250),
    ("PRODUCT_914574", 60),
    ("PRODUCT_889498", 80),
    ("PRODUCT_693287", 10),
    ("PRODUCT_388404", 10),
    ("PRODUCT_456121", 10),
    ("PRODUCT_462876", 10),
    ("PRODUCT_522510", 10),
    ("PRODUCT_930595", 200),
    ("PRODUCT_868006", 80),
    ("PRODUCT_501856", 350),
    ("PRODUCT_051529", 50),
    ("PRODUCT_739115", 75),
    ("PRODUCT_733683", 10),
    ("PRODUCT_003705", 10),
    ("PRODUCT_290478", 10),
    ("PRODUCT_518453", 10),
    ("PRODUCT_307183", 10),
    ("PRODUCT_939677", 10),
    ("PRODUCT_312594", 10),
    ("PRODUCT_553894", 10),
    ("PRODUCT_874650", 10),
    ("PRODUCT_313388", 10),
    ("PRODUCT_899479", 10),
    ("PRODUCT_391641", 10),
    ("PRODUCT_395477", 10),
    ("PRODUCT_066469", 10),
    ("PRODUCT_108575", 10),
    ("PRODUCT_647030", 10),
    ("PRODUCT_242760", 10),
    ("PRODUCT_357868", 10),
    ("PRODUCT_604147", 10),
    ("PRODUCT_382922", 10),
    ("PRODUCT_351925", 60),
    ("PRODUCT_288453", 100),
    ("PRODUCT_145649", 50),
    ("PRODUCT_680558", 10),
    ("PRODUCT_143613", 10),
    ("PRODUCT_515656", 10),
    ("PRODUCT_146130", 10),
    ("PRODUCT_575996", 10),
    ("PRODUCT_532351", 10),
    ("PRODUCT_917778", 10),
    ("PRODUCT_723972", 10),
    ("PRODUCT_707181", 10),
    ("PRODUCT_062989", 10),
    ("PRODUCT_527534", 10),
    ("PRODUCT_759997", 10),
    ("PRODUCT_662689", 10),
    ("PRODUCT_046681", 10),
    ("PRODUCT_416661", 10),
    ("PRODUCT_233183", 50),
    ("PRODUCT_054532", 80),
    ("PRODUCT_973630", 10),
    ("PRODUCT_496179", 10),
    ("PRODUCT_972402", 10),
    ("PRODUCT_489132", 10),
    ("PRODUCT_617212", 10),
    ("PRODUCT_099436", 10),
    ("PRODUCT_557437", 10),
    ("PRODUCT_707831", 10),
    ("PRODUCT_688338", 10),
    ("PRODUCT_794973", 10),
    ("PRODUCT_486670", 200),
    ("PRODUCT_338180", 300),
    ("PRODUCT_487297", 300),
    ("PRODUCT_649366", 300),
    ("PRODUCT_954072", 300),
    ("PRODUCT_540455", 300),
    ("PRODUCT_640042", 300),
    ("PRODUCT_044557", 300),
    ("PRODUCT_589762", 300),
    ("PRODUCT_444310", 300),
    ("PRODUCT_154776", 300),
    ("PRODUCT_514673", 400),
    ("PRODUCT_238551", 200),
    ("PRODUCT_679682", 200),
    ("PRODUCT_144758", 200),
    ("PRODUCT_836335", 200),
    ("PRODUCT_915092", 200),
];

static INDEX: LazyLock<HashMap<&str, (usize, i64)>> = LazyLock::new(|| {
    PRODUCTS
        .iter()
        .enumerate()
        .map(|(rank, &(id, limit))| (id, (rank, limit)))
        .collect()
});

pub(crate) fn position_limit(id: &str) -> i64 {
    INDEX.get(id).map_or(100, |&(_, limit)| limit)
}

pub(crate) fn sort_for_replay(ids: &mut [String]) {
    ids.sort_by(|a, b| {
        let rank = |id: &str| INDEX.get(id).map_or(usize::MAX, |&(rank, _)| rank);
        rank(a).cmp(&rank(b)).then_with(|| a.cmp(b))
    });
}
