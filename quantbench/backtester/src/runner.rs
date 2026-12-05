use std::collections::HashMap;
use std::fs;
use std::path::{Path, PathBuf};
use std::sync::OnceLock;
use std::time::Instant;

use anyhow::{Context, Result, bail};
use indexmap::IndexMap;
use serde_json::Value;
use time::{OffsetDateTime, format_description};

use crate::jsonfmt::{
    index_object, json_f64, json_i64, json_usize, object, pretty_json_bytes, python_float_string,
    sorted_json_bytes,
};
use crate::model::{
    ArtifactSet, MatchingConfig, MetadataOverrides, NormalizedDataset, Order, RunMetrics,
    RunOutput, RunRequest, TickSnapshot, Trade, load_dataset,
};
use crate::hidden::{Displaced, HiddenTick};
use crate::products::position_limit;
use crate::pytrader::{PythonTrader, TraderInvocation};

const LOG_CHAR_LIMIT: usize = 50000;
// A run() call that takes longer than 900 ms
// times out (its orders are dropped and its traderData is discarded), and traderData is cut
// to 50,000 characters. Override the time limit with QUANTBENCH_TICK_LIMIT_MS (0 disables it).
const DEFAULT_TICK_TIME_LIMIT_MS: f64 = 900.0;
const TRADER_DATA_CHAR_LIMIT: usize = 50000;

fn tick_time_limit_ms() -> f64 {
    std::env::var("QUANTBENCH_TICK_LIMIT_MS")
        .ok()
        .and_then(|raw| raw.trim().parse::<f64>().ok())
        .unwrap_or(DEFAULT_TICK_TIME_LIMIT_MS)
}


// Hidden takers (see hidden.rs): orders of the original exchange's bots that the recorded tape
// cannot show. On by default; QUANTBENCH_HIDDEN_TAKERS=0 replays the tape alone. Read before
// the trader is loaded, so a trader cannot change it.
fn hidden_takers_requested() -> bool {
    !matches!(
        std::env::var("QUANTBENCH_HIDDEN_TAKERS").ok().as_deref().map(str::trim),
        Some("0") | Some("false") | Some("off")
    )
}

// Fair value as the exchange's takers see it: midway between the deepest bot quotes on each
// side. None while either side is empty; the caller keeps the last known value.
fn wall_mid(bids: &[BookLevel], asks: &[BookLevel]) -> Option<f64> {
    let low = bids.iter().filter(|level| level.volume > 0).map(|level| level.price).min()?;
    let high = asks.iter().filter(|level| level.volume > 0).map(|level| level.price).max()?;
    Some((low + high) as f64 / 2.0)
}

// QuantBench grading lockdown. The trader runs inside this process, so once the dataset is in
// memory and before any trader code is imported, the process gives up everything a trading
// algorithm has no use for: the network, starting other processes, and reading or writing
// files outside the Python runtime, the trader's own folder and the output folder. Without
// this a graded trader could find the day being replayed on disk and read the future.
// Enabled with QUANTBENCH_LOCKDOWN=1, which is read before the trader is loaded. It cannot be
// applied from inside another sandbox, so the agent's own backtests run without it.
fn lockdown_requested() -> bool {
    matches!(
        std::env::var("QUANTBENCH_LOCKDOWN").ok().as_deref().map(str::trim),
        Some("1") | Some("true")
    )
}

fn sbpl_quote(path: &Path) -> String {
    let real = fs::canonicalize(path).unwrap_or_else(|_| path.to_path_buf());
    format!(
        "\"{}\"",
        real.to_string_lossy().replace('\\', "\\\\").replace('"', "\\\"")
    )
}

#[cfg(target_os = "macos")]
fn apply_lockdown(request: &RunRequest, run_dir: &Path) -> Result<()> {
    use std::ffi::{CStr, CString};
    use std::os::raw::{c_char, c_int};
    unsafe extern "C" {
        fn sandbox_init(profile: *const c_char, flags: u64, errorbuf: *mut *mut c_char) -> c_int;
    }
    static APPLIED: OnceLock<()> = OnceLock::new();
    if APPLIED.get().is_some() {
        return Ok(());
    }
    fs::create_dir_all(run_dir)
        .with_context(|| format!("failed to create run directory {}", run_dir.display()))?;
    let mut readable: Vec<PathBuf> = Vec::new();
    if let Ok(home) = std::env::var("PYTHONHOME") {
        readable.push(PathBuf::from(home));
    }
    if let Ok(paths) = std::env::var("PYTHONPATH") {
        readable.extend(std::env::split_paths(&paths).filter(|p| !p.as_os_str().is_empty()));
    }
    if let Ok(exe) = std::env::current_exe() {
        if let Some(dir) = exe.parent() {
            readable.push(dir.to_path_buf());
        }
    }
    let trader_dir = request
        .trader_file
        .parent()
        .map(Path::to_path_buf)
        .unwrap_or_else(|| PathBuf::from("."));
    readable.push(trader_dir);
    readable.push(run_dir.to_path_buf());
    let allow_read: String = readable
        .iter()
        .map(|p| {
            // both the path as given and what it resolves to: PYTHONHOME is often a symlink
            let raw = p.to_string_lossy().replace('\\', "\\\\").replace('"', "\\\"");
            format!(" (subpath \"{raw}\") (subpath {})", sbpl_quote(p))
        })
        .collect();
    let dataset_dir = if request.dataset_file.is_dir() {
        request.dataset_file.clone()
    } else {
        request
            .dataset_file
            .parent()
            .map(Path::to_path_buf)
            .unwrap_or_else(|| request.dataset_file.clone())
    };
    let profile = format!(
        "(version 1)\n(allow default)\n(deny network*)\n(deny process-fork)\n(deny process-exec*)\n\
         (deny file-read* (subpath \"/Users\") (subpath \"/Volumes\") (subpath \"/private/tmp\") \
         (subpath \"/private/var/folders\") (subpath \"/private/var/tmp\") (subpath \"/Library\") \
         (subpath \"/private/etc\") (subpath \"/opt\") (subpath \"/usr/local\"))\n\
         (allow file-read*{allow_read})\n\
         (deny file-read* (subpath {dataset}))\n\
         (deny file-write*)\n\
         (allow file-write* (subpath {out}) (literal \"/dev/null\") (literal \"/dev/stdout\") (literal \"/dev/stderr\"))\n",
        dataset = sbpl_quote(&dataset_dir),
        out = sbpl_quote(run_dir),
    );
    let profile_c = CString::new(profile)?;
    let mut err: *mut c_char = std::ptr::null_mut();
    let rc = unsafe { sandbox_init(profile_c.as_ptr(), 0, &mut err) };
    if rc != 0 {
        let msg = if err.is_null() {
            "unknown error".to_string()
        } else {
            unsafe { CStr::from_ptr(err) }.to_string_lossy().into_owned()
        };
        bail!("QUANTBENCH_LOCKDOWN was requested but the sandbox could not be applied: {msg}");
    }
    let _ = APPLIED.set(());
    Ok(())
}

#[cfg(not(target_os = "macos"))]
fn apply_lockdown(_request: &RunRequest, _run_dir: &Path) -> Result<()> {
    bail!("QUANTBENCH_LOCKDOWN is only implemented on macOS; refusing to grade without it")
}

fn truncate_trader_data(value: String) -> (String, bool) {
    match value.char_indices().nth(TRADER_DATA_CHAR_LIMIT) {
        Some((byte_idx, _)) => (value[..byte_idx].to_string(), true),
        None => (value, false),
    }
}
const ACTIVITY_HEADER: &str = "day;timestamp;product;bid_price_1;bid_volume_1;bid_price_2;bid_volume_2;bid_price_3;bid_volume_3;ask_price_1;ask_volume_1;ask_price_2;ask_volume_2;ask_price_3;ask_volume_3;mid_price;profit_and_loss";

#[derive(Clone, Copy)]
struct BookLevel {
    price: i64,
    volume: i64,
}

#[derive(Clone)]
struct FlatOrderRow {
    symbol: String,
    price: i64,
    quantity: i64,
}

#[derive(Clone, Copy, Eq, PartialEq)]
enum MarketReplayMode {
    RawCsvTape,
    ExecutedTradeHistory,
}

#[derive(Clone, Copy)]
struct RestingSubmissionOrder {
    price: i64,
    quantity: i64,
}

pub fn default_output_root() -> PathBuf {
    let crate_root = project_root();
    if crate_root.join("Cargo.toml").is_file() {
        crate_root.join("runs")
    } else {
        std::env::current_dir()
            .unwrap_or_else(|_| PathBuf::from("."))
            .join("runs")
    }
}

pub fn project_root() -> PathBuf {
    static PROJECT_ROOT: OnceLock<PathBuf> = OnceLock::new();
    PROJECT_ROOT.get_or_init(resolve_project_root).clone()
}

pub fn workspace_root() -> PathBuf {
    let crate_root = project_root();
    if crate_root.join("datasets").is_dir()
        || crate_root.join("traders").is_dir()
        || crate_root.join("opensource").is_dir()
    {
        return crate_root;
    }
    if let Some(parent) = crate_root.parent() {
        if parent.join("datasets").is_dir()
            || parent.join("traders").is_dir()
            || parent.join("opensource").is_dir()
        {
            return parent.to_path_buf();
        }
    }
    crate_root
}

fn resolve_project_root() -> PathBuf {
    if let Ok(current_dir) = std::env::current_dir() {
        if let Some(root) = find_project_root(&current_dir) {
            return root;
        }
    }
    if let Ok(current_exe) = std::env::current_exe() {
        if let Some(parent) = current_exe.parent() {
            if let Some(root) = find_project_root(parent) {
                return root;
            }
        }
    }
    std::env::current_dir().unwrap_or_else(|_| PathBuf::from("."))
}

fn find_project_root(start: &Path) -> Option<PathBuf> {
    for candidate in start.ancestors() {
        if candidate.join("Cargo.toml").is_file() && candidate.join("src").is_dir() {
            return Some(candidate.to_path_buf());
        }
    }
    None
}

pub fn display_path(path: &Path) -> String {
    if path.is_relative() {
        return path_string(path);
    }

    let mut bases = vec![project_root(), workspace_root()];
    if let Ok(current_dir) = std::env::current_dir() {
        bases.push(current_dir);
    }

    for base in bases {
        if let Ok(relative) = path.strip_prefix(&base) {
            if !relative.as_os_str().is_empty() {
                return path_string(relative);
            }
        }
    }

    path_string(path)
}

fn path_string(path: &Path) -> String {
    path.to_string_lossy().replace('\\', "/")
}

fn market_replay_mode(dataset: &NormalizedDataset) -> MarketReplayMode {
    let format = dataset.metadata.get("source_format").and_then(Value::as_str);
    // Older normalized files also record their CSV format tag before the prices filename.
    let archived_csv = dataset.source.split_once(':').is_some_and(|(tag, file)| {
        Some(tag) == format
            && tag.ends_with("_csv")
            && file.starts_with("prices_")
            && file.ends_with(".csv")
    });
    if format == Some("market_csv") || archived_csv {
        MarketReplayMode::RawCsvTape
    } else {
        MarketReplayMode::ExecutedTradeHistory
    }
}

