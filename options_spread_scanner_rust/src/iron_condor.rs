//! Iron Condor scanner module for range-bound markets
//!
//! Finds 4-leg neutral strategies (sell call spread + sell put spread)
//! with credit-to-width ratio filtering and Super Level 1 detection.

use crate::types::OptionData;
use crate::types::OptionType;
use serde::{Deserialize, Serialize};
use std::collections::HashMap;

/// Configuration for iron condor scanning
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct IronCondorConfig {
    /// Maximum quality level to show (1-4)
    pub max_level: u8,

    /// Top N results per quality level
    pub top_n: usize,

    /// Minimum credit-to-width ratio (default: 0.30 = 30%)
    pub min_credit_ratio: f64,

    /// Maximum total short delta (default: 0.30 = 30%)
    pub max_short_delta: f64,

    /// Minimum wing symmetry ratio (default: 0.80 = 80%)
    pub min_symmetry: f64,

    /// Target delta for short legs (default: 0.20)
    pub target_delta: f64,

    /// Wing width in points (distance between short and long legs)
    pub wing_width: f64,

    /// Minimum volume for each leg (0 to disable)
    pub min_vol: f64,

    /// Minimum abs(delta) for each leg (0 to disable)
    pub min_delta: f64,

    /// Minimum risk-reward ratio (0 to disable)
    pub min_rr: f64,

    /// Minimum max profit in yuan (0 to disable)
    pub min_profit: f64,
}

impl Default for IronCondorConfig {
    fn default() -> Self {
        IronCondorConfig {
            max_level: 2,
            top_n: 10,
            min_credit_ratio: 0.30,
            max_short_delta: 0.30,
            min_symmetry: 0.80,
            target_delta: 0.20,
            wing_width: 100.0,
            min_vol: 100.0,
            min_delta: 0.05,
            min_rr: 0.3,
            min_profit: 1000.0,
        }
    }
}

/// Iron Condor result
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct IronCondor {
    pub product: String,
    pub month: String,

    // Call spread (upper wing)
    pub buy_call_code: String,
    pub buy_call_strike: f64,
    pub buy_call_price: f64,
    pub buy_call_delta: f64,
    pub buy_call_vol: f64,
    pub buy_call_iv: f64,

    pub sell_call_code: String,
    pub sell_call_strike: f64,
    pub sell_call_price: f64,
    pub sell_call_delta: f64,
    pub sell_call_vol: f64,
    pub sell_call_iv: f64,

    // Put spread (lower wing)
    pub sell_put_code: String,
    pub sell_put_strike: f64,
    pub sell_put_price: f64,
    pub sell_put_delta: f64,
    pub sell_put_vol: f64,
    pub sell_put_iv: f64,

    pub buy_put_code: String,
    pub buy_put_strike: f64,
    pub buy_put_price: f64,
    pub buy_put_delta: f64,
    pub buy_put_vol: f64,
    pub buy_put_iv: f64,

    // Metrics
    pub call_wing_width: f64,
    pub put_wing_width: f64,
    pub total_credit: f64,
    pub total_credit_money: f64,
    pub max_loss: f64,
    pub max_loss_money: f64,
    pub credit_to_width_ratio: f64,
    pub profit_zone_width: f64,
    pub multiplier: f64,

    // Audit metrics
    pub total_short_delta: f64,
    pub wing_symmetry: f64,
    pub quality_level: u8,
    pub quality_name: String,

    // Super Level 1 metrics (Asymmetric Iron Condor)
    pub iv_skew_gap: f64,           // IV_Put - IV_Call
    pub efficiency_score: f64,       // E = (Credit/Width) * (1 + Skew/IV_Call)
    pub balance_factor: f64,         // B = Min_Width / Max_Width
    pub net_delta: f64,              // Net delta of entire position
    pub is_super_level1: bool,       // Whether this qualifies as Super Level 1
    pub super_level1_desc: String,
}

