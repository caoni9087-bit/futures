//! Calendar Spread scanner module (日历价差)
//!
//! Pairs near-month (sell) and far-month (buy) options at the same strike
//! to harvest theta decay and IV term structure inversions.
//! Strategy: "sell short-term fear, buy long-term protection"

use crate::types::OptionData;
use crate::types::OptionType;
use serde::{Deserialize, Serialize};
use std::collections::HashMap;

/// Calendar spread type
#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Serialize, Deserialize)]
pub enum CalendarType {
    /// 指数收租 (基准) - Index rent collection, balanced baseline
    Common,
    /// 天然气 (季节性) - Natural gas seasonal plays
    Seasonal,
    /// 财报狙击 (事件) - Earnings/event sniper
    Event,
}

impl CalendarType {
    pub fn name_cn(&self) -> &'static str {
        match self {
            CalendarType::Common => "指数收租",
            CalendarType::Seasonal => "天然气(季节性)",
            CalendarType::Event => "财报狙击(事件)",
        }
    }

    /// Returns (min_iv_diff, min_theta_ratio, max_net_delta, max_atm_distance, min_month_gap, max_month_gap)
    pub fn thresholds(&self) -> (f64, f64, f64, f64, u32, Option<u32>) {
        match self {
            CalendarType::Common   => (0.03, 1.5, 0.08, 0.10, 3, None),
            CalendarType::Seasonal => (0.08, 2.0, 0.08, 0.05, 1, Some(2)),
            CalendarType::Event    => (0.15, 3.0, 0.05, 0.10, 1, Some(1)),
        }
    }
}

/// Configuration for calendar spread scanning
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CalendarConfig {
    /// Minimum month gap between near and far legs (default: 3)
    pub min_month_gap: u32,

    /// Minimum IV difference (near - far) to consider (default: 0.05 = 5%)
    pub min_iv_diff: f64,

    /// Minimum theta ratio |near_theta| / |far_theta| (default: 1.5)
    pub min_theta_ratio: f64,

    /// Maximum ATM distance as fraction of strike (default: 0.15 = 15%)
    pub max_atm_distance: f64,

    /// Minimum volume per leg (default: 0, set by CLI)
    pub min_vol: f64,

    /// Minimum abs(delta) per leg (default: 0)
    pub min_delta: f64,

    /// Maximum quality level to show (1-4)
    pub max_level: u8,

    /// Top N results
    pub top_n: usize,
}

impl Default for CalendarConfig {
    fn default() -> Self {
        CalendarConfig {
            min_month_gap: 3,
            min_iv_diff: 0.0,    // Don't filter by IV diff, let formulas grade it
            min_theta_ratio: 0.0, // Don't filter by theta ratio, let formulas grade it
            max_atm_distance: 0.15,
            min_vol: 0.0,
            min_delta: 0.0,
            max_level: 4,
            top_n: 999,
        }
    }
}

/// Calendar Spread result
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct CalendarSpread {
    pub product: String,
    pub near_month: String,
    pub far_month: String,
    pub month_gap: u32,
    pub opt_type: OptionType,
    pub strike: f64,

    // Sell leg (near-month)
    pub sell_code: String,
    pub sell_price: f64,
    pub sell_iv: f64,
    pub sell_delta: f64,
    pub sell_theta: f64,
    pub sell_vol: f64,
    pub sell_vega: f64,

    // Buy leg (far-month)
    pub buy_code: String,
    pub buy_price: f64,
    pub buy_iv: f64,
    pub buy_delta: f64,
    pub buy_theta: f64,
    pub buy_vol: f64,
    pub buy_vega: f64,

    // Metrics
    pub iv_diff: f64,        // near_iv - far_iv (positive = term structure inversion)
    pub theta_ratio: f64,    // |near_theta| / |far_theta|
    pub net_delta: f64,      // sell_delta + buy_delta (net position delta)
    pub atm_distance: f64,   // |strike - underlying| / underlying (approximated)
    pub net_cost: f64,       // buy_price - sell_price (debit paid)
    pub net_cost_money: f64, // net_cost * multiplier
    pub multiplier: f64,
    pub far_iv_percentile: f64, // far-month IV percentile within its own month (0.0~1.0)

    // Quality
    pub iv_level: u8,
    pub theta_level: u8,
    pub delta_level: u8,
    pub quality_level: u8,   // worst of three formula levels
    pub quality_name: String,

    // Super Level 1
    pub is_super_level1: bool,
    pub super_level1_desc: String,
    pub calendar_type: CalendarType,
}