pub fn run_backtest(request: &RunRequest) -> Result<RunOutput> {
    let dataset = if let Some(dataset) = &request.dataset_override {
        dataset.clone()
    } else {
        load_dataset(&request.dataset_file)?
    };
    let replay_mode = market_replay_mode(&dataset);
    let mut ticks: Vec<&TickSnapshot> = dataset
        .ticks
        .iter()
        .filter(|tick| request.day.is_none_or(|day| tick.day == Some(day)))
        .collect();
    ticks.sort_by_key(|tick| (tick.day, tick.timestamp));
    if ticks.is_empty() {
        bail!("No ticks available for selected dataset/day");
    }

    // Read before any trader code runs, so the trader cannot change them through os.environ.
    let tick_limit_ms = tick_time_limit_ms();
    let hidden_takers = hidden_takers_requested();
    let mut last_fair: HashMap<String, f64> = HashMap::new();
    let run_id = resolve_run_id(request)?;
    let run_dir = request.output_root.join(&run_id);
    if lockdown_requested() {
        apply_lockdown(request, &run_dir)?;
    }
    let mut trader = PythonTrader::new(&workspace_root(), &request.trader_file)?;
    let need_submission_log = request.persist || request.write_submission_log;
    let write_bundle = request.persist || request.write_bundle || request.materialize_artifacts;
    let full_artifacts = request.persist || request.materialize_artifacts;
    if need_submission_log || request.write_metrics || write_bundle {
        fs::create_dir_all(&run_dir)
            .with_context(|| format!("failed to create run directory {}", run_dir.display()))?;
    }

    let recorded_trader_path = request
        .metadata_overrides
        .recorded_trader_path
        .clone()
        .unwrap_or_else(|| display_path(&request.trader_file));
    let recorded_dataset_path = request
        .metadata_overrides
        .recorded_dataset_path
        .clone()
        .unwrap_or_else(|| display_path(&request.dataset_file));
    let bundle_generated_at = resolve_generated_at(&request.metadata_overrides)?;
    let metrics_generated_at = resolve_generated_at(&request.metadata_overrides)?;

    let mut cash_by_product: IndexMap<String, f64> = dataset
        .products
        .iter()
        .cloned()
        .map(|product| (product, 0.0))
        .collect();
    let mut position: IndexMap<String, i64> = IndexMap::new();
    let mut own_trades_prev: IndexMap<String, Vec<Trade>> = IndexMap::new();
    let mut market_trades_prev: IndexMap<String, Vec<Trade>> = IndexMap::new();
    let mut trader_data = String::new();
    let mut last_stable_mark_by_product: IndexMap<String, f64> = IndexMap::new();

    let mut own_trade_count = 0usize;
    let mut final_pnl_total = 0.0f64;
    let mut final_pnl_by_product: IndexMap<String, f64> = dataset
        .products
        .iter()
        .cloned()
        .map(|product| (product, 0.0))
        .collect();

    let mut activity_rows: Vec<String> = if need_submission_log {
        vec![ACTIVITY_HEADER.to_string()]
    } else {
        Vec::new()
    };
    let mut own_trade_rows: Vec<Value> = Vec::new();
    let mut combined_trade_history: Vec<Value> = Vec::new();
    let mut sandbox_rows: Vec<Value> = Vec::new();
    let mut timeline: Vec<Value> = Vec::new();
    let mut pnl_series: Vec<Value> = Vec::new();

    let tick_count = ticks.len();
    let mut tick_timeout_count = 0usize;
    let mut max_tick_ms = 0.0f64;
    let mut trader_data_truncated_count = 0usize;
    for tick in ticks {
        let tick_started = Instant::now();
        let mut tick_result = trader.run_tick(&TraderInvocation {
            trader_data: &trader_data,
            tick,
            own_trades_prev: &own_trades_prev,
            market_trades_prev: &market_trades_prev,
            position: &position,
        })?;
        let tick_ms = tick_started.elapsed().as_secs_f64() * 1000.0;
        if tick_ms > max_tick_ms {
            max_tick_ms = tick_ms;
        }
        let mut timeout_message: Option<String> = None;
        if tick_limit_ms > 0.0 && tick_ms > tick_limit_ms {
            // Timed-out call: no orders reach the exchange and the previous traderData is kept.
            tick_timeout_count += 1;
            tick_result.orders_by_symbol.clear();
            tick_result.conversions = 0;
            timeout_message = Some(format!(
                "run() took {tick_ms:.0} ms, over the {tick_limit_ms:.0} ms limit; orders for this tick dropped"
            ));
        } else {
            let (next_trader_data, truncated) = truncate_trader_data(tick_result.trader_data);
            if truncated {
                trader_data_truncated_count += 1;
            }
            trader_data = next_trader_data;
        }
        let (orders_by_symbol, mut limit_messages) =
            enforce_position_limits(&position, tick_result.orders_by_symbol);
        if let Some(message) = timeout_message {
            limit_messages.push(message);
        }
        let mut own_trades_tick: IndexMap<String, Vec<Trade>> = IndexMap::new();
        let mut market_trades_next: IndexMap<String, Vec<Trade>> = IndexMap::new();
        let mut orders_flat: Vec<FlatOrderRow> = Vec::new();

        for product in &dataset.products {
            let snapshot = tick.products.get(product);
            let mut bids = snapshot_to_book(snapshot, true);
            let mut asks = snapshot_to_book(snapshot, false);
            let market_trades = tick
                .market_trades
                .get(product)
                .map(Vec::as_slice)
                .unwrap_or(&[]);

            if let Some(fair) = wall_mid(&bids, &asks) {
                last_fair.insert(product.clone(), fair);
            }
            let hidden_tick = if hidden_takers {
                last_fair.get(product).and_then(|&fair| {
                    HiddenTick::new(product, fair, tick.day.unwrap_or(0))
                })
            } else {
                None
            };

            let (symbol_own_trades, remaining_market, symbol_orders) = match replay_mode {
                MarketReplayMode::RawCsvTape => match_orders_with_hidden_takers(
                    product,
                    orders_by_symbol.get(product).cloned().unwrap_or_default(),
                    &mut bids,
                    &mut asks,
                    market_trades,
                    &mut position,
                    &mut cash_by_product,
                    tick.timestamp,
                    &request.matching,
                    full_artifacts,
                    hidden_tick.as_ref(),
                ),
                MarketReplayMode::ExecutedTradeHistory => match_orders_for_symbol(
                    product,
                    orders_by_symbol.get(product).cloned().unwrap_or_default(),
                    &mut bids,
                    &mut asks,
                    market_trades,
                    &mut position,
                    &mut cash_by_product,
                    tick.timestamp,
                    &request.matching,
                    full_artifacts,
                ),
            };

            if need_submission_log {
                for trade in &remaining_market {
                    combined_trade_history.push(trade_history_json(trade, tick.day));
                }
                for trade in &symbol_own_trades {
                    combined_trade_history.push(trade_history_json(trade, tick.day));
                    if full_artifacts {
                        own_trade_rows.push(trade_history_json(trade, tick.day));
                    }
                }
            }
            if full_artifacts {
                orders_flat.extend(symbol_orders);
            }

            if !symbol_own_trades.is_empty() {
                own_trade_count += symbol_own_trades.len();
                own_trades_tick.insert(product.clone(), symbol_own_trades);
            }
            if !remaining_market.is_empty() {
                market_trades_next.insert(product.clone(), remaining_market);
            }
        }

        let algorithm_logs = truncate_logs(&tick_result.stdout);
        let sandbox_log = limit_messages.join("\n");

        let mut pnl_by_product = IndexMap::with_capacity(dataset.products.len());
        let mut mark_prices = IndexMap::with_capacity(dataset.products.len());
        for product in &dataset.products {
            let snapshot = tick.products.get(product);
            if let Some(stable_mark) = resolve_stable_mark(snapshot) {
                last_stable_mark_by_product.insert(product.clone(), stable_mark);
            }
            let mark_price =
                resolve_mark_price(snapshot, last_stable_mark_by_product.get(product).copied());
            if let Some(price) = mark_price {
                mark_prices.insert(product.clone(), price);
            }
            let mark_to_market = mark_price
                .map(|price| position.get(product).copied().unwrap_or(0) as f64 * price)
                .unwrap_or(0.0);
            let pnl = cash_by_product.get(product).copied().unwrap_or(0.0) + mark_to_market;
            pnl_by_product.insert(product.clone(), pnl);

            if need_submission_log {
                activity_rows.push(format_activity_row(
                    tick, product, snapshot, mark_price, pnl,
                ));
            }
        }

        final_pnl_total = pnl_by_product.values().sum();
        final_pnl_by_product = pnl_by_product.clone();

        if need_submission_log {
            sandbox_rows.push(object(vec![
                ("day", tick.day.map(json_i64).unwrap_or(Value::Null)),
                ("timestamp", json_i64(tick.timestamp)),
                ("sandboxLog", Value::String(sandbox_log.clone())),
                ("lambdaLog", Value::String(algorithm_logs.clone())),
            ]));
        }

        if write_bundle {
            pnl_series.push(object(vec![
                ("timestamp", json_i64(tick.timestamp)),
                ("total", json_f64(final_pnl_total)?),
                (
                    "by_product",
                    index_object(&indexmap_f64_to_json(&pnl_by_product)?),
                ),
            ]));

            if full_artifacts {
                timeline.push(build_timeline_row(
                    tick,
                    &orders_flat,
                    &own_trades_tick,
                    &market_trades_next,
                    &position,
                    &mark_prices,
                    &pnl_by_product,
                    final_pnl_total,
                    &sandbox_log,
                    &algorithm_logs,
                    tick_result.conversions,
                    &trader_data,
                )?);
            }
        }

        own_trades_prev = own_trades_tick;
        market_trades_prev = market_trades_next;
    }

    let metrics = RunMetrics {
        run_id: run_id.clone(),
        dataset_id: dataset.dataset_id.clone(),
        dataset_path: recorded_dataset_path.clone(),
        trader_path: recorded_trader_path.clone(),
        day: request.day,
        matching: request.matching.clone(),
        tick_count,
        own_trade_count,
        tick_timeout_count,
        max_tick_ms,
        trader_data_truncated_count,
        final_pnl_total,
        final_pnl_by_product: final_pnl_by_product.clone(),
        generated_at: metrics_generated_at.clone(),
    };

    let metrics_value = metrics_json_value(&metrics)?;
    let result_value = object(vec![
        ("run_id", Value::String(run_id.clone())),
        ("run_dir", Value::String(display_path(&run_dir))),
        ("metrics", metrics_value.clone()),
    ]);
    let result_json = sorted_json_bytes(&result_value)?;

    let artifacts = if need_submission_log || request.write_metrics || write_bundle {
        let bundle_value = object(vec![
            (
                "run",
                object(vec![
                    ("run_id", Value::String(run_id.clone())),
                    ("dataset_id", Value::String(dataset.dataset_id.clone())),
                    ("dataset_path", Value::String(recorded_dataset_path)),
                    ("trader_path", Value::String(recorded_trader_path)),
                    ("day", request.day.map(json_i64).unwrap_or(Value::Null)),
                    ("matching", matching_json_value(&request.matching)?),
                    ("generated_at", Value::String(bundle_generated_at.clone())),
                ]),
            ),
            (
                "products",
                Value::Array(
                    dataset
                        .products
                        .iter()
                        .cloned()
                        .map(Value::String)
                        .collect(),
                ),
            ),
            (
                "timeline",
                Value::Array(if full_artifacts { timeline } else { Vec::new() }),
            ),
            (
                "pnl_series",
                Value::Array(if write_bundle { pnl_series } else { Vec::new() }),
            ),
        ]);
        let bundle_json = if write_bundle {
            sorted_json_bytes(&bundle_value)?
        } else {
            Vec::new()
        };
        let metrics_json = if full_artifacts || request.write_metrics {
            sorted_json_bytes(&metrics_value)?
        } else {
            Vec::new()
        };
        let activity_csv = if full_artifacts {
            build_lines_bytes(&activity_rows)
        } else {
            Vec::new()
        };
        let submission_log = if need_submission_log {
            build_submission_log(
                &run_id,
                &activity_rows,
                &sandbox_rows,
                &combined_trade_history,
            )?
        } else {
            Vec::new()
        };
        let pnl_by_product_csv = if full_artifacts {
            build_pnl_csv(&dataset.products, &bundle_value)?
        } else {
            Vec::new()
        };
        let combined_log = if full_artifacts {
            build_combined_log(&sandbox_rows, &activity_rows, &combined_trade_history)?
        } else {
            Vec::new()
        };
        let trades_csv = if full_artifacts {
            build_trades_csv(&own_trade_rows)?
        } else {
            Vec::new()
        };
        let artifact_set = ArtifactSet {
            metrics_json,
            bundle_json,
            submission_log,
            activity_csv,
            pnl_by_product_csv,
            combined_log,
            trades_csv,
        };

        if request.persist {
            write_artifacts(&run_dir, &artifact_set)?;
        } else if request.write_bundle && request.write_metrics {
            write_metrics_and_bundle(&run_dir, &artifact_set)?;
        } else if request.write_submission_log && request.write_metrics {
            write_metrics_and_submission_log(&run_dir, &artifact_set)?;
        } else if request.write_bundle {
            write_bundle_only(&run_dir, &artifact_set)?;
        } else if request.write_metrics {
            write_metrics_only(&run_dir, &artifact_set)?;
        } else if request.write_submission_log {
            write_submission_log_only(&run_dir, &artifact_set)?;
        }

        Some(artifact_set)
    } else {
        None
    };

    Ok(RunOutput {
        run_id,
        run_dir,
        metrics,
        result_json,
        artifacts,
    })
}

fn resolve_run_id(request: &RunRequest) -> Result<String> {
    if let Some(run_id) = &request.metadata_overrides.run_id {
        return Ok(run_id.clone());
    }
    if let Some(run_id) = &request.run_id {
        return Ok(run_id.clone());
    }
    Ok(now_utc_iso()?.replace(':', "-"))
}

fn resolve_generated_at(overrides: &MetadataOverrides) -> Result<String> {
    if let Some(value) = &overrides.generated_at {
        return Ok(value.clone());
    }
    now_utc_iso()
}

fn now_utc_iso() -> Result<String> {
    let format = format_description::parse("[year]-[month]-[day]T[hour]:[minute]:[second]+00:00")?;
    Ok(OffsetDateTime::now_utc().format(&format)?)
}

fn snapshot_to_book(
    snapshot: Option<&crate::model::ProductSnapshot>,
    bids: bool,
) -> Vec<BookLevel> {
    let mut out = Vec::new();
    if let Some(snapshot) = snapshot {
        let levels = if bids { &snapshot.bids } else { &snapshot.asks };
        out.reserve(levels.len());
        for level in levels {
            out.push(BookLevel {
                price: level.price,
                volume: level.volume,
            });
        }
        if bids {
            out.sort_by(|a, b| b.price.cmp(&a.price));
        } else {
            out.sort_by(|a, b| a.price.cmp(&b.price));
        }
    }
    out
}

fn enforce_position_limits(
    position: &IndexMap<String, i64>,
    orders_by_symbol: IndexMap<String, Vec<Order>>,
) -> (IndexMap<String, Vec<Order>>, Vec<String>) {
    let mut filtered = IndexMap::new();
    let mut messages = Vec::new();

    for (symbol, orders) in orders_by_symbol {
        let product_position = position.get(&symbol).copied().unwrap_or(0);
        let total_long: i64 = orders.iter().map(|order| order.quantity.max(0)).sum();
        let total_short: i64 = orders.iter().map(|order| (-order.quantity).max(0)).sum();
        let limit = position_limit(&symbol);

        if product_position + total_long > limit || product_position - total_short < -limit {
            messages.push(format!(
                "Orders for product {symbol} exceeded limit {limit}; product orders canceled for this tick"
            ));
            continue;
        }

        filtered.insert(symbol, orders);
    }

    (filtered, messages)
}

fn match_orders_for_symbol(
    symbol: &str,
    orders: Vec<Order>,
    bids: &mut [BookLevel],
    asks: &mut [BookLevel],
    market_trades: &[crate::model::MarketTrade],
    position: &mut IndexMap<String, i64>,
    cash_by_product: &mut IndexMap<String, f64>,
    timestamp: i64,
    config: &MatchingConfig,
    record_orders: bool,
) -> (Vec<Trade>, Vec<Trade>, Vec<FlatOrderRow>) {
    let mut own_trades = Vec::new();
    let mut order_rows = Vec::new();
    let best_bid = bids
        .iter()
        .filter(|level| level.volume > 0)
        .map(|level| level.price)
        .max();
    let best_ask = asks
        .iter()
        .filter(|level| level.volume > 0)
        .map(|level| level.price)
        .min();
    let mut market_available: Vec<Trade> = market_trades
        .iter()
        .filter(|trade| !market_trade_duplicates_touch(trade, best_bid, best_ask))
        .map(|trade| Trade {
            symbol: symbol.to_string(),
            price: trade.price,
            quantity: queue_penetration_available(trade.quantity, config.queue_penetration),
            buyer: trade.buyer.clone(),
            seller: trade.seller.clone(),
            timestamp: if trade.timestamp == 0 {
                timestamp
            } else {
                trade.timestamp
            },
        })
        .collect();
    let mut buy_queue_remaining: HashMap<i64, i64> = bids
        .iter()
        .filter(|level| level.volume > 0)
        .map(|level| (level.price, level.volume))
        .collect();
    let mut sell_queue_remaining: HashMap<i64, i64> = asks
        .iter()
        .filter(|level| level.volume > 0)
        .map(|level| (level.price, level.volume))
        .collect();

    for order in orders {
        let mut remaining = order.quantity;
        if record_orders {
            order_rows.push(FlatOrderRow {
                symbol: order.symbol.clone(),
                price: order.price,
                quantity: order.quantity,
            });
        }

        if remaining > 0 {
            for level in asks.iter_mut() {
                if remaining <= 0 {
                    break;
                }
                if level.price > order.price || level.volume <= 0 {
                    continue;
                }
                let fill = remaining.min(level.volume);
                let trade_price =
                    slippage_adjusted_price(level.price, true, config.price_slippage_bps);
                own_trades.push(Trade {
                    symbol: symbol.to_string(),
                    price: trade_price,
                    quantity: fill,
                    buyer: "SUBMISSION".to_string(),
                    seller: String::new(),
                    timestamp,
                });
                adjust_position(position, symbol, fill);
                adjust_cash(cash_by_product, symbol, -(trade_price as f64 * fill as f64));
                level.volume -= fill;
                remaining -= fill;
            }
        } else if remaining < 0 {
            for level in bids.iter_mut() {
                if remaining >= 0 {
                    break;
                }
                if level.price < order.price || level.volume <= 0 {
                    continue;
                }
                let fill = (-remaining).min(level.volume);
                let trade_price =
                    slippage_adjusted_price(level.price, false, config.price_slippage_bps);
                own_trades.push(Trade {
                    symbol: symbol.to_string(),
                    price: trade_price,
                    quantity: fill,
                    buyer: String::new(),
                    seller: "SUBMISSION".to_string(),
                    timestamp,
                });
                adjust_position(position, symbol, -fill);
                adjust_cash(cash_by_product, symbol, trade_price as f64 * fill as f64);
                level.volume -= fill;
                remaining += fill;
            }
        }

        if remaining != 0 && !config.mode_is_none() {
            for trade in &mut market_available {
                if remaining == 0 {
                    break;
                }
                if trade.quantity <= 0 {
                    continue;
                }
                if !eligible_trade_price(
                    order.price,
                    trade.price,
                    remaining,
                    &config.trade_match_mode,
                ) {
                    continue;
                }
                if remaining > 0 && trade.price == order.price {
                    if let Some(ahead) = buy_queue_remaining.get_mut(&order.price) {
                        let consumed = trade.quantity.min(*ahead);
                        trade.quantity -= consumed;
                        *ahead -= consumed;
                        if *ahead <= 0 {
                            buy_queue_remaining.remove(&order.price);
                        }
                    }
                } else if remaining < 0 && trade.price == order.price {
                    if let Some(ahead) = sell_queue_remaining.get_mut(&order.price) {
                        let consumed = trade.quantity.min(*ahead);
                        trade.quantity -= consumed;
                        *ahead -= consumed;
                        if *ahead <= 0 {
                            sell_queue_remaining.remove(&order.price);
                        }
                    }
                }
                if trade.quantity <= 0 {
                    continue;
                }

                let fill = remaining.abs().min(trade.quantity);
                let execution_price =
                    slippage_adjusted_price(order.price, remaining > 0, config.price_slippage_bps);

                if remaining > 0 {
                    own_trades.push(Trade {
                        symbol: symbol.to_string(),
                        price: execution_price,
                        quantity: fill,
                        buyer: "SUBMISSION".to_string(),
                        seller: trade.seller.clone(),
                        timestamp,
                    });
                    adjust_position(position, symbol, fill);
                    adjust_cash(
                        cash_by_product,
                        symbol,
                        -(execution_price as f64 * fill as f64),
                    );
                    remaining -= fill;
                } else {
                    own_trades.push(Trade {
                        symbol: symbol.to_string(),
                        price: execution_price,
                        quantity: fill,
                        buyer: trade.buyer.clone(),
                        seller: "SUBMISSION".to_string(),
                        timestamp,
                    });
                    adjust_position(position, symbol, -fill);
                    adjust_cash(
                        cash_by_product,
                        symbol,
                        execution_price as f64 * fill as f64,
                    );
                    remaining += fill;
                }

                trade.quantity -= fill;
            }
        }
    }

    let remaining_market = market_available
        .into_iter()
        .filter(|trade| trade.quantity > 0)
        .collect();
    (own_trades, remaining_market, order_rows)
}