/// Calculate quality level based on audit criteria
fn calculate_quality_level(
    credit_ratio: f64,
    total_short_delta: f64,
    wing_symmetry: f64,
) -> (u8, String) {
    // Level 1 (完美): Credit ≥40% AND Short Delta ≤0.30 AND Symmetry ≥0.80
    if credit_ratio >= 0.40 && total_short_delta <= 0.30 && wing_symmetry >= 0.80 {
        return (1, "完美".to_string());
    }

    // Level 2 (优秀): Credit ≥30% AND Short Delta ≤0.30 AND Symmetry ≥0.80
    if credit_ratio >= 0.30 && total_short_delta <= 0.30 && wing_symmetry >= 0.80 {
        return (2, "优秀".to_string());
    }

    // Level 3 (及格): Credit ≥30% but fails other checks
    if credit_ratio >= 0.30 {
        if total_short_delta > 0.30 {
            return (3, "及格(高Delta风险)".to_string());
        }
        if wing_symmetry < 0.80 {
            return (3, "及格(翅膀不对称)".to_string());
        }
        return (3, "及格".to_string());
    }

    // Level 4 (勉强): Below professional baseline
    (4, "勉强".to_string())
}

/// Find iron condors for a single product
pub fn find_iron_condors(
    options: &[OptionData],
    config: &IronCondorConfig,
    multiplier: f64,
    product: &str,
) -> Vec<IronCondor> {
    let mut condors = Vec::new();

    // Group by month
    let mut by_month: HashMap<String, Vec<&OptionData>> = HashMap::new();
    for opt in options {
        by_month.entry(opt.month.clone()).or_default().push(opt);
    }

    for (month, opts) in &by_month {
        let mut calls: Vec<&OptionData> = opts
            .iter()
            .filter(|o| o.opt_type == OptionType::Call)
            .copied()
            .collect();
        let mut puts: Vec<&OptionData> = opts
            .iter()
            .filter(|o| o.opt_type == OptionType::Put)
            .copied()
            .collect();

        calls.sort_by(|a, b| a.strike.partial_cmp(&b.strike).unwrap());
        puts.sort_by(|a, b| a.strike.partial_cmp(&b.strike).unwrap());

        // Find call spreads (sell lower strike, buy higher strike)
        for i in 0..calls.len() {
            for j in (i + 1)..calls.len() {
                let sell_call = calls[i];
                let buy_call = calls[j];

                // Filter 1: Volume filter for call legs
                if config.min_vol > 0.0 {
                    if sell_call.volume < config.min_vol || buy_call.volume < config.min_vol {
                        continue;
                    }
                }

                // Filter 2: Delta filter for call legs (minimum abs delta)
                if config.min_delta > 0.0 {
                    if sell_call.delta.abs() < config.min_delta || buy_call.delta.abs() < config.min_delta {
                        continue;
                    }
                }

                // Check delta target for short call (flexible range)
                if sell_call.delta.abs() < config.target_delta * 0.8
                    || sell_call.delta.abs() > config.target_delta * 1.5 {
                    continue;
                }

                // Check wing width
                let call_wing = buy_call.strike - sell_call.strike;
                if (call_wing - config.wing_width).abs() > config.wing_width * 0.3 {
                    continue;
                }

                // Find put spreads (sell higher strike, buy lower strike)
                for k in 0..puts.len() {
                    for l in (k + 1)..puts.len() {
                        let buy_put = puts[k];
                        let sell_put = puts[l];

                        // Filter 1: Volume filter for put legs
                        if config.min_vol > 0.0 {
                            if sell_put.volume < config.min_vol || buy_put.volume < config.min_vol {
                                continue;
                            }
                        }

                        // Filter 2: Delta filter for put legs (minimum abs delta)
                        if config.min_delta > 0.0 {
                            if sell_put.delta.abs() < config.min_delta || buy_put.delta.abs() < config.min_delta {
                                continue;
                            }
                        }

                        // Check delta target for short put (flexible range)
                        if sell_put.delta.abs() < config.target_delta * 0.8
                            || sell_put.delta.abs() > config.target_delta * 1.5 {
                            continue;
                        }

                        // Check wing width
                        let put_wing = sell_put.strike - buy_put.strike;
                        if (put_wing - config.wing_width).abs() > config.wing_width * 0.3 {
                            continue;
                        }

                        // Ensure put strikes are below call strikes (no overlap)
                        if sell_put.strike >= sell_call.strike {
                            continue;
                        }

                        // Calculate metrics
                        let call_credit = sell_call.price - buy_call.price;
                        let put_credit = sell_put.price - buy_put.price;
                        let total_credit = call_credit + put_credit;

                        // Skip if credit is negative or too small
                        if total_credit <= 0.0 {
                            continue;
                        }

                        let total_credit_money = total_credit * multiplier;

                        // Max loss is the larger wing width minus total credit
                        let max_wing = call_wing.max(put_wing);
                        let max_loss = max_wing - total_credit;
                        let max_loss_money = max_loss * multiplier;

                        // Max profit is the total credit
                        let max_profit_money = total_credit_money;

                        // Filter 4: Minimum profit filter
                        if config.min_profit > 0.0 && max_profit_money < config.min_profit {
                            continue;
                        }

                        // Credit-to-width ratio
                        let credit_ratio = total_credit / max_wing;

                        if credit_ratio < config.min_credit_ratio {
                            continue;
                        }

                        // Risk-reward ratio (for iron condors, this is credit/max_loss)
                        let risk_reward = total_credit / max_loss;

                        // Filter 3: Minimum risk-reward filter
                        if config.min_rr > 0.0 && risk_reward < config.min_rr {
                            continue;
                        }

                        // Audit Enhancement 1: Total Short Delta Check
                        let total_short_delta = sell_call.delta.abs() + sell_put.delta.abs();
                        if total_short_delta > config.max_short_delta {
                            continue;
                        }

                        // Audit Enhancement 2: Wing Symmetry Check
                        let min_wing = call_wing.min(put_wing);
                        let wing_symmetry = min_wing / max_wing;
                        if wing_symmetry < config.min_symmetry {
                            continue;
                        }

                        // Audit Enhancement 3: Calculate Quality Level
                        let (quality_level, quality_name) = calculate_quality_level(
                            credit_ratio,
                            total_short_delta,
                            wing_symmetry,
                        );

                        // Super Level 1: Asymmetric Iron Condor Metrics
                        let sell_put_iv = sell_put.iv;
                        let sell_call_iv = sell_call.iv;
                        let iv_skew_gap = sell_put_iv - sell_call_iv;

                        // Efficiency Score: E = (Credit/Width) * (1 + Skew/IV_Call)
                        let efficiency_score = if sell_call_iv > 0.0 {
                            credit_ratio * (1.0 + iv_skew_gap / sell_call_iv)
                        } else {
                            credit_ratio
                        };

                        // Balance Factor: B = Min_Width / Max_Width
                        let balance_factor = wing_symmetry;

                        // Net Delta: Sum of all deltas
                        let net_delta = buy_call.delta + sell_call.delta + sell_put.delta + buy_put.delta;

                        // Super Level 1 Criteria:
                        // 1. Credit/Width >= 45%
                        // 2. Efficiency Score >= 0.55
                        // 3. Balance Factor: 0.5 ~ 0.8 (allows asymmetry)
                        // 4. Net Delta: -0.05 ~ +0.05 (delta neutral)
                        // 5. IV Skew Gap > 8%
                        let is_super_level1 = credit_ratio >= 0.45
                            && efficiency_score >= 0.55
                            && balance_factor >= 0.5 && balance_factor <= 0.8
                            && net_delta.abs() <= 0.05
                            && iv_skew_gap > 0.08;

                        let super_level1_desc = if is_super_level1 {
                            format!(
                                "AAA级 收租比{:.1}% 效率{:.2} 平衡{:.1}% NetΔ{:.3} IV偏+{:.1}%",
                                credit_ratio * 100.0,
                                efficiency_score,
                                balance_factor * 100.0,
                                net_delta,
                                iv_skew_gap * 100.0
                            )
                        } else {
                            String::new()
                        };

                        // Profit zone width (distance between short strikes)
                        let profit_zone = sell_call.strike - sell_put.strike;

                        condors.push(IronCondor {
                            product: product.to_string(),
                            month: month.clone(),
                            buy_call_code: buy_call.code.clone(),
                            buy_call_strike: buy_call.strike,
                            buy_call_price: buy_call.price,
                            buy_call_delta: buy_call.delta,
                            buy_call_vol: buy_call.volume,
                            buy_call_iv: buy_call.iv,
                            sell_call_code: sell_call.code.clone(),
                            sell_call_strike: sell_call.strike,
                            sell_call_price: sell_call.price,
                            sell_call_delta: sell_call.delta,
                            sell_call_vol: sell_call.volume,
                            sell_call_iv: sell_call.iv,
                            sell_put_code: sell_put.code.clone(),
                            sell_put_strike: sell_put.strike,
                            sell_put_price: sell_put.price,
                            sell_put_delta: sell_put.delta,
                            sell_put_vol: sell_put.volume,
                            sell_put_iv: sell_put.iv,
                            buy_put_code: buy_put.code.clone(),
                            buy_put_strike: buy_put.strike,
                            buy_put_price: buy_put.price,
                            buy_put_delta: buy_put.delta,
                            buy_put_vol: buy_put.volume,
                            buy_put_iv: buy_put.iv,
                            call_wing_width: call_wing,
                            put_wing_width: put_wing,
                            total_credit: (total_credit * 100.0).round() / 100.0,
                            total_credit_money: (total_credit_money * 100.0).round() / 100.0,
                            max_loss: (max_loss * 100.0).round() / 100.0,
                            max_loss_money: (max_loss_money * 100.0).round() / 100.0,
                            credit_to_width_ratio: (credit_ratio * 10000.0).round() / 10000.0,
                            profit_zone_width: (profit_zone * 100.0).round() / 100.0,
                            multiplier,
                            total_short_delta: (total_short_delta * 10000.0).round() / 10000.0,
                            wing_symmetry: (wing_symmetry * 10000.0).round() / 10000.0,
                            quality_level,
                            quality_name,
                            iv_skew_gap: (iv_skew_gap * 10000.0).round() / 10000.0,
                            efficiency_score: (efficiency_score * 10000.0).round() / 10000.0,
                            balance_factor: (balance_factor * 10000.0).round() / 10000.0,
                            net_delta: (net_delta * 10000.0).round() / 10000.0,
                            is_super_level1,
                            super_level1_desc,
                        });
                    }
                }
            }
        }
    }

    // Sort by Super Level 1 first, then quality level, then by credit-to-width ratio
    condors.sort_by(|a, b| {
        // Super Level 1 always comes first
        match b.is_super_level1.cmp(&a.is_super_level1) {
            std::cmp::Ordering::Equal => {
                // Then by quality level
                match a.quality_level.cmp(&b.quality_level) {
                    std::cmp::Ordering::Equal => {
                        // Then by efficiency score (for Super Level 1) or credit ratio
                        if a.is_super_level1 {
                            b.efficiency_score.partial_cmp(&a.efficiency_score).unwrap()
                        } else {
                            b.credit_to_width_ratio.partial_cmp(&a.credit_to_width_ratio).unwrap()
                        }
                    }
                    other => other,
                }
            }
            other => other,
        }
    });

    // Filter by level (keep only condors with quality_level <= config.max_level)
    let mut filtered_condors: Vec<IronCondor> = condors
        .into_iter()
        .filter(|c| c.quality_level <= config.max_level)
        .collect();

    // Apply top N filter per quality level
    if config.top_n > 0 {
        let mut by_level: HashMap<u8, Vec<IronCondor>> = HashMap::new();
        for condor in filtered_condors {
            by_level.entry(condor.quality_level).or_default().push(condor);
        }

        let mut result = Vec::new();
        for level in 1..=config.max_level {
            if let Some(mut condors_at_level) = by_level.remove(&level) {
                condors_at_level.truncate(config.top_n);
                result.extend(condors_at_level);
            }
        }
        filtered_condors = result;
    }

    filtered_condors
}