/// Parse "2509" → (2025, 9), "2412" → (2024, 12)
fn parse_yymm(month: &str) -> Option<(u32, u32)> {
    if month.len() != 4 {
        return None;
    }
    let yy: u32 = month[..2].parse().ok()?;
    let mm: u32 = month[2..].parse().ok()?;
    if mm < 1 || mm > 12 {
        return None;
    }
    Some((2000 + yy, mm))
}

/// Calculate month difference between two YYMM strings
fn month_diff(near: &str, far: &str) -> Option<u32> {
    let (ny, nm) = parse_yymm(near)?;
    let (fy, fm) = parse_yymm(far)?;
    let near_total = ny * 12 + nm;
    let far_total = fy * 12 + fm;
    if far_total <= near_total {
        return None; // far must be after near
    }
    Some(far_total - near_total)
}

/// Generate valid (near, far) month pairs
/// Near candidates: first 2 months only
/// Far candidates: must be >= min_gap months after near
fn generate_month_pairs(months: &[String], min_gap: u32) -> Vec<(String, String)> {
    let mut sorted = months.to_vec();
    sorted.sort();
    sorted.dedup();

    let mut pairs = Vec::new();
    let near_limit = sorted.len().min(2);

    for i in 0..near_limit {
        for j in (i + 1)..sorted.len() {
            if let Some(gap) = month_diff(&sorted[i], &sorted[j]) {
                if gap >= min_gap {
                    pairs.push((sorted[i].clone(), sorted[j].clone()));
                }
            }
        }
    }

    pairs
}

/// Formula 1: IV Term Structure
/// iv_diff = near_iv - far_iv (positive means inversion = opportunity)
fn calc_iv_level(iv_diff: f64) -> (u8, String) {
    if iv_diff >= 0.10 {
        (1, format!("IV差≥10% ({:+.1}%)", iv_diff * 100.0))
    } else if iv_diff >= 0.05 {
        (2, format!("IV差≥5% ({:+.1}%)", iv_diff * 100.0))
    } else if iv_diff > 0.0 {
        (3, format!("IV差>0% ({:+.1}%)", iv_diff * 100.0))
    } else {
        (4, format!("IV差≤0% ({:+.1}%)", iv_diff * 100.0))
    }
}

/// Formula 2: Theta Efficiency
/// ratio = |near_theta| / |far_theta| (higher = faster near-month decay)
fn calc_theta_level(theta_ratio: f64) -> (u8, String) {
    if theta_ratio >= 2.5 {
        (1, format!("Theta比≥2.5 ({:.2}x)", theta_ratio))
    } else if theta_ratio >= 1.5 {
        (2, format!("Theta比≥1.5 ({:.2}x)", theta_ratio))
    } else if theta_ratio >= 1.0 {
        (3, format!("Theta比≥1.0 ({:.2}x)", theta_ratio))
    } else {
        (4, format!("Theta比<1.0 ({:.2}x)", theta_ratio))
    }
}

/// Formula 3: Delta Control
/// Evaluates |net_delta| and ATM distance
fn calc_delta_level(net_delta_abs: f64, atm_distance: f64) -> (u8, String) {
    if net_delta_abs <= 0.05 && atm_distance <= 0.05 {
        (1, format!("|NetΔ|≤0.05 ATM≤5% (Δ{:.3} ATM{:.1}%)", net_delta_abs, atm_distance * 100.0))
    } else if net_delta_abs <= 0.10 && atm_distance <= 0.10 {
        (2, format!("|NetΔ|≤0.10 ATM≤10% (Δ{:.3} ATM{:.1}%)", net_delta_abs, atm_distance * 100.0))
    } else if net_delta_abs <= 0.15 && atm_distance <= 0.15 {
        (3, format!("|NetΔ|≤0.15 ATM≤15% (Δ{:.3} ATM{:.1}%)", net_delta_abs, atm_distance * 100.0))
    } else {
        (4, format!("偏离过大 (Δ{:.3} ATM{:.1}%)", net_delta_abs, atm_distance * 100.0))
    }
}