#[cfg(test)]
fn match_orders_for_symbol_raw_csv_tape(
    symbol: &str,
    orders: Vec<Order>,
    bids: &mut [BookLevel],
    asks: &mut [BookLevel],
    market_trades: &[crate::model::MarketTrade],
    position: &mut IndexMap<String, i64>,
    cash_by_product: &mut IndexMap<String, f64>,
    timestamp: i64,
    config: &MatchingConfig,
    record_orders: bool,
) -> (Vec<Trade>, Vec<Trade>, Vec<FlatOrderRow>) {
    match_orders_with_hidden_takers(
        symbol,
        orders,
        bids,
        asks,
        market_trades,
        position,
        cash_by_product,
        timestamp,
        config,
        record_orders,
        None,
    )
}

// Replays one product for one tick against the recorded tape. With `hidden`, a recorded taker
// goes on past the price it printed at, as far as its limit, once the quotes in between are
// gone; and a taker may arrive on a side the bots left empty. See hidden.rs.
#[allow(clippy::too_many_arguments)]
fn match_orders_with_hidden_takers(
    symbol: &str,
    orders: Vec<Order>,
    bids: &mut [BookLevel],
    asks: &mut [BookLevel],
    market_trades: &[crate::model::MarketTrade],
    position: &mut IndexMap<String, i64>,
    cash_by_product: &mut IndexMap<String, f64>,
    timestamp: i64,
    config: &MatchingConfig,
    record_orders: bool,
    hidden: Option<&HiddenTick>,
) -> (Vec<Trade>, Vec<Trade>, Vec<FlatOrderRow>) {
    // The bots' touch before the trader's own orders take from it.
    let best_bid = bids.iter().find(|level| level.volume > 0).map(|level| (level.price, level.volume));
    let best_ask = asks.iter().find(|level| level.volume > 0).map(|level| (level.price, level.volume));
    let (touch_bid, touch_ask) = (best_bid.map(|(price, _)| price), best_ask.map(|(price, _)| price));
    // How much the trader's own orders took from the bots' asks / bids this tick. Only that much
    // of a recorded taker's order can find its quotes gone.
    let (mut asks_taken, mut bids_taken) = (0_i64, 0_i64);
    let mut own_trades = Vec::new();
    let mut public_market_trades = Vec::new();
    let mut order_rows = Vec::new();
    let mut resting_bids = Vec::new();
    let mut resting_asks = Vec::new();

    for order in orders {
        let mut remaining = order.quantity;
        if record_orders {
            order_rows.push(FlatOrderRow {
                symbol: order.symbol.clone(),
                price: order.price,
                quantity: order.quantity,
            });
        }

        if remaining > 0 {
            for level in asks.iter_mut() {
                if remaining <= 0 {
                    break;
                }
                if level.price > order.price || level.volume <= 0 {
                    continue;
                }
                let fill = remaining.min(level.volume);
                let trade_price =
                    slippage_adjusted_price(level.price, true, config.price_slippage_bps);
                own_trades.push(Trade {
                    symbol: symbol.to_string(),
                    price: trade_price,
                    quantity: fill,
                    buyer: "SUBMISSION".to_string(),
                    seller: String::new(),
                    timestamp,
                });
                adjust_position(position, symbol, fill);
                adjust_cash(cash_by_product, symbol, -(trade_price as f64 * fill as f64));
                level.volume -= fill;
                remaining -= fill;
                asks_taken += fill;
            }
            if remaining > 0 {
                resting_bids.push(RestingSubmissionOrder {
                    price: order.price,
                    quantity: remaining,
                });
            }
        } else if remaining < 0 {
            for level in bids.iter_mut() {
                if remaining >= 0 {
                    break;
                }
                if level.price < order.price || level.volume <= 0 {
                    continue;
                }
                let fill = (-remaining).min(level.volume);
                let trade_price =
                    slippage_adjusted_price(level.price, false, config.price_slippage_bps);
                own_trades.push(Trade {
                    symbol: symbol.to_string(),
                    price: trade_price,
                    quantity: fill,
                    buyer: String::new(),
                    seller: "SUBMISSION".to_string(),
                    timestamp,
                });
                adjust_position(position, symbol, -fill);
                adjust_cash(cash_by_product, symbol, trade_price as f64 * fill as f64);
                level.volume -= fill;
                remaining += fill;
                bids_taken += fill;
            }
            if remaining < 0 {
                resting_asks.push(RestingSubmissionOrder {
                    price: order.price,
                    quantity: -remaining,
                });
            }
        }
    }

    // What the trader is told about a recorded trade on the next tick:
    //   exchange  the part that still traded between the bots, i.e. all of it except what the
    //             trader's own quotes absorbed (that part is in the trader's own trades instead).
    //             Where the trader took the quotes the taker traded with, the displaced part is
    //             reported at the price it went on to, or not at all, as hidden.rs says for
    //             that taker; a taker it says nothing about is reported as recorded.
    //   full      all of it, whatever the trader absorbed
    //   residual  only the part that matched neither the bots' quotes nor the trader's
    let report_mode = config.raw_csv_market_trades.as_str();

    for trade in market_trades {
        if trade.quantity <= 0 {
            continue;
        }
        let trade_timestamp = if trade.timestamp == 0 {
            timestamp
        } else {
            trade.timestamp
        };
        let mut synthetic_bid_remaining = trade.quantity;
        let mut synthetic_ask_remaining = trade.quantity;
        // A trade printed at the bots' ask was a buyer taking, at their bid a seller taking.
        let (mut sell_limit, mut buy_limit) = (trade.price, trade.price);
        let own_fills_before = own_trades.len();
        let taker_buys = touch_ask.is_some_and(|ask| trade.price >= ask);
        let taker_sells = !taker_buys && touch_bid.is_some_and(|bid| trade.price <= bid);
        let behaviour = match hidden {
            Some(hidden) if taker_buys => {
                let whole_level = best_ask.is_some_and(|(_, volume)| trade.quantity >= volume);
                hidden.displaced(&trade.buyer, true, whole_level)
            }
            Some(hidden) if taker_sells => {
                let whole_level = best_bid.is_some_and(|(_, volume)| trade.quantity >= volume);
                hidden.displaced(&trade.seller, false, whole_level)
            }
            _ => Displaced::AsRecorded,
        };
        if let (Displaced::GoesOn, Some(hidden)) = (behaviour, hidden) {
            if taker_buys && asks_taken > 0 {
                buy_limit = buy_limit.max(hidden.buy_limit());
            } else if taker_sells && bids_taken > 0 {
                sell_limit = sell_limit.min(hidden.sell_limit());
            }
        }
        let bot_volumes_before: Vec<i64> = if taker_buys {
            asks.iter().map(|level| level.volume).collect()
        } else {
            bids.iter().map(|level| level.volume).collect()
        };

        sweep_synthetic_sell_into_liquidity(
            symbol,
            sell_limit,
            &mut synthetic_ask_remaining,
            bids,
            &mut resting_bids,
            position,
            cash_by_product,
            &mut own_trades,
            trade_timestamp,
            &trade.seller,
            config.price_slippage_bps,
        );
        sweep_synthetic_buy_into_liquidity(
            symbol,
            buy_limit,
            &mut synthetic_bid_remaining,
            asks,
            &mut resting_asks,
            position,
            cash_by_product,
            &mut own_trades,
            trade_timestamp,
            &trade.buyer,
            config.price_slippage_bps,
        );

        let absorbed: i64 = own_trades[own_fills_before..].iter().map(|own| own.quantity).sum();
        // Bot quotes beyond the recorded price that the taker went on to. This and the count of
        // what the trader displaced are kept whatever the trader is told, so that fills do not
        // depend on the reporting mode.
        let mut went_on: Vec<(i64, i64)> = Vec::new();
        let mut displaced_and_dropped = 0;
        if taker_buys || taker_sells {
            let levels: &[BookLevel] = if taker_buys { asks } else { bids };
            for (level, before) in levels.iter().zip(&bot_volumes_before) {
                let beyond = if taker_buys { level.price > trade.price } else { level.price < trade.price };
                if beyond && before - level.volume > 0 {
                    went_on.push((level.price, before - level.volume));
                }
            }
            let taken = if taker_buys { &mut asks_taken } else { &mut bids_taken };
            if behaviour != Displaced::AsRecorded {
                let unmatched = if taker_buys { synthetic_bid_remaining } else { synthetic_ask_remaining };
                displaced_and_dropped = unmatched.min(*taken);
            }
            let moved: i64 = went_on.iter().map(|(_, quantity)| quantity).sum();
            *taken = (*taken - displaced_and_dropped - moved).max(0);
        }
        let moved: i64 = went_on.iter().map(|(_, quantity)| quantity).sum();
        let public_quantity = match report_mode {
            "full" => trade.quantity,
            "exchange" => (trade.quantity - absorbed - moved - displaced_and_dropped).max(0),
            _ => synthetic_bid_remaining.min(synthetic_ask_remaining),
        };
        let went_on = if report_mode == "exchange" { went_on } else { Vec::new() };
        for (price, quantity) in went_on {
            public_market_trades.push(Trade {
                symbol: symbol.to_string(),
                price,
                quantity,
                buyer: trade.buyer.clone(),
                seller: trade.seller.clone(),
                timestamp: trade_timestamp,
            });
        }
        if public_quantity > 0 {
            public_market_trades.push(Trade {
                symbol: symbol.to_string(),
                price: trade.price,
                quantity: public_quantity,
                buyer: trade.buyer.clone(),
                seller: trade.seller.clone(),
                timestamp: trade_timestamp,
            });
        }
    }

    // Takers that arrive while the bots quote nothing on their side. Nobody else is there to
    // trade with, so they leave no print unless they find the trader's quote.
    if let Some(hidden) = hidden {
        if touch_ask.is_none() {
            if let Some(mut quantity) = hidden.empty_side_arrival(symbol, timestamp, true) {
                sweep_synthetic_buy_into_liquidity(
                    symbol,
                    hidden.buy_limit(),
                    &mut quantity,
                    asks,
                    &mut resting_asks,
                    position,
                    cash_by_product,
                    &mut own_trades,
                    timestamp,
                    "",
                    config.price_slippage_bps,
                );
            }
        }
        if touch_bid.is_none() {
            if let Some(mut quantity) = hidden.empty_side_arrival(symbol, timestamp, false) {
                sweep_synthetic_sell_into_liquidity(
                    symbol,
                    hidden.sell_limit(),
                    &mut quantity,
                    bids,
                    &mut resting_bids,
                    position,
                    cash_by_product,
                    &mut own_trades,
                    timestamp,
                    "",
                    config.price_slippage_bps,
                );
            }
        }
    }

    (own_trades, public_market_trades, order_rows)
}

#[derive(Clone, Copy)]
enum RestingBidSource {
    Visible(usize),
    Submission(usize),
}

#[derive(Clone, Copy)]
enum RestingAskSource {
    Visible(usize),
    Submission(usize),
}

fn sweep_synthetic_sell_into_liquidity(
    symbol: &str,
    trade_price: i64,
    synthetic_remaining: &mut i64,
    bids: &mut [BookLevel],
    resting_bids: &mut [RestingSubmissionOrder],
    position: &mut IndexMap<String, i64>,
    cash_by_product: &mut IndexMap<String, f64>,
    own_trades: &mut Vec<Trade>,
    timestamp: i64,
    counterparty_seller: &str,
    slippage_bps: f64,
) {
    while *synthetic_remaining > 0 {
        let Some(source) = best_bid_liquidity_source(bids, resting_bids, trade_price) else {
            break;
        };
        match source {
            RestingBidSource::Visible(index) => {
                let fill = (*synthetic_remaining).min(bids[index].volume);
                bids[index].volume -= fill;
                *synthetic_remaining -= fill;
            }
            RestingBidSource::Submission(index) => {
                let fill = (*synthetic_remaining).min(resting_bids[index].quantity);
                let execution_price =
                    slippage_adjusted_price(resting_bids[index].price, true, slippage_bps);
                own_trades.push(Trade {
                    symbol: symbol.to_string(),
                    price: execution_price,
                    quantity: fill,
                    buyer: "SUBMISSION".to_string(),
                    seller: counterparty_seller.to_string(),
                    timestamp,
                });
                adjust_position(position, symbol, fill);
                adjust_cash(
                    cash_by_product,
                    symbol,
                    -(execution_price as f64 * fill as f64),
                );
                resting_bids[index].quantity -= fill;
                *synthetic_remaining -= fill;
            }
        }
    }
}

fn sweep_synthetic_buy_into_liquidity(
    symbol: &str,
    trade_price: i64,
    synthetic_remaining: &mut i64,
    asks: &mut [BookLevel],
    resting_asks: &mut [RestingSubmissionOrder],
    position: &mut IndexMap<String, i64>,
    cash_by_product: &mut IndexMap<String, f64>,
    own_trades: &mut Vec<Trade>,
    timestamp: i64,
    counterparty_buyer: &str,
    slippage_bps: f64,
) {
    while *synthetic_remaining > 0 {
        let Some(source) = best_ask_liquidity_source(asks, resting_asks, trade_price) else {
            break;
        };
        match source {
            RestingAskSource::Visible(index) => {
                let fill = (*synthetic_remaining).min(asks[index].volume);
                asks[index].volume -= fill;
                *synthetic_remaining -= fill;
            }
            RestingAskSource::Submission(index) => {
                let fill = (*synthetic_remaining).min(resting_asks[index].quantity);
                let execution_price =
                    slippage_adjusted_price(resting_asks[index].price, false, slippage_bps);
                own_trades.push(Trade {
                    symbol: symbol.to_string(),
                    price: execution_price,
                    quantity: fill,
                    buyer: counterparty_buyer.to_string(),
                    seller: "SUBMISSION".to_string(),
                    timestamp,
                });
                adjust_position(position, symbol, -fill);
                adjust_cash(
                    cash_by_product,
                    symbol,
                    execution_price as f64 * fill as f64,
                );
                resting_asks[index].quantity -= fill;
                *synthetic_remaining -= fill;
            }
        }
    }
}

fn best_bid_liquidity_source(
    bids: &[BookLevel],
    resting_bids: &[RestingSubmissionOrder],
    min_price: i64,
) -> Option<RestingBidSource> {
    let visible = best_visible_bid_index(bids, min_price);
    let submission = best_resting_bid_index(resting_bids, min_price);
    match (visible, submission) {
        (Some(visible_index), Some(submission_index)) => {
            let visible_price = bids[visible_index].price;
            let submission_price = resting_bids[submission_index].price;
            if visible_price >= submission_price {
                Some(RestingBidSource::Visible(visible_index))
            } else {
                Some(RestingBidSource::Submission(submission_index))
            }
        }
        (Some(index), None) => Some(RestingBidSource::Visible(index)),
        (None, Some(index)) => Some(RestingBidSource::Submission(index)),
        (None, None) => None,
    }
}

fn best_ask_liquidity_source(
    asks: &[BookLevel],
    resting_asks: &[RestingSubmissionOrder],
    max_price: i64,
) -> Option<RestingAskSource> {
    let visible = best_visible_ask_index(asks, max_price);
    let submission = best_resting_ask_index(resting_asks, max_price);
    match (visible, submission) {
        (Some(visible_index), Some(submission_index)) => {
            let visible_price = asks[visible_index].price;
            let submission_price = resting_asks[submission_index].price;
            if visible_price <= submission_price {
                Some(RestingAskSource::Visible(visible_index))
            } else {
                Some(RestingAskSource::Submission(submission_index))
            }
        }
        (Some(index), None) => Some(RestingAskSource::Visible(index)),
        (None, Some(index)) => Some(RestingAskSource::Submission(index)),
        (None, None) => None,
    }
}

fn best_visible_bid_index(bids: &[BookLevel], min_price: i64) -> Option<usize> {
    bids.iter()
        .enumerate()
        .find(|(_, level)| level.volume > 0 && level.price >= min_price)
        .map(|(index, _)| index)
}

fn best_visible_ask_index(asks: &[BookLevel], max_price: i64) -> Option<usize> {
    asks.iter()
        .enumerate()
        .find(|(_, level)| level.volume > 0 && level.price <= max_price)
        .map(|(index, _)| index)
}

fn best_resting_bid_index(
    resting_bids: &[RestingSubmissionOrder],
    min_price: i64,
) -> Option<usize> {
    let mut best = None;
    let mut best_price = i64::MIN;
    for (index, order) in resting_bids.iter().enumerate() {
        if order.quantity <= 0 || order.price < min_price {
            continue;
        }
        if best.is_none() || order.price > best_price {
            best = Some(index);
            best_price = order.price;
        }
    }
    best
}

fn best_resting_ask_index(
    resting_asks: &[RestingSubmissionOrder],
    max_price: i64,
) -> Option<usize> {
    let mut best = None;
    let mut best_price = i64::MAX;
    for (index, order) in resting_asks.iter().enumerate() {
        if order.quantity <= 0 || order.price > max_price {
            continue;
        }
        if best.is_none() || order.price < best_price {
            best = Some(index);
            best_price = order.price;
        }
    }
    best
}

fn market_trade_duplicates_touch(
    trade: &crate::model::MarketTrade,
    best_bid: Option<i64>,
    best_ask: Option<i64>,
) -> bool {
    if trade.buyer == "SUBMISSION" {
        if let Some(best_ask) = best_ask {
            if trade.price >= best_ask {
                return true;
            }
        }
    }
    if trade.seller == "SUBMISSION" {
        if let Some(best_bid) = best_bid {
            if trade.price <= best_bid {
                return true;
            }
        }
    }
    false
}

fn queue_penetration_available(quantity: i64, queue_penetration: f64) -> i64 {
    let raw = quantity as f64 * queue_penetration.max(0.0);
    let mut available = python_round_to_i64(raw);
    if quantity > 0 && queue_penetration > 0.0 && available == 0 {
        available = 1;
    }
    available.max(0)
}

fn eligible_trade_price(order_price: i64, trade_price: i64, quantity: i64, mode: &str) -> bool {
    if mode == "none" {
        return false;
    }
    if quantity > 0 {
        if mode == "all" {
            return trade_price <= order_price;
        }
        return trade_price < order_price;
    }
    if quantity < 0 {
        if mode == "all" {
            return trade_price >= order_price;
        }
        return trade_price > order_price;
    }
    false
}

fn slippage_adjusted_price(price: i64, is_buy: bool, bps: f64) -> i64 {
    if bps <= 0.0 {
        return price;
    }
    let factor = 1.0 + (bps / 10_000.0);
    let adjusted = if is_buy {
        price as f64 * factor
    } else {
        price as f64 / factor
    };
    python_round_to_i64(adjusted)
}

fn python_round_to_i64(value: f64) -> i64 {
    value.round_ties_even() as i64
}

fn python_round_to_digits(value: f64, digits: i32) -> f64 {
    let factor = 10_f64.powi(digits);
    (value * factor).round_ties_even() / factor
}

fn adjust_position(position: &mut IndexMap<String, i64>, symbol: &str, delta: i64) {
    let entry = position.entry(symbol.to_string()).or_insert(0);
    *entry += delta;
}

fn adjust_cash(cash_by_product: &mut IndexMap<String, f64>, symbol: &str, delta: f64) {
    let entry = cash_by_product.entry(symbol.to_string()).or_insert(0.0);
    *entry += delta;
}

fn truncate_logs(raw: &str) -> String {
    let trimmed = raw.trim_end();
    let mut out = String::new();
    for (idx, ch) in trimmed.chars().enumerate() {
        if idx >= LOG_CHAR_LIMIT {
            break;
        }
        out.push(ch);
    }
    out
}

fn resolve_stable_mark(snapshot: Option<&crate::model::ProductSnapshot>) -> Option<f64> {
    let Some(snapshot) = snapshot else {
        return None;
    };

    let best_bid = snapshot.bids.first().map(|level| level.price as f64);
    let best_ask = snapshot.asks.first().map(|level| level.price as f64);
    let positive_mid = snapshot.mid_price.filter(|price| *price > 0.0);

    match (best_bid, best_ask) {
        (Some(bid), Some(ask)) => positive_mid.or(Some((bid + ask) / 2.0)),
        _ => None,
    }
}

fn resolve_mark_price(
    snapshot: Option<&crate::model::ProductSnapshot>,
    previous_stable_mark: Option<f64>,
) -> Option<f64> {
    if let Some(stable_mark) = resolve_stable_mark(snapshot) {
        return Some(stable_mark);
    }

    let Some(snapshot) = snapshot else {
        return previous_stable_mark;
    };

    let positive_mid = snapshot.mid_price.filter(|price| *price > 0.0);
    let best_bid = snapshot.bids.first().map(|level| level.price as f64);
    let best_ask = snapshot.asks.first().map(|level| level.price as f64);

    if previous_stable_mark.is_some() {
        previous_stable_mark
    } else {
        positive_mid.or(best_bid).or(best_ask)
    }
}

fn build_timeline_row(
    tick: &TickSnapshot,
    orders_flat: &[FlatOrderRow],
    own_trades_tick: &IndexMap<String, Vec<Trade>>,
    market_trades_next: &IndexMap<String, Vec<Trade>>,
    position: &IndexMap<String, i64>,
    mark_prices: &IndexMap<String, f64>,
    pnl_by_product: &IndexMap<String, f64>,
    pnl_total: f64,
    sandbox_log: &str,
    algorithm_logs: &str,
    conversions: i64,
    trader_data: &str,
) -> Result<Value> {
    let mut products = IndexMap::new();
    for (product, snapshot) in &tick.products {
        products.insert(
            product.clone(),
            object(vec![
                (
                    "bids",
                    Value::Array(
                        snapshot
                            .bids
                            .iter()
                            .map(|level| {
                                object(vec![
                                    ("price", json_i64(level.price)),
                                    ("volume", json_i64(level.volume)),
                                ])
                            })
                            .collect(),
                    ),
                ),
                (
                    "asks",
                    Value::Array(
                        snapshot
                            .asks
                            .iter()
                            .map(|level| {
                                object(vec![
                                    ("price", json_i64(level.price)),
                                    ("volume", json_i64(level.volume)),
                                ])
                            })
                            .collect(),
                    ),
                ),
                (
                    "mid_price",
                    mark_prices
                        .get(product)
                        .copied()
                        .map(json_f64)
                        .transpose()?
                        .unwrap_or(Value::Null),
                ),
            ]),
        );
    }

    let own_trades = own_trades_tick
        .values()
        .flat_map(|rows| rows.iter())
        .map(trade_json)
        .collect();
    let market_trades = market_trades_next
        .values()
        .flat_map(|rows| rows.iter())
        .map(trade_json)
        .collect();

    Ok(object(vec![
        ("timestamp", json_i64(tick.timestamp)),
        ("day", tick.day.map(json_i64).unwrap_or(Value::Null)),
        ("products", index_object(&products)),
        (
            "orders",
            Value::Array(
                orders_flat
                    .iter()
                    .map(|row| {
                        object(vec![
                            ("symbol", Value::String(row.symbol.clone())),
                            ("price", json_i64(row.price)),
                            ("quantity", json_i64(row.quantity)),
                        ])
                    })
                    .collect(),
            ),
        ),
        ("own_trades", Value::Array(own_trades)),
        ("market_trades", Value::Array(market_trades)),
        ("position", index_object(&indexmap_i64_to_json(position))),
        ("pnl_total", json_f64(pnl_total)?),
        (
            "pnl_by_product",
            index_object(&indexmap_f64_to_json(pnl_by_product)?),
        ),
        ("sandbox_logs", Value::String(sandbox_log.to_string())),
        ("algorithm_logs", Value::String(algorithm_logs.to_string())),
        ("conversions", json_i64(conversions)),
        ("trader_data", Value::String(trader_data.to_string())),
    ]))
}

fn format_activity_row(
    tick: &TickSnapshot,
    product: &str,
    snapshot: Option<&crate::model::ProductSnapshot>,
    mark_price: Option<f64>,
    pnl: f64,
) -> String {
    let bid_prices: Vec<String> = snapshot
        .map(|row| {
            row.bids
                .iter()
                .map(|level| level.price.to_string())
                .collect()
        })
        .unwrap_or_default();
    let bid_volumes: Vec<String> = snapshot
        .map(|row| {
            row.bids
                .iter()
                .map(|level| level.volume.to_string())
                .collect()
        })
        .unwrap_or_default();
    let ask_prices: Vec<String> = snapshot
        .map(|row| {
            row.asks
                .iter()
                .map(|level| level.price.to_string())
                .collect()
        })
        .unwrap_or_default();
    let ask_volumes: Vec<String> = snapshot
        .map(|row| {
            row.asks
                .iter()
                .map(|level| level.volume.to_string())
                .collect()
        })
        .unwrap_or_default();
    let rounded_pnl = python_round_to_digits(pnl, 6);

    [
        tick.day.map(|value| value.to_string()).unwrap_or_default(),
        tick.timestamp.to_string(),
        product.to_string(),
        get_or_empty(&bid_prices, 0),
        get_or_empty(&bid_volumes, 0),
        get_or_empty(&bid_prices, 1),
        get_or_empty(&bid_volumes, 1),
        get_or_empty(&bid_prices, 2),
        get_or_empty(&bid_volumes, 2),
        get_or_empty(&ask_prices, 0),
        get_or_empty(&ask_volumes, 0),
        get_or_empty(&ask_prices, 1),
        get_or_empty(&ask_volumes, 1),
        get_or_empty(&ask_prices, 2),
        get_or_empty(&ask_volumes, 2),
        mark_price.map(python_float_string).unwrap_or_default(),
        python_float_string(rounded_pnl),
    ]
    .join(";")
}

fn get_or_empty(values: &[String], idx: usize) -> String {
    values.get(idx).cloned().unwrap_or_default()
}

fn build_lines_bytes(lines: &[String]) -> Vec<u8> {
    let mut out = lines.join("\n").into_bytes();
    out.push(b'\n');
    out
}

fn build_pnl_csv(products: &[String], bundle_value: &Value) -> Result<Vec<u8>> {
    let pnl_series = bundle_value
        .get("pnl_series")
        .and_then(Value::as_array)
        .context("bundle missing pnl_series")?;
    let mut lines = Vec::new();
    let mut header = vec!["timestamp".to_string(), "total".to_string()];
    header.extend(products.iter().cloned());
    lines.push(header.join(";"));

    for row in pnl_series {
        let timestamp = row
            .get("timestamp")
            .and_then(Value::as_i64)
            .context("pnl_series row missing timestamp")?;
        let total = row
            .get("total")
            .and_then(Value::as_f64)
            .context("pnl_series row missing total")?;
        let by_product = row
            .get("by_product")
            .and_then(Value::as_object)
            .context("pnl_series row missing by_product")?;
        let mut fields = vec![timestamp.to_string(), python_float_string(total)];
        for product in products {
            let value = by_product
                .get(product)
                .and_then(Value::as_f64)
                .unwrap_or(0.0);
            fields.push(python_float_string(value));
        }
        lines.push(fields.join(";"));
    }

    Ok(build_lines_bytes(&lines))
}

fn build_combined_log(
    sandbox_rows: &[Value],
    activity_rows: &[String],
    trade_history: &[Value],
) -> Result<Vec<u8>> {
    let mut out = String::new();
    out.push_str("Sandbox logs:\n");
    for row in sandbox_rows {
        out.push_str(&String::from_utf8(pretty_json_bytes(row)?)?);
    }
    out.push('\n');
    out.push_str("Activities log:\n");
    out.push_str(&activity_rows.join("\n"));
    out.push_str("\n\nTrade History:\n");
    out.push_str(&String::from_utf8(pretty_json_bytes(&Value::Array(
        trade_history.to_vec(),
    ))?)?);
    Ok(out.into_bytes())
}

fn build_submission_log(
    run_id: &str,
    activity_rows: &[String],
    sandbox_rows: &[Value],
    trade_history: &[Value],
) -> Result<Vec<u8>> {
    let payload = object(vec![
        ("submissionId", Value::String(run_id.to_string())),
        ("activitiesLog", Value::String(activity_rows.join("\n"))),
        ("logs", Value::Array(sandbox_rows.to_vec())),
        ("tradeHistory", Value::Array(trade_history.to_vec())),
    ]);
    Ok(pretty_json_bytes(&payload)?)
}

fn build_trades_csv(own_trade_rows: &[Value]) -> Result<Vec<u8>> {
    let mut lines = vec!["timestamp;buyer;seller;symbol;currency;price;quantity".to_string()];
    for row in own_trade_rows {
        let object = row
            .as_object()
            .context("trade row should be a JSON object")?;
        lines.push(
            [
                object
                    .get("timestamp")
                    .and_then(Value::as_i64)
                    .context("trade row missing timestamp")?
                    .to_string(),
                object
                    .get("buyer")
                    .and_then(Value::as_str)
                    .unwrap_or_default()
                    .to_string(),
                object
                    .get("seller")
                    .and_then(Value::as_str)
                    .unwrap_or_default()
                    .to_string(),
                object
                    .get("symbol")
                    .and_then(Value::as_str)
                    .unwrap_or_default()
                    .to_string(),
                object
                    .get("currency")
                    .and_then(Value::as_str)
                    .unwrap_or_default()
                    .to_string(),
                object
                    .get("price")
                    .and_then(Value::as_i64)
                    .context("trade row missing price")?
                    .to_string(),
                object
                    .get("quantity")
                    .and_then(Value::as_i64)
                    .context("trade row missing quantity")?
                    .to_string(),
            ]
            .join(";"),
        );
    }
    Ok(build_lines_bytes(&lines))
}