fn quality_name(level: u8) -> &'static str {
    match level {
        1 => "完美",
        2 => "及格",
        3 => "勉强",
        4 => "全部",
        _ => "未知",
    }
}

/// Estimate ATM distance using delta as proxy
/// For ATM options, |delta| ≈ 0.50
/// ATM distance ≈ |0.50 - |delta|| * 2 (rough approximation)
fn estimate_atm_distance_from_delta(near_delta: f64, far_delta: f64) -> f64 {
    let avg_delta = (near_delta.abs() + far_delta.abs()) / 2.0;
    (0.50 - avg_delta).abs() * 2.0
}

/// Compute IV percentile of a value within a sorted list of IVs
/// Returns 0.0~1.0 where 0.0 = lowest IV in the month, 1.0 = highest
fn iv_percentile_in(iv: f64, sorted_ivs: &[f64]) -> f64 {
    if sorted_ivs.len() <= 1 {
        return 0.5; // single option, assume middle
    }
    let count_below = sorted_ivs.iter().filter(|&&v| v < iv).count();
    count_below as f64 / (sorted_ivs.len() - 1) as f64
}

/// Find calendar spreads for a single product
pub fn find_calendar_spreads(
    options: &[OptionData],
    config: &CalendarConfig,
    multiplier: f64,
    product: &str,
    scene: CalendarType,
) -> Vec<CalendarSpread> {
    let mut spreads = Vec::new();

    // Group by month
    let mut by_month: HashMap<String, Vec<&OptionData>> = HashMap::new();
    for opt in options {
        by_month.entry(opt.month.clone()).or_default().push(opt);
    }

    let months: Vec<String> = by_month.keys().cloned().collect();
    let pairs = generate_month_pairs(&months, config.min_month_gap);

    if pairs.is_empty() {
        return spreads;
    }

    // Precompute sorted IV lists per month for percentile calculation
    let mut month_ivs: HashMap<String, Vec<f64>> = HashMap::new();
    for (month, opts) in &by_month {
        let mut ivs: Vec<f64> = opts.iter().filter(|o| o.iv > 0.0).map(|o| o.iv).collect();
        ivs.sort_by(|a, b| a.partial_cmp(b).unwrap());
        month_ivs.insert(month.clone(), ivs);
    }

    for (near_month, far_month) in &pairs {
        let near_opts = match by_month.get(near_month) {
            Some(opts) => opts,
            None => continue,
        };
        let far_opts = match by_month.get(far_month) {
            Some(opts) => opts,
            None => continue,
        };

        let gap = match month_diff(near_month, far_month) {
            Some(g) => g,
            None => continue,
        };

        // Index far-month options by (strike, opt_type) for matching
        let mut far_index: HashMap<(u64, bool), &OptionData> = HashMap::new();
        for opt in far_opts {
            let key = (
                (opt.strike * 1000.0) as u64, // avoid float key issues
                matches!(opt.opt_type, OptionType::Call),
            );
            far_index.insert(key, opt);
        }

        // Match near-month options to far-month at same (strike, type)
        for near in near_opts {
            let key = (
                (near.strike * 1000.0) as u64,
                matches!(near.opt_type, OptionType::Call),
            );

            let far = match far_index.get(&key) {
                Some(f) => f,
                None => continue,
            };

            // Volume filter
            if config.min_vol > 0.0 {
                if near.volume < config.min_vol || far.volume < config.min_vol {
                    continue;
                }
            }

            // Delta filter
            if config.min_delta > 0.0 {
                if near.delta.abs() < config.min_delta || far.delta.abs() < config.min_delta {
                    continue;
                }
            }

            // ATM distance filter (using delta as proxy)
            let atm_distance = estimate_atm_distance_from_delta(near.delta, far.delta);
            if atm_distance > config.max_atm_distance {
                continue;
            }

            // Calculate metrics
            let iv_diff = near.iv - far.iv;
            let theta_ratio = if far.theta.abs() > 1e-10 {
                near.theta.abs() / far.theta.abs()
            } else {
                0.0
            };

            // Net delta: for calendar spread, we sell near and buy far
            // Sell near = -near.delta, Buy far = +far.delta
            // For calls: sell near call delta (positive) → negative, buy far call delta (positive) → positive
            // Net = far.delta - near.delta
            let net_delta = far.delta - near.delta;

            let net_cost = far.price - near.price; // debit: pay for far, receive from near
            let net_cost_money = net_cost * multiplier;

            // Compute far-month IV percentile (within its own month)
            let far_iv_pct = month_ivs.get(far_month)
                .map(|ivs| iv_percentile_in(far.iv, ivs))
                .unwrap_or(0.5);

            // Evaluate three formulas
            let (iv_level, _iv_desc) = calc_iv_level(iv_diff);
            let (theta_level, _theta_desc) = calc_theta_level(theta_ratio);
            let (delta_level, _delta_desc) = calc_delta_level(net_delta.abs(), atm_distance);

            // Quality level = worst of three
            let quality_level = iv_level.max(theta_level).max(delta_level);

            if quality_level > config.max_level {
                continue;
            }

            // Super Level 1 (AAA级): scene-dependent thresholds
            // far_iv_pct < 0.30: far-month IV must be in bottom 30% of its month
            let (t_iv, t_theta, t_delta, t_atm, t_gap_min, t_gap_max) = scene.thresholds();

            let gap_ok = gap >= t_gap_min && t_gap_max.map_or(true, |max| gap <= max);

            let is_super_level1 = iv_diff >= t_iv
                && theta_ratio >= t_theta
                && net_delta.abs() <= t_delta
                && atm_distance <= t_atm
                && gap_ok
                && far_iv_pct < 0.30;

            let super_level1_desc = if is_super_level1 {
                format!(
                    "AAA级({}) IV差{:+.1}% Theta{:.1}x |NetΔ|{:.3} ATM{:.1}% 跨{}月 远月IV分位{:.0}%",
                    scene.name_cn(),
                    iv_diff * 100.0,
                    theta_ratio,
                    net_delta.abs(),
                    atm_distance * 100.0,
                    gap,
                    far_iv_pct * 100.0
                )
            } else {
                String::new()
            };

            spreads.push(CalendarSpread {
                product: product.to_string(),
                near_month: near_month.clone(),
                far_month: far_month.clone(),
                month_gap: gap,
                opt_type: near.opt_type,
                strike: near.strike,
                sell_code: near.code.clone(),
                sell_price: near.price,
                sell_iv: near.iv,
                sell_delta: near.delta,
                sell_theta: near.theta,
                sell_vol: near.volume,
                sell_vega: near.vega,
                buy_code: far.code.clone(),
                buy_price: far.price,
                buy_iv: far.iv,
                buy_delta: far.delta,
                buy_theta: far.theta,
                buy_vol: far.volume,
                buy_vega: far.vega,
                iv_diff: (iv_diff * 10000.0).round() / 10000.0,
                theta_ratio: (theta_ratio * 100.0).round() / 100.0,
                net_delta: (net_delta * 10000.0).round() / 10000.0,
                atm_distance: (atm_distance * 10000.0).round() / 10000.0,
                net_cost: (net_cost * 100.0).round() / 100.0,
                net_cost_money: (net_cost_money * 100.0).round() / 100.0,
                multiplier,
                far_iv_percentile: (far_iv_pct * 10000.0).round() / 10000.0,
                iv_level,
                theta_level,
                delta_level,
                quality_level,
                quality_name: quality_name(quality_level).to_string(),
                is_super_level1,
                super_level1_desc,
                calendar_type: scene,
            });
        }
    }

    // Sort: super first → quality → iv_diff descending
    spreads.sort_by(|a, b| {
        match b.is_super_level1.cmp(&a.is_super_level1) {
            std::cmp::Ordering::Equal => {
                match a.quality_level.cmp(&b.quality_level) {
                    std::cmp::Ordering::Equal => {
                        b.iv_diff.partial_cmp(&a.iv_diff).unwrap_or(std::cmp::Ordering::Equal)
                    }
                    other => other,
                }
            }
            other => other,
        }
    });

    // Apply top N
    if config.top_n > 0 {
        let mut by_level: HashMap<u8, Vec<CalendarSpread>> = HashMap::new();
        for s in spreads {
            by_level.entry(s.quality_level).or_default().push(s);
        }

        let mut result = Vec::new();
        for level in 1..=config.max_level {
            if let Some(mut at_level) = by_level.remove(&level) {
                at_level.truncate(config.top_n);
                result.extend(at_level);
            }
        }
        spreads = result;
    }

    spreads
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_parse_yymm() {
        assert_eq!(parse_yymm("2509"), Some((2025, 9)));
        assert_eq!(parse_yymm("2412"), Some((2024, 12)));
        assert_eq!(parse_yymm("2501"), Some((2025, 1)));
        assert_eq!(parse_yymm("abc"), None);
        assert_eq!(parse_yymm("2513"), None); // invalid month
    }

    #[test]
    fn test_month_diff() {
        assert_eq!(month_diff("2504", "2507"), Some(3));
        assert_eq!(month_diff("2509", "2512"), Some(3));
        assert_eq!(month_diff("2511", "2602"), Some(3));
        assert_eq!(month_diff("2507", "2504"), None); // far before near
    }

    #[test]
    fn test_generate_month_pairs() {
        let months = vec!["2504".into(), "2505".into(), "2507".into(), "2509".into(), "2512".into()];
        let pairs = generate_month_pairs(&months, 3);
        // Near candidates: 2504, 2505 (first 2)
        // 2504 → 2507(3), 2509(5), 2512(8) ✓
        // 2505 → 2509(4), 2512(7) ✓ (2507 is only 2 months)
        assert!(pairs.contains(&("2504".into(), "2507".into())));
        assert!(pairs.contains(&("2504".into(), "2509".into())));
        assert!(pairs.contains(&("2504".into(), "2512".into())));
        assert!(pairs.contains(&("2505".into(), "2509".into())));
        assert!(pairs.contains(&("2505".into(), "2512".into())));
        assert!(!pairs.contains(&("2505".into(), "2507".into()))); // only 2 months gap
    }

    #[test]
    fn test_iv_levels() {
        assert_eq!(calc_iv_level(0.12).0, 1); // 12% → L1
        assert_eq!(calc_iv_level(0.07).0, 2); // 7% → L2
        assert_eq!(calc_iv_level(0.02).0, 3); // 2% → L3
        assert_eq!(calc_iv_level(-0.03).0, 4); // -3% → L4
    }

    #[test]
    fn test_theta_levels() {
        assert_eq!(calc_theta_level(3.0).0, 1); // 3x → L1
        assert_eq!(calc_theta_level(2.0).0, 2); // 2x → L2
        assert_eq!(calc_theta_level(1.2).0, 3); // 1.2x → L3
        assert_eq!(calc_theta_level(0.8).0, 4); // 0.8x → L4
    }

    #[test]
    fn test_delta_levels() {
        assert_eq!(calc_delta_level(0.03, 0.03).0, 1); // tight → L1
        assert_eq!(calc_delta_level(0.08, 0.08).0, 2); // moderate → L2
        assert_eq!(calc_delta_level(0.12, 0.12).0, 3); // loose → L3
        assert_eq!(calc_delta_level(0.20, 0.20).0, 4); // too far → L4
    }

    #[test]
    fn test_iv_percentile_in() {
        let ivs = vec![0.10, 0.15, 0.20, 0.25, 0.30];
        // Lowest → 0.0
        assert!((iv_percentile_in(0.10, &ivs) - 0.0).abs() < 1e-9);
        // Highest → 1.0
        assert!((iv_percentile_in(0.30, &ivs) - 1.0).abs() < 1e-9);
        // Middle → 0.50
        assert!((iv_percentile_in(0.20, &ivs) - 0.50).abs() < 1e-9);
        // Second lowest → 0.25
        assert!((iv_percentile_in(0.15, &ivs) - 0.25).abs() < 1e-9);
        // Single element → 0.5
        assert!((iv_percentile_in(0.20, &[0.20]) - 0.5).abs() < 1e-9);
    }
}