fn write_artifacts(run_dir: &Path, artifacts: &ArtifactSet) -> Result<()> {
    fs::write(run_dir.join("metrics.json"), &artifacts.metrics_json)?;
    fs::write(run_dir.join("bundle.json"), &artifacts.bundle_json)?;
    fs::write(run_dir.join("submission.log"), &artifacts.submission_log)?;
    fs::write(run_dir.join("activity.csv"), &artifacts.activity_csv)?;
    fs::write(
        run_dir.join("pnl_by_product.csv"),
        &artifacts.pnl_by_product_csv,
    )?;
    fs::write(run_dir.join("combined.log"), &artifacts.combined_log)?;
    fs::write(run_dir.join("trades.csv"), &artifacts.trades_csv)?;
    Ok(())
}

fn write_submission_log_only(run_dir: &Path, artifacts: &ArtifactSet) -> Result<()> {
    fs::write(run_dir.join("submission.log"), &artifacts.submission_log)?;
    Ok(())
}

fn write_bundle_only(run_dir: &Path, artifacts: &ArtifactSet) -> Result<()> {
    fs::write(run_dir.join("bundle.json"), &artifacts.bundle_json)?;
    Ok(())
}

fn write_metrics_and_bundle(run_dir: &Path, artifacts: &ArtifactSet) -> Result<()> {
    fs::write(run_dir.join("metrics.json"), &artifacts.metrics_json)?;
    fs::write(run_dir.join("bundle.json"), &artifacts.bundle_json)?;
    Ok(())
}

fn write_metrics_and_submission_log(run_dir: &Path, artifacts: &ArtifactSet) -> Result<()> {
    fs::write(run_dir.join("metrics.json"), &artifacts.metrics_json)?;
    fs::write(run_dir.join("submission.log"), &artifacts.submission_log)?;
    Ok(())
}

fn write_metrics_only(run_dir: &Path, artifacts: &ArtifactSet) -> Result<()> {
    fs::write(run_dir.join("metrics.json"), &artifacts.metrics_json)?;
    Ok(())
}

fn metrics_json_value(metrics: &RunMetrics) -> Result<Value> {
    Ok(object(vec![
        ("run_id", Value::String(metrics.run_id.clone())),
        ("dataset_id", Value::String(metrics.dataset_id.clone())),
        ("dataset_path", Value::String(metrics.dataset_path.clone())),
        ("trader_path", Value::String(metrics.trader_path.clone())),
        ("day", metrics.day.map(json_i64).unwrap_or(Value::Null)),
        ("matching", matching_json_value(&metrics.matching)?),
        ("tick_count", json_usize(metrics.tick_count)),
        ("own_trade_count", json_usize(metrics.own_trade_count)),
        ("tick_timeout_count", json_usize(metrics.tick_timeout_count)),
        ("max_tick_ms", json_f64(metrics.max_tick_ms)?),
        (
            "trader_data_truncated_count",
            json_usize(metrics.trader_data_truncated_count),
        ),
        ("final_pnl_total", json_f64(metrics.final_pnl_total)?),
        (
            "final_pnl_by_product",
            index_object(&indexmap_f64_to_json(&metrics.final_pnl_by_product)?),
        ),
        ("generated_at", Value::String(metrics.generated_at.clone())),
    ]))
}

fn matching_json_value(config: &MatchingConfig) -> Result<Value> {
    Ok(object(vec![
        (
            "trade_match_mode",
            Value::String(config.trade_match_mode.clone()),
        ),
        ("queue_penetration", json_f64(config.queue_penetration)?),
        ("price_slippage_bps", json_f64(config.price_slippage_bps)?),
        (
            "raw_csv_market_trades",
            Value::String(config.raw_csv_market_trades.clone()),
        ),
    ]))
}

fn trade_json(trade: &Trade) -> Value {
    object(vec![
        ("symbol", Value::String(trade.symbol.clone())),
        ("price", json_i64(trade.price)),
        ("quantity", json_i64(trade.quantity)),
        ("buyer", Value::String(trade.buyer.clone())),
        ("seller", Value::String(trade.seller.clone())),
        ("timestamp", json_i64(trade.timestamp)),
    ])
}

fn trade_history_json(trade: &Trade, day: Option<i64>) -> Value {
    object(vec![
        ("day", day.map(json_i64).unwrap_or(Value::Null)),
        ("timestamp", json_i64(trade.timestamp)),
        ("buyer", Value::String(trade.buyer.clone())),
        ("seller", Value::String(trade.seller.clone())),
        ("symbol", Value::String(trade.symbol.clone())),
        ("currency", Value::String("CREDITS".to_string())),
        ("price", json_i64(trade.price)),
        ("quantity", json_i64(trade.quantity)),
    ])
}

fn indexmap_i64_to_json(values: &IndexMap<String, i64>) -> IndexMap<String, Value> {
    let mut out = IndexMap::new();
    for (key, value) in values {
        out.insert(key.clone(), json_i64(*value));
    }
    out
}

fn indexmap_f64_to_json(values: &IndexMap<String, f64>) -> Result<IndexMap<String, Value>> {
    let mut out = IndexMap::new();
    for (key, value) in values {
        out.insert(key.clone(), json_f64(*value)?);
    }
    Ok(out)
}

#[cfg(test)]
mod tests {
    use super::{
        BookLevel, display_path, eligible_trade_price, enforce_position_limits,
        market_trade_duplicates_touch, match_orders_for_symbol,
        match_orders_for_symbol_raw_csv_tape, project_root, python_round_to_digits,
        python_round_to_i64, queue_penetration_available, run_backtest, slippage_adjusted_price,
        position_limit,
    };
    use crate::model::{
        MarketTrade, MatchingConfig, NormalizedDataset, ObservationState, Order, OrderBookLevel,
        ProductSnapshot, RunRequest, TickSnapshot,
    };
    use indexmap::IndexMap;
    use serde_json::Value;
    use std::fs;

    #[test]
    fn queue_penetration_uses_bankers_rounding() {
        assert_eq!(queue_penetration_available(5, 0.5), 2);
        assert_eq!(queue_penetration_available(3, 0.5), 2);
    }

    #[test]
    fn slippage_adjustment_matches_expected_rounding() {
        assert_eq!(slippage_adjusted_price(10005, true, 50.0), 10055);
        assert_eq!(slippage_adjusted_price(10005, false, 50.0), 9955);
    }

    #[test]
    fn trade_match_modes_follow_python_logic() {
        assert!(eligible_trade_price(100, 100, 1, "all"));
        assert!(!eligible_trade_price(100, 100, 1, "worse"));
        assert!(eligible_trade_price(100, 101, -1, "all"));
        assert!(!eligible_trade_price(100, 100, -1, "worse"));
    }

    #[test]
    fn market_trade_duplicate_filter_skips_touch_submission_rows() {
        let trade = MarketTrade {
            symbol: "PRODUCT_054532".to_string(),
            price: 100,
            quantity: 4,
            buyer: String::new(),
            seller: "SUBMISSION".to_string(),
            timestamp: 0,
        };
        assert!(market_trade_duplicates_touch(&trade, Some(100), Some(104)));

        let off_touch = MarketTrade {
            price: 101,
            ..trade
        };
        assert!(!market_trade_duplicates_touch(
            &off_touch,
            Some(100),
            Some(104)
        ));

        let through_ask = MarketTrade {
            price: 106,
            quantity: 4,
            buyer: "SUBMISSION".to_string(),
            seller: String::new(),
            timestamp: 0,
            symbol: "PRODUCT_054532".to_string(),
        };
        assert!(market_trade_duplicates_touch(
            &through_ask,
            Some(100),
            Some(104)
        ));
    }

    #[test]
    fn same_price_market_trade_respects_visible_queue_ahead() {
        let orders = vec![Order {
            symbol: "PRODUCT_054532".to_string(),
            price: 100,
            quantity: 4,
        }];
        let mut bids = vec![
            BookLevel {
                price: 100,
                volume: 5,
            },
            BookLevel {
                price: 99,
                volume: 7,
            },
        ];
        let mut asks = vec![BookLevel {
            price: 105,
            volume: 5,
        }];
        let market_trades = vec![MarketTrade {
            symbol: "PRODUCT_054532".to_string(),
            price: 100,
            quantity: 3,
            buyer: String::new(),
            seller: "BOT".to_string(),
            timestamp: 0,
        }];
        let mut position = IndexMap::new();
        let mut cash = IndexMap::new();
        let config = MatchingConfig::default();
        let (own_trades, remaining_market, order_rows) = match_orders_for_symbol(
            "PRODUCT_054532",
            orders,
            &mut bids,
            &mut asks,
            &market_trades,
            &mut position,
            &mut cash,
            0,
            &config,
            true,
        );

        assert!(own_trades.is_empty());
        assert!(remaining_market.is_empty());
        assert_eq!(order_rows.len(), 1);
        assert_eq!(order_rows[0].symbol, "PRODUCT_054532");
        assert_eq!(order_rows[0].price, 100);
        assert_eq!(order_rows[0].quantity, 4);
    }

    #[test]
    fn raw_csv_same_price_priority_prefers_visible_book_before_submission_remainder() {
        let orders = vec![Order {
            symbol: "PRODUCT_054532".to_string(),
            price: 100,
            quantity: 5,
        }];
        let mut bids = vec![BookLevel {
            price: 100,
            volume: 2,
        }];
        let mut asks = vec![BookLevel {
            price: 105,
            volume: 5,
        }];
        let market_trades = vec![MarketTrade {
            symbol: "PRODUCT_054532".to_string(),
            price: 100,
            quantity: 6,
            buyer: "BOT_BUYER".to_string(),
            seller: "BOT_SELLER".to_string(),
            timestamp: 0,
        }];
        let mut position = IndexMap::new();
        let mut cash = IndexMap::new();
        let config = MatchingConfig::default();

        let (own_trades, public_market_trades, _) = match_orders_for_symbol_raw_csv_tape(
            "PRODUCT_054532",
            orders,
            &mut bids,
            &mut asks,
            &market_trades,
            &mut position,
            &mut cash,
            0,
            &config,
            false,
        );

        assert_eq!(own_trades.len(), 1);
        assert_eq!(own_trades[0].price, 100);
        assert_eq!(own_trades[0].quantity, 4);
        // 2 of the 6 traded with the bots' bid first; the trader is told about that part
        assert_eq!(public_market_trades.iter().map(|t| t.quantity).collect::<Vec<_>>(), vec![2]);
        assert_eq!(position.get("PRODUCT_054532").copied(), Some(4));
    }

    #[test]
    fn raw_csv_visible_bid_can_fully_block_submission_bid_fill() {
        let orders = vec![Order {
            symbol: "PRODUCT_054532".to_string(),
            price: 100,
            quantity: 4,
        }];
        let mut bids = vec![BookLevel {
            price: 100,
            volume: 6,
        }];
        let mut asks = vec![];
        let market_trades = vec![MarketTrade {
            symbol: "PRODUCT_054532".to_string(),
            price: 100,
            quantity: 4,
            buyer: "BOT_BUYER".to_string(),
            seller: "BOT_SELLER".to_string(),
            timestamp: 0,
        }];
        let mut position = IndexMap::new();
        let mut cash = IndexMap::new();
        let config = MatchingConfig::default();

        let (own_trades, public_market_trades, _) = match_orders_for_symbol_raw_csv_tape(
            "PRODUCT_054532",
            orders,
            &mut bids,
            &mut asks,
            &market_trades,
            &mut position,
            &mut cash,
            0,
            &config,
            false,
        );

        assert!(own_trades.is_empty());
        // the whole recorded trade stayed between the bots, and the trader is told about it
        assert_eq!(public_market_trades.iter().map(|t| t.quantity).collect::<Vec<_>>(), vec![4]);
        assert_eq!(position.get("PRODUCT_054532").copied(), None);
    }

    #[test]
    fn raw_csv_visible_ask_can_fully_block_submission_ask_fill() {
        let orders = vec![Order {
            symbol: "PRODUCT_054532".to_string(),
            price: 100,
            quantity: -4,
        }];
        let mut bids = vec![];
        let mut asks = vec![BookLevel {
            price: 100,
            volume: 6,
        }];
        let market_trades = vec![MarketTrade {
            symbol: "PRODUCT_054532".to_string(),
            price: 100,
            quantity: 4,
            buyer: "BOT_BUYER".to_string(),
            seller: "BOT_SELLER".to_string(),
            timestamp: 0,
        }];
        let mut position = IndexMap::new();
        let mut cash = IndexMap::new();
        let config = MatchingConfig::default();

        let (own_trades, public_market_trades, _) = match_orders_for_symbol_raw_csv_tape(
            "PRODUCT_054532",
            orders,
            &mut bids,
            &mut asks,
            &market_trades,
            &mut position,
            &mut cash,
            0,
            &config,
            false,
        );

        assert!(own_trades.is_empty());
        // the whole recorded trade stayed between the bots, and the trader is told about it
        assert_eq!(public_market_trades.iter().map(|t| t.quantity).collect::<Vec<_>>(), vec![4]);
        assert_eq!(position.get("PRODUCT_054532").copied(), None);
    }

    #[test]
    fn non_csv_trade_history_replay_keeps_queue_penetration_behavior() {
        let orders = vec![Order {
            symbol: "PRODUCT_054532".to_string(),
            price: 100,
            quantity: 4,
        }];
        let mut bids = Vec::new();
        let mut asks = vec![BookLevel {
            price: 105,
            volume: 1,
        }];
        let market_trades = vec![MarketTrade {
            symbol: "PRODUCT_054532".to_string(),
            price: 100,
            quantity: 5,
            buyer: "BOT_BUYER".to_string(),
            seller: "BOT_SELLER".to_string(),
            timestamp: 0,
        }];
        let mut position = IndexMap::new();
        let mut cash = IndexMap::new();
        let config = MatchingConfig {
            queue_penetration: 0.5,
            ..MatchingConfig::default()
        };

        let (own_trades, public_market_trades, _) = match_orders_for_symbol(
            "PRODUCT_054532",
            orders,
            &mut bids,
            &mut asks,
            &market_trades,
            &mut position,
            &mut cash,
            0,
            &config,
            false,
        );

        assert_eq!(own_trades.len(), 1);
        assert_eq!(own_trades[0].price, 100);
        assert_eq!(own_trades[0].quantity, 2);
        assert!(public_market_trades.is_empty());
        assert_eq!(position.get("PRODUCT_054532").copied(), Some(2));
    }

    #[test]
    fn product_specific_limits_allow_positions_up_to_cap() {
        let position =
            IndexMap::from([("PRODUCT_889498".to_string(), 75), ("PRODUCT_054532".to_string(), -75)]);
        let orders_by_symbol = IndexMap::from([
            (
                "PRODUCT_889498".to_string(),
                vec![Order {
                    symbol: "PRODUCT_889498".to_string(),
                    price: 10_000,
                    quantity: 5,
                }],
            ),
            (
                "PRODUCT_054532".to_string(),
                vec![Order {
                    symbol: "PRODUCT_054532".to_string(),
                    price: 5_000,
                    quantity: -5,
                }],
            ),
        ]);

        let (filtered, messages) = enforce_position_limits(&position, orders_by_symbol);

        assert!(messages.is_empty());
        assert_eq!(filtered["PRODUCT_889498"][0].quantity, 5);
        assert_eq!(filtered["PRODUCT_054532"][0].quantity, -5);
    }

    #[test]
    fn product_specific_limits_reject_orders_beyond_cap() {
        let position =
            IndexMap::from([("PRODUCT_889498".to_string(), 75), ("PRODUCT_054532".to_string(), -75)]);
        let orders_by_symbol = IndexMap::from([
            (
                "PRODUCT_889498".to_string(),
                vec![Order {
                    symbol: "PRODUCT_889498".to_string(),
                    price: 10_000,
                    quantity: 6,
                }],
            ),
            (
                "PRODUCT_054532".to_string(),
                vec![Order {
                    symbol: "PRODUCT_054532".to_string(),
                    price: 5_000,
                    quantity: -6,
                }],
            ),
        ]);

        let (filtered, messages) = enforce_position_limits(&position, orders_by_symbol);

        assert!(filtered.is_empty());
        assert_eq!(messages.len(), 2);
        assert!(messages[0].contains("PRODUCT_889498"));
        assert!(messages[0].contains("80"));
        assert!(messages[1].contains("PRODUCT_054532"));
        assert!(messages[1].contains("80"));
    }

    #[test]
    fn round3_products_use_position_limits() {
        let position = IndexMap::from([
            ("PRODUCT_930595".to_string(), 199),
            ("PRODUCT_486670".to_string(), -199),
            ("PRODUCT_540455".to_string(), 299),
        ]);
        let allowed_orders = IndexMap::from([
            (
                "PRODUCT_930595".to_string(),
                vec![Order {
                    symbol: "PRODUCT_930595".to_string(),
                    price: 10_000,
                    quantity: 1,
                }],
            ),
            (
                "PRODUCT_486670".to_string(),
                vec![Order {
                    symbol: "PRODUCT_486670".to_string(),
                    price: 5_250,
                    quantity: -1,
                }],
            ),
            (
                "PRODUCT_540455".to_string(),
                vec![Order {
                    symbol: "PRODUCT_540455".to_string(),
                    price: 100,
                    quantity: 1,
                }],
            ),
        ]);

        let (filtered, messages) = enforce_position_limits(&position, allowed_orders);

        assert!(messages.is_empty());
        assert_eq!(filtered.len(), 3);

        let rejected_orders = IndexMap::from([
            (
                "PRODUCT_930595".to_string(),
                vec![Order {
                    symbol: "PRODUCT_930595".to_string(),
                    price: 10_000,
                    quantity: 2,
                }],
            ),
            (
                "PRODUCT_486670".to_string(),
                vec![Order {
                    symbol: "PRODUCT_486670".to_string(),
                    price: 5_250,
                    quantity: -2,
                }],
            ),
            (
                "PRODUCT_540455".to_string(),
                vec![Order {
                    symbol: "PRODUCT_540455".to_string(),
                    price: 100,
                    quantity: 2,
                }],
            ),
        ]);

        let (filtered, messages) = enforce_position_limits(&position, rejected_orders);

        assert!(filtered.is_empty());
        assert_eq!(messages.len(), 3);
        assert!(messages[0].contains("200"));
        assert!(messages[1].contains("200"));
        assert!(messages[2].contains("300"));
    }

    #[test]
    fn round5_products_use_limit_ten() {
        let round5_products = [
            "PRODUCT_388404",
            "PRODUCT_693287",
            "PRODUCT_456121",
            "PRODUCT_522510",
            "PRODUCT_462876",
            "PRODUCT_062989",
            "PRODUCT_917778",
            "PRODUCT_707181",
            "PRODUCT_723972",
            "PRODUCT_532351",
            "PRODUCT_733683",
            "PRODUCT_003705",
            "PRODUCT_518453",
            "PRODUCT_290478",
            "PRODUCT_307183",
            "PRODUCT_382922",
            "PRODUCT_357868",
            "PRODUCT_242760",
            "PRODUCT_647030",
            "PRODUCT_604147",
            "PRODUCT_575996",
            "PRODUCT_146130",
            "PRODUCT_680558",
            "PRODUCT_515656",
            "PRODUCT_143613",
            "PRODUCT_794973",
            "PRODUCT_099436",
            "PRODUCT_707831",
            "PRODUCT_688338",
            "PRODUCT_557437",
            "PRODUCT_489132",
            "PRODUCT_973630",
            "PRODUCT_496179",
            "PRODUCT_972402",
            "PRODUCT_617212",
            "PRODUCT_899479",
            "PRODUCT_395477",
            "PRODUCT_391641",
            "PRODUCT_066469",
            "PRODUCT_108575",
            "PRODUCT_313388",
            "PRODUCT_312594",
            "PRODUCT_874650",
            "PRODUCT_939677",
            "PRODUCT_553894",
            "PRODUCT_527534",
            "PRODUCT_416661",
            "PRODUCT_759997",
            "PRODUCT_046681",
            "PRODUCT_662689",
        ];

        for product in round5_products {
            assert_eq!(position_limit(product), 10, "{product} should have limit 10");
        }

        let position = IndexMap::from([
            ("PRODUCT_388404".to_string(), 9),
            ("PRODUCT_662689".to_string(), -9),
        ]);
        let allowed_orders = IndexMap::from([
            (
                "PRODUCT_388404".to_string(),
                vec![Order {
                    symbol: "PRODUCT_388404".to_string(),
                    price: 10_000,
                    quantity: 1,
                }],
            ),
            (
                "PRODUCT_662689".to_string(),
                vec![Order {
                    symbol: "PRODUCT_662689".to_string(),
                    price: 10_000,
                    quantity: -1,
                }],
            ),
        ]);

        let (filtered, messages) = enforce_position_limits(&position, allowed_orders);
        assert!(messages.is_empty());
        assert_eq!(filtered.len(), 2);

        let rejected_orders = IndexMap::from([
            (
                "PRODUCT_388404".to_string(),
                vec![Order {
                    symbol: "PRODUCT_388404".to_string(),
                    price: 10_000,
                    quantity: 2,
                }],
            ),
            (
                "PRODUCT_662689".to_string(),
                vec![Order {
                    symbol: "PRODUCT_662689".to_string(),
                    price: 10_000,
                    quantity: -2,
                }],
            ),
        ]);

        let (filtered, messages) = enforce_position_limits(&position, rejected_orders);
        assert!(filtered.is_empty());
        assert_eq!(messages.len(), 2);
        assert!(messages[0].contains("10"));
        assert!(messages[1].contains("10"));
    }

    #[test]
    fn log_only_mode_writes_submission_log_and_metrics() {
        let unique = format!(
            "runner-log-only-{}",
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .expect("clock should be after epoch")
                .as_nanos()
        );
        let output_root = std::env::temp_dir().join(unique);
        let request = RunRequest {
            trader_file: project_root().join("traders/latest_trader.py"),
            dataset_file: project_root().join("datasets/tutorial/prices_round_0_day_-1.csv"),
            dataset_override: None,
            day: Some(-1),
            matching: MatchingConfig::default(),
            run_id: Some("log-only-check".to_string()),
            output_root: output_root.clone(),
            persist: false,
            write_metrics: true,
            write_bundle: false,
            write_submission_log: true,
            materialize_artifacts: false,
            metadata_overrides: Default::default(),
        };

        let output = run_backtest(&request).expect("backtest should succeed");

        assert!(output.run_dir.join("metrics.json").is_file());
        assert!(output.run_dir.join("submission.log").is_file());

        fs::remove_dir_all(output_root).expect("temp output root should be cleaned up");
    }

    #[test]
    fn dataset_override_carries_position_across_days() {
        let unique = format!(
            "runner-carry-{}",
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .expect("clock should be after epoch")
                .as_nanos()
        );
        let output_root = std::env::temp_dir().join(&unique);
        fs::create_dir_all(&output_root).expect("temp output root should exist");
        let trader_file = output_root.join("carry_probe_trader.py");
        fs::write(
            &trader_file,
            r#"from datamodel import Order, TradingState

class Trader:
    def run(self, state: TradingState):
        seen = int(state.position.get("PRODUCT_889498", 0))
        print(f"seen={seen}")
        orders = {}
        if seen == 0:
            orders["PRODUCT_889498"] = [Order("PRODUCT_889498", 10000, 1)]
        return orders, 0, ""
"#,
        )
        .expect("temp trader file should be written");

        let dataset_override = NormalizedDataset {
            schema_version: "test".to_string(),
            competition_version: "test".to_string(),
            dataset_id: "carry-test".to_string(),
            source: "test".to_string(),
            products: vec!["PRODUCT_889498".to_string()],
            metadata: IndexMap::new(),
            ticks: vec![
                TickSnapshot {
                    timestamp: 0,
                    day: Some(-2),
                    products: IndexMap::from([(
                        "PRODUCT_889498".to_string(),
                        ProductSnapshot {
                            product: "PRODUCT_889498".to_string(),
                            bids: vec![OrderBookLevel {
                                price: 9999,
                                volume: 1,
                            }],
                            asks: vec![OrderBookLevel {
                                price: 10000,
                                volume: 1,
                            }],
                            mid_price: Some(9999.5),
                        },
                    )]),
                    market_trades: IndexMap::new(),
                    observations: ObservationState::default(),
                },
                TickSnapshot {
                    timestamp: 0,
                    day: Some(-1),
                    products: IndexMap::from([(
                        "PRODUCT_889498".to_string(),
                        ProductSnapshot {
                            product: "PRODUCT_889498".to_string(),
                            bids: vec![OrderBookLevel {
                                price: 9999,
                                volume: 1,
                            }],
                            asks: vec![OrderBookLevel {
                                price: 10000,
                                volume: 1,
                            }],
                            mid_price: Some(9999.5),
                        },
                    )]),
                    market_trades: IndexMap::new(),
                    observations: ObservationState::default(),
                },
            ],
        };

        let request = RunRequest {
            trader_file,
            dataset_file: project_root().join("datasets/tutorial/prices_round_0_day_-1.csv"),
            dataset_override: Some(dataset_override),
            day: None,
            matching: MatchingConfig::default(),
            run_id: Some("carry-check".to_string()),
            output_root: output_root.clone(),
            persist: false,
            write_metrics: true,
            write_bundle: true,
            write_submission_log: false,
            materialize_artifacts: true,
            metadata_overrides: Default::default(),
        };

        let output = run_backtest(&request).expect("carry backtest should succeed");
        let artifacts = output
            .artifacts
            .as_ref()
            .expect("artifacts should be available for materialized runs");
        let bundle: Value =
            serde_json::from_slice(&artifacts.bundle_json).expect("bundle JSON should parse");
        let timeline = bundle["timeline"]
            .as_array()
            .expect("timeline should be an array");

        assert_eq!(timeline.len(), 2);
        assert_eq!(timeline[0]["day"].as_i64(), Some(-2));
        assert_eq!(timeline[1]["day"].as_i64(), Some(-1));
        assert_eq!(timeline[0]["position"]["PRODUCT_889498"].as_i64(), Some(1));
        assert_eq!(timeline[1]["position"]["PRODUCT_889498"].as_i64(), Some(1));
        assert_eq!(timeline[0]["algorithm_logs"].as_str(), Some("seen=0"));
        assert_eq!(timeline[1]["algorithm_logs"].as_str(), Some("seen=1"));

        fs::remove_dir_all(output_root).expect("temp output root should be cleaned up");
    }

    #[test]
    fn empty_book_carries_forward_last_mark_for_pnl_and_activity_log() {
        let unique = format!(
            "runner-empty-book-mark-{}",
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .expect("clock should be after epoch")
                .as_nanos()
        );
        let output_root = std::env::temp_dir().join(&unique);
        fs::create_dir_all(&output_root).expect("temp output root should exist");
        let trader_file = output_root.join("empty_book_mark_trader.py");
        fs::write(
            &trader_file,
            r#"from datamodel import Order, TradingState

class Trader:
    def run(self, state: TradingState):
        if state.timestamp == 0:
            return {"PRODUCT_889498": [Order("PRODUCT_889498", 10000, 1)]}, 0, ""
        return {}, 0, ""
"#,
        )
        .expect("temp trader file should be written");

        let dataset_override = NormalizedDataset {
            schema_version: "test".to_string(),
            competition_version: "test".to_string(),
            dataset_id: "empty-book-mark-test".to_string(),
            source: "test".to_string(),
            products: vec!["PRODUCT_889498".to_string()],
            metadata: IndexMap::new(),
            ticks: vec![
                TickSnapshot {
                    timestamp: 0,
                    day: Some(-1),
                    products: IndexMap::from([(
                        "PRODUCT_889498".to_string(),
                        ProductSnapshot {
                            product: "PRODUCT_889498".to_string(),
                            bids: vec![OrderBookLevel {
                                price: 9999,
                                volume: 1,
                            }],
                            asks: vec![OrderBookLevel {
                                price: 10000,
                                volume: 1,
                            }],
                            mid_price: Some(9999.5),
                        },
                    )]),
                    market_trades: IndexMap::new(),
                    observations: ObservationState::default(),
                },
                TickSnapshot {
                    timestamp: 100,
                    day: Some(-1),
                    products: IndexMap::from([(
                        "PRODUCT_889498".to_string(),
                        ProductSnapshot {
                            product: "PRODUCT_889498".to_string(),
                            bids: vec![],
                            asks: vec![],
                            mid_price: Some(0.0),
                        },
                    )]),
                    market_trades: IndexMap::new(),
                    observations: ObservationState::default(),
                },
            ],
        };

        let request = RunRequest {
            trader_file,
            dataset_file: project_root().join("datasets/tutorial/prices_round_0_day_-1.csv"),
            dataset_override: Some(dataset_override),
            day: None,
            matching: MatchingConfig::default(),
            run_id: Some("empty-book-mark-check".to_string()),
            output_root: output_root.clone(),
            persist: false,
            write_metrics: true,
            write_bundle: true,
            write_submission_log: true,
            materialize_artifacts: true,
            metadata_overrides: Default::default(),
        };

        let output = run_backtest(&request).expect("backtest should succeed");
        let artifacts = output
            .artifacts
            .as_ref()
            .expect("artifacts should be available for materialized runs");
        let bundle: Value =
            serde_json::from_slice(&artifacts.bundle_json).expect("bundle JSON should parse");
        let timeline = bundle["timeline"]
            .as_array()
            .expect("timeline should be an array");
        let second_tick = &timeline[1];

        assert_eq!(
            second_tick["products"]["PRODUCT_889498"]["mid_price"].as_f64(),
            Some(9999.5)
        );
        assert_eq!(
            second_tick["pnl_by_product"]["PRODUCT_889498"].as_f64(),
            Some(-0.5)
        );

        let submission_log: Value = serde_json::from_slice(&artifacts.submission_log)
            .expect("submission log JSON should parse");
        let activity_line = submission_log["activitiesLog"]
            .as_str()
            .expect("activitiesLog should be a string")
            .lines()
            .find(|line| line.starts_with("-1;100;PRODUCT_889498;"))
            .expect("activity row for the empty-book tick should exist");
        let fields: Vec<&str> = activity_line.split(';').collect();
        assert_eq!(fields[15], "9999.5");
        assert_eq!(fields[16], "-0.5");

        fs::remove_dir_all(output_root).expect("temp output root should be cleaned up");
    }

    #[test]
    fn one_sided_book_carries_forward_last_stable_mid() {
        let unique = format!(
            "runner-one-sided-mark-{}",
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .expect("clock should be after epoch")
                .as_nanos()
        );
        let output_root = std::env::temp_dir().join(&unique);
        fs::create_dir_all(&output_root).expect("temp output root should exist");
        let trader_file = output_root.join("one_sided_mark_trader.py");
        fs::write(
            &trader_file,
            r#"from datamodel import Order, TradingState

class Trader:
    def run(self, state: TradingState):
        if state.timestamp == 0:
            return {"PRODUCT_889498": [Order("PRODUCT_889498", 10000, 1)]}, 0, ""
        return {}, 0, ""
"#,
        )
        .expect("temp trader file should be written");

        let dataset_override = NormalizedDataset {
            schema_version: "test".to_string(),
            competition_version: "test".to_string(),
            dataset_id: "one-sided-mark-test".to_string(),
            source: "test".to_string(),
            products: vec!["PRODUCT_889498".to_string()],
            metadata: IndexMap::new(),
            ticks: vec![
                TickSnapshot {
                    timestamp: 0,
                    day: Some(-1),
                    products: IndexMap::from([(
                        "PRODUCT_889498".to_string(),
                        ProductSnapshot {
                            product: "PRODUCT_889498".to_string(),
                            bids: vec![OrderBookLevel {
                                price: 9999,
                                volume: 1,
                            }],
                            asks: vec![OrderBookLevel {
                                price: 10000,
                                volume: 1,
                            }],
                            mid_price: Some(9999.5),
                        },
                    )]),
                    market_trades: IndexMap::new(),
                    observations: ObservationState::default(),
                },
                TickSnapshot {
                    timestamp: 100,
                    day: Some(-1),
                    products: IndexMap::from([(
                        "PRODUCT_889498".to_string(),
                        ProductSnapshot {
                            product: "PRODUCT_889498".to_string(),
                            bids: vec![OrderBookLevel {
                                price: 10020,
                                volume: 1,
                            }],
                            asks: vec![],
                            mid_price: Some(0.0),
                        },
                    )]),
                    market_trades: IndexMap::new(),
                    observations: ObservationState::default(),
                },
            ],
        };

        let request = RunRequest {
            trader_file,
            dataset_file: project_root().join("datasets/tutorial/prices_round_0_day_-1.csv"),
            dataset_override: Some(dataset_override),
            day: None,
            matching: MatchingConfig::default(),
            run_id: Some("one-sided-mark-check".to_string()),
            output_root: output_root.clone(),
            persist: false,
            write_metrics: true,
            write_bundle: true,
            write_submission_log: false,
            materialize_artifacts: true,
            metadata_overrides: Default::default(),
        };

        let output = run_backtest(&request).expect("backtest should succeed");
        let artifacts = output
            .artifacts
            .as_ref()
            .expect("artifacts should be available for materialized runs");
        let bundle: Value =
            serde_json::from_slice(&artifacts.bundle_json).expect("bundle JSON should parse");
        let timeline = bundle["timeline"]
            .as_array()
            .expect("timeline should be an array");
        let second_tick = &timeline[1];

        assert_eq!(
            second_tick["products"]["PRODUCT_889498"]["mid_price"].as_f64(),
            Some(9999.5)
        );
        assert_eq!(
            second_tick["pnl_by_product"]["PRODUCT_889498"].as_f64(),
            Some(-0.5)
        );

        fs::remove_dir_all(output_root).expect("temp output root should be cleaned up");
    }

    #[test]
    fn first_one_sided_tick_bootstraps_mark_from_visible_side() {
        let unique = format!(
            "runner-first-one-sided-mark-{}",
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .expect("clock should be after epoch")
                .as_nanos()
        );
        let output_root = std::env::temp_dir().join(&unique);
        fs::create_dir_all(&output_root).expect("temp output root should exist");
        let trader_file = output_root.join("first_one_sided_mark_trader.py");
        fs::write(
            &trader_file,
            r#"from datamodel import Order, TradingState

class Trader:
    def run(self, state: TradingState):
        return {"PRODUCT_889498": [Order("PRODUCT_889498", 10000, 1)]}, 0, ""
"#,
        )
        .expect("temp trader file should be written");

        let dataset_override = NormalizedDataset {
            schema_version: "test".to_string(),
            competition_version: "test".to_string(),
            dataset_id: "first-one-sided-mark-test".to_string(),
            source: "test".to_string(),
            products: vec!["PRODUCT_889498".to_string()],
            metadata: IndexMap::new(),
            ticks: vec![TickSnapshot {
                timestamp: 0,
                day: Some(-1),
                products: IndexMap::from([(
                    "PRODUCT_889498".to_string(),
                    ProductSnapshot {
                        product: "PRODUCT_889498".to_string(),
                        bids: vec![OrderBookLevel {
                            price: 10020,
                            volume: 1,
                        }],
                        asks: vec![],
                        mid_price: Some(0.0),
                    },
                )]),
                market_trades: IndexMap::new(),
                observations: ObservationState::default(),
            }],
        };

        let request = RunRequest {
            trader_file,
            dataset_file: project_root().join("datasets/tutorial/prices_round_0_day_-1.csv"),
            dataset_override: Some(dataset_override),
            day: None,
            matching: MatchingConfig::default(),
            run_id: Some("first-one-sided-mark-check".to_string()),
            output_root: output_root.clone(),
            persist: false,
            write_metrics: true,
            write_bundle: true,
            write_submission_log: false,
            materialize_artifacts: true,
            metadata_overrides: Default::default(),
        };

        let output = run_backtest(&request).expect("backtest should succeed");
        let artifacts = output
            .artifacts
            .as_ref()
            .expect("artifacts should be available for materialized runs");
        let bundle: Value =
            serde_json::from_slice(&artifacts.bundle_json).expect("bundle JSON should parse");
        let timeline = bundle["timeline"]
            .as_array()
            .expect("timeline should be an array");
        let first_tick = &timeline[0];

        assert_eq!(
            first_tick["products"]["PRODUCT_889498"]["mid_price"].as_f64(),
            Some(10020.0)
        );

        fs::remove_dir_all(output_root).expect("temp output root should be cleaned up");
    }

    #[test]
    fn consumed_market_trade_is_removed_from_bundle_timeline() {
        let unique = format!(
            "runner-market-consume-{}",
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .expect("clock should be after epoch")
                .as_nanos()
        );
        let output_root = std::env::temp_dir().join(&unique);
        fs::create_dir_all(&output_root).expect("temp output root should exist");
        let trader_file = output_root.join("consume_market_trade_trader.py");
        fs::write(
            &trader_file,
            r#"from datamodel import Order, TradingState

class Trader:
    def run(self, state: TradingState):
        return {"PRODUCT_054532": [Order("PRODUCT_054532", 4987, 4)]}, 0, ""
"#,
        )
        .expect("temp trader file should be written");

        let dataset_override = NormalizedDataset {
            schema_version: "test".to_string(),
            competition_version: "test".to_string(),
            dataset_id: "market-consume-test".to_string(),
            source: "test".to_string(),
            products: vec!["PRODUCT_054532".to_string()],
            metadata: IndexMap::new(),
            ticks: vec![TickSnapshot {
                timestamp: 132100,
                day: Some(-1),
                products: IndexMap::from([(
                    "PRODUCT_054532".to_string(),
                    ProductSnapshot {
                        product: "PRODUCT_054532".to_string(),
                        bids: vec![
                            OrderBookLevel {
                                price: 4986,
                                volume: 10,
                            },
                            OrderBookLevel {
                                price: 4985,
                                volume: 19,
                            },
                        ],
                        asks: vec![
                            OrderBookLevel {
                                price: 5000,
                                volume: 10,
                            },
                            OrderBookLevel {
                                price: 5001,
                                volume: 19,
                            },
                        ],
                        mid_price: Some(4993.0),
                    },
                )]),
                market_trades: IndexMap::from([(
                    "PRODUCT_054532".to_string(),
                    vec![crate::model::MarketTrade {
                        symbol: "PRODUCT_054532".to_string(),
                        price: 4986,
                        quantity: 4,
                        buyer: String::new(),
                        seller: String::new(),
                        timestamp: 132100,
                    }],
                )]),
                observations: ObservationState::default(),
            }],
        };

        let request = RunRequest {
            trader_file,
            dataset_file: project_root().join("datasets/tutorial/prices_round_0_day_-1.csv"),
            dataset_override: Some(dataset_override),
            day: None,
            matching: MatchingConfig::default(),
            run_id: Some("consume-market-check".to_string()),
            output_root: output_root.clone(),
            persist: false,
            write_metrics: true,
            write_bundle: true,
            write_submission_log: true,
            materialize_artifacts: true,
            metadata_overrides: Default::default(),
        };

        let output = run_backtest(&request).expect("backtest should succeed");
        let artifacts = output
            .artifacts
            .as_ref()
            .expect("artifacts should be available for materialized runs");
        let bundle: Value =
            serde_json::from_slice(&artifacts.bundle_json).expect("bundle JSON should parse");
        let timeline = bundle["timeline"]
            .as_array()
            .expect("timeline should be an array");
        let tick = timeline.first().expect("timeline should include one tick");

        assert_eq!(
            tick["own_trades"]
                .as_array()
                .expect("own_trades should be an array")
                .len(),
            1
        );
        assert_eq!(
            tick["market_trades"]
                .as_array()
                .expect("market_trades should be an array")
                .len(),
            0
        );

        let submission_log: Value = serde_json::from_slice(&artifacts.submission_log)
            .expect("submission log JSON should parse");
        let trade_history = submission_log["tradeHistory"]
            .as_array()
            .expect("tradeHistory should be an array");
        assert_eq!(trade_history.len(), 1);
        assert_eq!(trade_history[0]["buyer"].as_str(), Some("SUBMISSION"));
        assert_eq!(trade_history[0]["price"].as_i64(), Some(4987));

        fs::remove_dir_all(output_root).expect("temp output root should be cleaned up");
    }

    #[test]
    fn raw_csv_submission_crosses_book_then_resting_order_is_hit_by_tape() {
        let unique = format!(
            "runner-raw-csv-book-then-tape-{}",
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .expect("clock should be after epoch")
                .as_nanos()
        );
        let output_root = std::env::temp_dir().join(&unique);
        fs::create_dir_all(&output_root).expect("temp output root should exist");
        let trader_file = output_root.join("raw_csv_book_then_tape_trader.py");
        fs::write(
            &trader_file,
            r#"from datamodel import Order, TradingState

class Trader:
    def run(self, state: TradingState):
        return {"PRODUCT_054532": [Order("PRODUCT_054532", 10005, 5)]}, 0, ""
"#,
        )
        .expect("temp trader file should be written");

        let dataset_override = NormalizedDataset {
            schema_version: "test".to_string(),
            competition_version: "test".to_string(),
            dataset_id: "raw-csv-book-then-tape".to_string(),
            source: "test".to_string(),
            products: vec!["PRODUCT_054532".to_string()],
            metadata: IndexMap::from([(
                "source_format".to_string(),
                Value::String("market_csv".to_string()),
            )]),
            ticks: vec![TickSnapshot {
                timestamp: 0,
                day: Some(-1),
                products: IndexMap::from([(
                    "PRODUCT_054532".to_string(),
                    ProductSnapshot {
                        product: "PRODUCT_054532".to_string(),
                        bids: vec![],
                        asks: vec![OrderBookLevel {
                            price: 10000,
                            volume: 3,
                        }],
                        mid_price: Some(10000.0),
                    },
                )]),
                market_trades: IndexMap::from([(
                    "PRODUCT_054532".to_string(),
                    vec![MarketTrade {
                        symbol: "PRODUCT_054532".to_string(),
                        price: 9990,
                        quantity: 5,
                        buyer: "BOT_BUYER".to_string(),
                        seller: "BOT_SELLER".to_string(),
                        timestamp: 0,
                    }],
                )]),
                observations: ObservationState::default(),
            }],
        };

        let request = RunRequest {
            trader_file,
            dataset_file: project_root().join("datasets/tutorial/prices_round_0_day_-1.csv"),
            dataset_override: Some(dataset_override),
            day: None,
            matching: MatchingConfig::default(),
            run_id: Some("raw-csv-book-then-tape-check".to_string()),
            output_root: output_root.clone(),
            persist: false,
            write_metrics: true,
            write_bundle: true,
            write_submission_log: true,
            materialize_artifacts: true,
            metadata_overrides: Default::default(),
        };

        let output = run_backtest(&request).expect("backtest should succeed");
        let artifacts = output
            .artifacts
            .as_ref()
            .expect("artifacts should be available for materialized runs");
        let bundle: Value =
            serde_json::from_slice(&artifacts.bundle_json).expect("bundle JSON should parse");
        let timeline = bundle["timeline"]
            .as_array()
            .expect("timeline should be an array");
        let tick = timeline.first().expect("timeline should include one tick");

        let own_trades = tick["own_trades"]
            .as_array()
            .expect("own_trades should be an array");
        assert_eq!(own_trades.len(), 2);
        assert_eq!(own_trades[0]["price"].as_i64(), Some(10000));
        assert_eq!(own_trades[0]["quantity"].as_i64(), Some(3));
        assert_eq!(own_trades[1]["price"].as_i64(), Some(10005));
        assert_eq!(own_trades[1]["quantity"].as_i64(), Some(2));

        let public_trades = tick["market_trades"]
            .as_array()
            .expect("market_trades should be an array");
        assert_eq!(public_trades.len(), 1);
        assert_eq!(public_trades[0]["price"].as_i64(), Some(9990));
        assert_eq!(public_trades[0]["quantity"].as_i64(), Some(3));

        fs::remove_dir_all(output_root).expect("temp output root should be cleaned up");
    }

    #[test]
    fn raw_csv_residual_public_tape_is_carried_to_next_tick_and_logged() {
        let unique = format!(
            "runner-raw-csv-residual-{}",
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .expect("clock should be after epoch")
                .as_nanos()
        );
        let output_root = std::env::temp_dir().join(&unique);
        fs::create_dir_all(&output_root).expect("temp output root should exist");
        let trader_file = output_root.join("raw_csv_residual_trader.py");
        fs::write(
            &trader_file,
            r#"from datamodel import Order, TradingState

class Trader:
    def run(self, state: TradingState):
        total_prev = sum(trade.quantity for trades in state.market_trades.values() for trade in trades)
        print(f"prev={total_prev}")
        if state.timestamp == 0:
            return {"PRODUCT_054532": [Order("PRODUCT_054532", 10005, 5)]}, 0, ""
        return {}, 0, ""
"#,
        )
        .expect("temp trader file should be written");

        let dataset_override = NormalizedDataset {
            schema_version: "test".to_string(),
            competition_version: "test".to_string(),
            dataset_id: "raw-csv-residual".to_string(),
            source: "test".to_string(),
            products: vec!["PRODUCT_054532".to_string()],
            metadata: IndexMap::from([(
                "source_format".to_string(),
                Value::String("market_csv".to_string()),
            )]),
            ticks: vec![
                TickSnapshot {
                    timestamp: 0,
                    day: Some(-1),
                    products: IndexMap::from([(
                        "PRODUCT_054532".to_string(),
                        ProductSnapshot {
                            product: "PRODUCT_054532".to_string(),
                            bids: vec![],
                            asks: vec![],
                            mid_price: Some(10000.0),
                        },
                    )]),
                    market_trades: IndexMap::from([(
                        "PRODUCT_054532".to_string(),
                        vec![MarketTrade {
                            symbol: "PRODUCT_054532".to_string(),
                            price: 10000,
                            quantity: 10,
                            buyer: "BOT_BUYER".to_string(),
                            seller: "BOT_SELLER".to_string(),
                            timestamp: 0,
                        }],
                    )]),
                    observations: ObservationState::default(),
                },
                TickSnapshot {
                    timestamp: 100,
                    day: Some(-1),
                    products: IndexMap::from([(
                        "PRODUCT_054532".to_string(),
                        ProductSnapshot {
                            product: "PRODUCT_054532".to_string(),
                            bids: vec![],
                            asks: vec![],
                            mid_price: Some(10000.0),
                        },
                    )]),
                    market_trades: IndexMap::new(),
                    observations: ObservationState::default(),
                },
            ],
        };

        let request = RunRequest {
            trader_file,
            dataset_file: project_root().join("datasets/tutorial/prices_round_0_day_-1.csv"),
            dataset_override: Some(dataset_override),
            day: None,
            matching: MatchingConfig::default(),
            run_id: Some("raw-csv-residual-check".to_string()),
            output_root: output_root.clone(),
            persist: false,
            write_metrics: true,
            write_bundle: true,
            write_submission_log: true,
            materialize_artifacts: true,
            metadata_overrides: Default::default(),
        };

        let output = run_backtest(&request).expect("backtest should succeed");
        let artifacts = output
            .artifacts
            .as_ref()
            .expect("artifacts should be available for materialized runs");
        let bundle: Value =
            serde_json::from_slice(&artifacts.bundle_json).expect("bundle JSON should parse");
        let timeline = bundle["timeline"]
            .as_array()
            .expect("timeline should be an array");

        assert_eq!(
            timeline[0]["market_trades"]
                .as_array()
                .expect("market_trades should be an array")[0]["quantity"]
                .as_i64(),
            Some(5)
        );
        assert_eq!(timeline[1]["algorithm_logs"].as_str(), Some("prev=5"));

        let submission_log: Value = serde_json::from_slice(&artifacts.submission_log)
            .expect("submission log JSON should parse");
        let trade_history = submission_log["tradeHistory"]
            .as_array()
            .expect("tradeHistory should be an array");
        assert_eq!(trade_history.len(), 2);
        assert_eq!(trade_history[0]["price"].as_i64(), Some(10000));
        assert_eq!(trade_history[0]["quantity"].as_i64(), Some(5));
        assert_eq!(trade_history[1]["price"].as_i64(), Some(10005));
        assert_eq!(trade_history[1]["quantity"].as_i64(), Some(5));

        fs::remove_dir_all(output_root).expect("temp output root should be cleaned up");
    }

    #[test]
    fn python_round_helpers_work() {
        assert_eq!(python_round_to_i64(2.5), 2);
        assert_eq!(python_round_to_i64(3.5), 4);
        assert_eq!(python_round_to_digits(1.23456789, 6), 1.234568);
    }

    #[test]
    fn display_path_prefers_project_relative_paths() {
        let path = project_root().join("datasets/tutorial/prices_round_0_day_-1.csv");
        assert_eq!(
            display_path(&path),
            "datasets/tutorial/prices_round_0_day_-1.csv"
        );
    }

    // ---- hidden takers (hidden.rs) ----

    fn hidden_match(
        symbol: &str,
        orders: Vec<Order>,
        bids: &mut [BookLevel],
        asks: &mut [BookLevel],
        tape: &[MarketTrade],
        timestamp: i64,
        hidden: Option<&crate::hidden::HiddenTick>,
    ) -> (Vec<crate::model::Trade>, Vec<crate::model::Trade>, i64) {
        let mut position = IndexMap::new();
        let mut cash = IndexMap::new();
        let (own, public, _) = super::match_orders_with_hidden_takers(
            symbol,
            orders,
            bids,
            asks,
            tape,
            &mut position,
            &mut cash,
            timestamp,
            &MatchingConfig::default(),
            false,
            hidden,
        );
        (own, public, position.get(symbol).copied().unwrap_or(0))
    }

    fn order(symbol: &str, price: i64, quantity: i64) -> Order {
        Order { symbol: symbol.to_string(), price, quantity }
    }

    fn print_at(symbol: &str, price: i64, quantity: i64, buyer: &str, seller: &str) -> MarketTrade {
        MarketTrade {
            symbol: symbol.to_string(),
            price,
            quantity,
            buyer: buyer.to_string(),
            seller: seller.to_string(),
            timestamp: 0,
        }
    }

    const OSMIUM: &str = "PRODUCT_062308";
    const HYDROGEL: &str = "PRODUCT_930595";

    #[test]
    fn empty_side_quote_is_hit_only_within_the_taker_limit() {
        let hidden = crate::hidden::HiddenTick::new(OSMIUM, 10_000.0, 0).unwrap();
        let arrival = (0..100_000)
            .map(|i| i * 100)
            .find(|&ts| hidden.empty_side_arrival(OSMIUM, ts, true).is_some())
            .expect("some tick has an arrival");
        let size = hidden.empty_side_arrival(OSMIUM, arrival, true).unwrap();
        let quiet = (0..100_000)
            .map(|i| i * 100)
            .find(|&ts| hidden.empty_side_arrival(OSMIUM, ts, true).is_none())
            .unwrap();
        let book = || (vec![BookLevel { price: 9_992, volume: 20 }], Vec::<BookLevel>::new());

        // inside the limit, on an arrival tick: sold at the quoted price, and nothing is printed
        let (mut bids, mut asks) = book();
        let (own, public, pos) = hidden_match(OSMIUM, vec![order(OSMIUM, 10_098, -50)], &mut bids, &mut asks, &[], arrival, Some(&hidden));
        assert_eq!(pos, -size);
        assert!(own.iter().all(|t| t.price == 10_098 && t.seller == "SUBMISSION"));
        assert!(public.is_empty());

        // beyond the limit: no fill
        let (mut bids, mut asks) = book();
        let (own, _, _) = hidden_match(OSMIUM, vec![order(OSMIUM, 10_101, -50)], &mut bids, &mut asks, &[], arrival, Some(&hidden));
        assert!(own.is_empty());

        // no arrival this tick, or the model switched off: no fill
        let (mut bids, mut asks) = book();
        let (own, _, _) = hidden_match(OSMIUM, vec![order(OSMIUM, 10_098, -50)], &mut bids, &mut asks, &[], quiet, Some(&hidden));
        assert!(own.is_empty());
        let (mut bids, mut asks) = book();
        let (own, _, _) = hidden_match(OSMIUM, vec![order(OSMIUM, 10_098, -50)], &mut bids, &mut asks, &[], arrival, None);
        assert!(own.is_empty());

        // the side is quoted by the bots: no hidden arrival, whatever the tick
        let mut bids = vec![BookLevel { price: 9_992, volume: 20 }];
        let mut asks = vec![BookLevel { price: 10_008, volume: 20 }];
        let (own, _, _) = hidden_match(OSMIUM, vec![order(OSMIUM, 10_098, -50)], &mut bids, &mut asks, &[], arrival, Some(&hidden));
        assert!(own.is_empty());
    }

    #[test]
    fn recorded_taker_reaches_a_far_quote_only_after_the_book_is_cleared() {
        let hidden = crate::hidden::HiddenTick::new(HYDROGEL, 9_990.0, 1).unwrap();
        let tape = [print_at(HYDROGEL, 9_998, 4, "BOT_007", "BOT_005")];
        let book = || {
            (
                vec![BookLevel { price: 9_982, volume: 15 }, BookLevel { price: 9_980, volume: 25 }],
                vec![BookLevel { price: 9_998, volume: 15 }, BookLevel { price: 10_000, volume: 25 }],
            )
        };
        let sweep_and_quote = || vec![order(HYDROGEL, 10_000, 40), order(HYDROGEL, 10_089, -40)];

        // the book is intact: the taker trades with the bots, as recorded
        let (mut bids, mut asks) = book();
        let (own, _, _) = hidden_match(HYDROGEL, vec![order(HYDROGEL, 10_089, -40)], &mut bids, &mut asks, &tape, 0, Some(&hidden));
        assert!(own.is_empty());
        assert_eq!(asks[0].volume, 15 - 4);

        // a print larger than the touch, with the book untouched, spills no further than recorded
        let big = [print_at(HYDROGEL, 9_998, 20, "BOT_007", "BOT_005")];
        let (mut bids, mut asks) = book();
        let (own, _, _) = hidden_match(HYDROGEL, vec![order(HYDROGEL, 10_089, -40)], &mut bids, &mut asks, &big, 0, Some(&hidden));
        assert!(own.is_empty());
        assert_eq!((asks[0].volume, asks[1].volume), (0, 25));

        // every visible ask bought first: the taker lifts the far quote instead
        let (mut bids, mut asks) = book();
        let (own, _, pos) = hidden_match(HYDROGEL, sweep_and_quote(), &mut bids, &mut asks, &tape, 0, Some(&hidden));
        assert_eq!(pos, 40 - 4);
        assert!(own.iter().any(|t| t.price == 10_089 && t.quantity == 4 && t.buyer == "BOT_007"));

        // a quote beyond fair + 99 is out of reach
        let (mut bids, mut asks) = book();
        let (_, _, pos) = hidden_match(HYDROGEL, vec![order(HYDROGEL, 10_000, 40), order(HYDROGEL, 10_090, -40)], &mut bids, &mut asks, &tape, 0, Some(&hidden));
        assert_eq!(pos, 40);

        // another named bot keeps to the price it printed at; so does everyone without the model
        let other = [print_at(HYDROGEL, 9_998, 4, "BOT_005", "BOT_007")];
        let (mut bids, mut asks) = book();
        let (_, _, pos) = hidden_match(HYDROGEL, sweep_and_quote(), &mut bids, &mut asks, &other, 0, Some(&hidden));
        assert_eq!(pos, 40);
        let (mut bids, mut asks) = book();
        let (_, _, pos) = hidden_match(HYDROGEL, sweep_and_quote(), &mut bids, &mut asks, &tape, 0, None);
        assert_eq!(pos, 40);

        // an anonymous tape is not filtered by name
        let blank = [print_at(HYDROGEL, 9_998, 4, "", "")];
        let (mut bids, mut asks) = book();
        let (_, _, pos) = hidden_match(HYDROGEL, sweep_and_quote(), &mut bids, &mut asks, &blank, 0, Some(&hidden));
        assert_eq!(pos, 36);
    }

    #[test]
    fn exchange_mode_reports_a_recorded_trade_less_what_the_trader_absorbed() {
        let tape = [print_at(HYDROGEL, 9_998, 4, "BOT_007", "BOT_005")];
        let run = |mode: &str, orders: Vec<Order>| {
            let mut bids = vec![BookLevel { price: 9_982, volume: 15 }];
            let mut asks = vec![BookLevel { price: 9_998, volume: 15 }];
            let (mut position, mut cash) = (IndexMap::new(), IndexMap::new());
            let config = MatchingConfig { raw_csv_market_trades: mode.to_string(), ..MatchingConfig::default() };
            let (_, public, _) = super::match_orders_with_hidden_takers(
                HYDROGEL, orders, &mut bids, &mut asks, &tape, &mut position, &mut cash, 0, &config, false, None,
            );
            public.iter().map(|t| (t.quantity, t.buyer.clone())).collect::<Vec<_>>()
        };
        // nobody in the way: the trader is told about the whole trade, with names
        assert_eq!(run("exchange", vec![]), vec![(4, "BOT_007".to_string())]);
        assert!(run("residual", vec![]).is_empty());
        // the trader's better ask takes 3 of the 4: one is left as a trade between the bots
        assert_eq!(run("exchange", vec![order(HYDROGEL, 9_997, -3)]), vec![(1, "BOT_007".to_string())]);
        assert_eq!(run("full", vec![order(HYDROGEL, 9_997, -3)]), vec![(4, "BOT_007".to_string())]);
        // all of it absorbed: nothing to report
        assert!(run("exchange", vec![order(HYDROGEL, 9_997, -10)]).is_empty());
    }

    #[test]
    fn a_taker_whose_quotes_the_trader_took_is_reported_as_measured_for_that_taker() {
        const VELVET: &str = "PRODUCT_486670";
        let told = |symbol: &str, fair: f64, taker: &str, quantity: i64, orders: Vec<Order>| {
            let hidden = crate::hidden::HiddenTick::new(symbol, fair, 4).unwrap();
            let touch = fair as i64 + 2;
            let tape = [print_at(symbol, touch, quantity, taker, "BOT_005")];
            let mut bids = vec![BookLevel { price: touch - 4, volume: 5 }];
            let mut asks = vec![BookLevel { price: touch, volume: 5 }, BookLevel { price: touch + 2, volume: 20 }];
            let (_, public, _) = hidden_match(symbol, orders, &mut bids, &mut asks, &tape, 0, Some(&hidden));
            public.iter().map(|t| (t.price, t.quantity)).collect::<Vec<_>>()
        };
        let take = |symbol: &str, price: i64, quantity: i64| vec![order(symbol, price, quantity)];

        // goes on: the trade is reported at the next bot quote it reaches
        assert_eq!(told(HYDROGEL, 9_990.0, "BOT_007", 4, take(HYDROGEL, 9_992, 5)), vec![(9_994, 4)]);
        // does not trade: nothing is reported, or only the part that could still trade
        assert_eq!(told(VELVET, 5_250.0, "BOT_001", 5, take(VELVET, 5_252, 5)), vec![]);
        assert_eq!(told(VELVET, 5_250.0, "BOT_001", 5, take(VELVET, 5_252, 2)), vec![(5_252, 3)]);
        // not measured: reported as recorded
        assert_eq!(told(VELVET, 5_250.0, "BOT_003", 5, take(VELVET, 5_252, 5)), vec![(5_252, 5)]);
        // no names: a buyer of the whole best level does not trade, a smaller one goes on
        assert_eq!(told(VELVET, 5_250.0, "", 5, take(VELVET, 5_252, 5)), vec![]);
        assert_eq!(told(VELVET, 5_250.0, "", 4, take(VELVET, 5_252, 5)), vec![(5_254, 4)]);
        // the trader took nothing: every taker is reported as recorded, even past the visible size
        assert_eq!(told(VELVET, 5_250.0, "BOT_001", 8, vec![]), vec![(5_252, 8)]);
        assert_eq!(told(HYDROGEL, 9_990.0, "BOT_007", 8, vec![]), vec![(9_992, 8)]);
    }

    #[test]
    fn an_unnamed_velvetfruit_buyer_of_a_whole_level_never_reaches_a_far_quote() {
        const VELVET: &str = "PRODUCT_486670";
        let hidden = crate::hidden::HiddenTick::new(VELVET, 5_250.0, 3).unwrap();
        // the trader buys every ask and offers 50 above fair, inside the 51 limit
        let run = |quantity: i64, mode: &str| {
            let tape = [print_at(VELVET, 5_252, quantity, "", "")];
            let mut bids = vec![BookLevel { price: 5_248, volume: 5 }];
            let mut asks = vec![BookLevel { price: 5_252, volume: 5 }, BookLevel { price: 5_254, volume: 20 }];
            let orders = vec![order(VELVET, 5_254, 25), order(VELVET, 5_300, -10)];
            let (mut position, mut cash) = (IndexMap::new(), IndexMap::new());
            let config = MatchingConfig { raw_csv_market_trades: mode.to_string(), ..MatchingConfig::default() };
            super::match_orders_with_hidden_takers(
                VELVET, orders, &mut bids, &mut asks, &tape, &mut position, &mut cash, 0, &config, false, Some(&hidden),
            );
            position.get(VELVET).copied().unwrap_or(0)
        };
        for mode in ["exchange", "full", "residual"] {
            assert_eq!(run(5, mode), 25, "whole level, {mode}");
            assert_eq!(run(4, mode), 25 - 4, "part of a level, {mode}");
        }
    }

    #[test]
    fn ordinary_quoting_is_unchanged_by_the_hidden_model() {
        let hidden = crate::hidden::HiddenTick::new(OSMIUM, 10_000.0, 0).unwrap();
        let tape = [print_at(OSMIUM, 10_008, 5, "", ""), print_at(OSMIUM, 9_992, 3, "", "")];
        let run = |hidden| {
            let mut bids = vec![BookLevel { price: 9_992, volume: 20 }];
            let mut asks = vec![BookLevel { price: 10_008, volume: 20 }];
            let orders = vec![order(OSMIUM, 9_993, 10), order(OSMIUM, 10_007, -10)];
            let (own, public, pos) = hidden_match(OSMIUM, orders, &mut bids, &mut asks, &tape, 0, hidden);
            (own.iter().map(|t| (t.price, t.quantity)).collect::<Vec<_>>(), public.len(), pos)
        };
        assert_eq!(run(Some(&hidden)), run(None));
        assert_eq!(run(None).0, vec![(10_007, 5), (9_993, 3)]);
    }
}
