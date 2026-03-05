use crate::types::FormulaType;

/// Formula result: (value, level 1-4, description)
pub type FormulaResult = (f64, u8, String);

/// Super Level 1 (AAA级) - Combined formula check with market scene adaptation
///
/// Different market environments require different parameter tuning:
///
/// **Common (常规行情)** - Default balanced strategy:
/// 1. Cost-Width Ratio ≤ 25% (risk-reward at least 1:3)
/// 2. IV Skew ≥ 5% (selling overpriced vs buying underpriced)
/// 3. Net Delta in [0.15, 0.25] (sufficient directional exposure)
/// 4. Buy Delta in [0.30, 0.55] (near ATM, not deep OTM lottery)
///
/// **Crash Bottom-Fishing (暴跌抄底)** - Aggressive rebound capture:
/// 1. Cost-Width Ratio ≤ 30% (relaxed - high IV environment)
/// 2. IV Skew ≥ 0% (don't get ripped off, but IV skew less important)
/// 3. Net Delta in [0.25, 0.35] (aggressive delta for fast rebounds)
/// 4. Buy Delta in [0.45, 0.60] (closer to ATM for higher win probability)
///
/// **High Consolidation (高位震荡)** - Defensive theta harvesting:
/// 1. Cost-Width Ratio ≤ 20% (strict - limited upside expected)
/// 2. IV Skew ≥ 8% (core profit source - sell expensive, buy cheap)
/// 3. Net Delta in [0.10, 0.15] (defensive - don't need big moves)
/// 4. Buy Delta in [0.25, 0.40] (slightly OTM for lower cost)
///
/// **Rally Fading (暴涨摸高)** - High risk-reward gravity play:
/// 1. Cost-Width Ratio ≤ 15% (extremely strict - must have explosive payoff 1:5+)
/// 2. IV Skew ≥ 2% (relaxed - Put IV is crushed after rallies)
/// 3. Net Delta in [0.10, 0.20] (lottery position - minimal cost if wrong)
/// 4. Buy Delta in [0.25, 0.35] (slightly OTM - wait for gravity to kick in)
///
/// Returns: (is_super_level1, description)
pub fn check_super_level1(
    buy_price: f64,
    sell_price: f64,
    buy_strike: f64,
    sell_strike: f64,
    buy_iv: f64,
    sell_iv: f64,
    buy_delta: f64,
    sell_delta: f64,
    buy_vega: f64,
    sell_vega: f64,
    scene: crate::types::MarketScene,
) -> (bool, String) {
    let width = (sell_strike - buy_strike).abs();
    if width == 0.0 {
        return (false, "宽度为0".to_string());
    }

    let net_cost = buy_price - sell_price;
    let cost_ratio = net_cost / width;
    let net_delta = buy_delta.abs() - sell_delta.abs();
    let buy_abs = buy_delta.abs();

    // Calculate IV skew (vega-weighted if available, otherwise raw)
    let iv_skew = if buy_vega > 0.0 && sell_vega > 0.0 {
        let total_vega = buy_vega + sell_vega;
        (sell_vega * sell_iv - buy_vega * buy_iv) / total_vega
    } else {
        sell_iv - buy_iv
    };

    // Scene-specific thresholds
    use crate::types::MarketScene;
    let (cost_threshold, iv_threshold, delta_range, buy_delta_range) = match scene {
        MarketScene::Common => (0.25, 0.05, (0.15, 0.25), (0.30, 0.55)),
        MarketScene::CrashBottom => (0.30, 0.00, (0.25, 0.35), (0.45, 0.60)),
        MarketScene::HighConsolidation => (0.20, 0.08, (0.10, 0.15), (0.25, 0.40)),
        MarketScene::RallyFading => (0.15, 0.02, (0.10, 0.20), (0.25, 0.35)),
    };

    // Check all four criteria with scene-specific thresholds
    let criterion1 = cost_ratio <= cost_threshold;
    let criterion2 = iv_skew >= iv_threshold;
    let criterion3 = net_delta >= delta_range.0 && net_delta <= delta_range.1;
    let criterion4 = buy_abs >= buy_delta_range.0 && buy_abs <= buy_delta_range.1;

    let is_super = criterion1 && criterion2 && criterion3 && criterion4;

    if is_super {
        (
            true,
            format!(
                "AAA级({}) 成本{:.1}% IV+{:.1}% Δ{:.2} 买Δ{:.2}",
                scene.name_cn(),
                cost_ratio * 100.0,
                iv_skew * 100.0,
                net_delta,
                buy_abs
            )
        )
    } else {
        // Build failure reason with scene-specific thresholds
        let mut reasons = Vec::new();
        if !criterion1 {
            reasons.push(format!("成本{:.1}%>{:.0}%", cost_ratio * 100.0, cost_threshold * 100.0));
        }
        if !criterion2 {
            reasons.push(format!("IV{:.1}%<{:.0}%", iv_skew * 100.0, iv_threshold * 100.0));
        }
        if !criterion3 {
            reasons.push(format!("NetΔ{:.2}∉[{:.2},{:.2}]", net_delta, delta_range.0, delta_range.1));
        }
        if !criterion4 {
            reasons.push(format!("买Δ{:.2}∉[{:.2},{:.2}]", buy_abs, buy_delta_range.0, buy_delta_range.1));
        }

        (false, format!("未达AAA({}): {}", scene.name_cn(), reasons.join(", ")))
    }
}

/// Formula 1: Cost-Width Ratio (成本宽度比) with Delta Filter
/// net_cost / width = (buy_price - sell_price) / |sell_strike - buy_strike|
/// 
/// Audit Improvements (2026-03-05):
/// - Level 1 now requires net_delta >= 0.15 to avoid "probability trap"
/// - Filters out deep OTM spreads with <5% win probability
/// - Net Delta = |buy_delta| - |sell_delta| represents combo's directional exposure
pub fn calc_cost_width(
    buy_price: f64,
    sell_price: f64,
    buy_strike: f64,
    sell_strike: f64,
    buy_delta: f64,
    sell_delta: f64,
) -> FormulaResult {
    let width = (sell_strike - buy_strike).abs();
    if width == 0.0 {
        return (1.0, 4, "宽度为0".to_string());
    }
    let net_cost = buy_price - sell_price;
    let ratio = net_cost / width;
    
    // Calculate net delta (directional exposure of the spread)
    let net_delta = buy_delta.abs() - sell_delta.abs();

    if ratio <= 0.0 {
        // Negative cost (credit spread) - always Level 1
        (ratio, 1, format!("负成本 ({:.1}%)", ratio * 100.0))
    } else if ratio <= 0.20 {
        // Level 1: Cost ≤20% AND net_delta ≥0.15 (avoid lottery tickets)
        if net_delta >= 0.15 {
            (ratio, 1, format!("≤20% ({:.1}%) Δ{:.2}", ratio * 100.0, net_delta))
        } else {
            // Downgrade to Level 2 if delta too low (probability trap)
            (ratio, 2, format!("≤20% ({:.1}%) 低Δ{:.2}", ratio * 100.0, net_delta))
        }
    } else if ratio <= 0.33 {
        (ratio, 2, format!("≤33% ({:.1}%)", ratio * 100.0))
    } else if ratio <= 0.40 {
        (ratio, 3, format!("≤40% ({:.1}%)", ratio * 100.0))
    } else {
        (ratio, 4, format!(">40% ({:.1}%)", ratio * 100.0))
    }
}

/// Formula 2: IV Skew Arbitrage (IV偏度套利) with Vega Weighting
///
/// Audit Improvements (2026-03-05):
/// - Adjusted thresholds: Level 1 from >10% to >8%, Level 2 from >5% to >4%
/// - Added vega-weighted IV difference to account for vega asymmetry
/// - Note: This formula is designed for VERTICAL spreads (same expiry date)
///   Calendar spreads have natural IV term structure and should not use this formula
///
/// Formula: vega_weighted_skew = (sell_vega * sell_iv - buy_vega * buy_iv) / (buy_vega + sell_vega)
/// Fallback: If vega data unavailable, use raw IV skew = sell_iv - buy_iv
pub fn calc_iv_skew(buy_iv: f64, sell_iv: f64, buy_vega: f64, sell_vega: f64) -> FormulaResult {
    // Calculate vega-weighted IV skew if vega data is available
    let (skew, is_vega_weighted) = if buy_vega > 0.0 && sell_vega > 0.0 {
        let total_vega = buy_vega + sell_vega;
        let weighted_skew = (sell_vega * sell_iv - buy_vega * buy_iv) / total_vega;
        (weighted_skew, true)
    } else {
        // Fallback to raw IV difference if vega unavailable
        (sell_iv - buy_iv, false)
    };

    let label_suffix = if is_vega_weighted { " Vega加权" } else { "" };

    if skew >= 0.08 {
        (skew, 1, format!(">8% (+{:.2}%){}", skew * 100.0, label_suffix))
    } else if skew >= 0.04 {
        (skew, 2, format!(">4% (+{:.2}%){}", skew * 100.0, label_suffix))
    } else if skew > 0.0 {
        (skew, 3, format!(">0% (+{:.2}%){}", skew * 100.0, label_suffix))
    } else {
        (skew, 4, format!("≤0% ({:.2}%){}", skew * 100.0, label_suffix))
    }
}

/// Formula 3: Delta Combo (Delta胜率搭配) with Quality Filters
///
/// Audit Improvements (2026-03-05):
/// - Added buy_delta baseline filter to distinguish ATM→OTM vs deep OTM→deeper OTM
/// - Added sell_delta minimum (≥0.15) to avoid extremely OTM options with minimal premium
/// - Enhanced level logic to balance win probability vs gamma risk
///
/// Formula: net_delta = |buy_delta| - |sell_delta|
///
/// Quality Filters:
/// - Level 1 requires: net_delta in [0.15, 0.25] AND buy_delta ≥ 0.25 AND sell_delta ≥ 0.15
/// - Level 2 requires: net_delta in [0.10, 0.35] AND sell_delta ≥ 0.10
/// - Downgrade if filters not met
pub fn calc_delta_combo(buy_delta: f64, sell_delta: f64) -> FormulaResult {
    let net = buy_delta.abs() - sell_delta.abs();
    let buy_abs = buy_delta.abs();
    let sell_abs = sell_delta.abs();

    // Level 1: Golden zone with quality filters
    if (0.15..=0.25).contains(&net) {
        // Check buy_delta baseline (avoid deep OTM spreads)
        if buy_abs < 0.25 {
            // Downgrade: Deep OTM spread (low win probability)
            return (net, 2, format!("0.15~0.25 ({:.3}) 深虚Δ{:.2}", net, buy_abs));
        }
        // Check sell_delta minimum (avoid selling extremely OTM)
        if sell_abs < 0.15 {
            // Downgrade: Selling too far OTM (minimal premium capture)
            return (net, 2, format!("0.15~0.25 ({:.3}) 卖腿过虚Δ{:.2}", net, sell_abs));
        }
        // Perfect: Good net delta + reasonable buy/sell positions
        (net, 1, format!("0.15~0.25 ({:.3}) 买Δ{:.2} 卖Δ{:.2}", net, buy_abs, sell_abs))
    }
    // Level 2: Acceptable range with minimum sell_delta
    else if (0.10..=0.35).contains(&net) {
        if sell_abs < 0.10 {
            // Downgrade: Selling extremely OTM
            (net, 3, format!("0.10~0.35 ({:.3}) 卖腿极虚Δ{:.2}", net, sell_abs))
        } else {
            (net, 2, format!("0.10~0.35 ({:.3}) 买Δ{:.2} 卖Δ{:.2}", net, buy_abs, sell_abs))
        }
    }
    // Level 3: Positive net delta
    else if net > 0.0 {
        (net, 3, format!(">0 ({:.3}) 买Δ{:.2} 卖Δ{:.2}", net, buy_abs, sell_abs))
    }
    // Level 4: Negative or zero net delta
    else {
        (net, 4, format!("≤0 ({:.3}) 买Δ{:.2} 卖Δ{:.2}", net, buy_abs, sell_abs))
    }
}

/// Dispatch to the right formula calculation
pub fn calc_formula(
    formula: FormulaType,
    buy_price: f64,
    sell_price: f64,
    buy_strike: f64,
    sell_strike: f64,
    buy_iv: f64,
    sell_iv: f64,
    buy_delta: f64,
    sell_delta: f64,
    buy_vega: f64,
    sell_vega: f64,
) -> FormulaResult {
    match formula {
        FormulaType::CostWidth => calc_cost_width(buy_price, sell_price, buy_strike, sell_strike, buy_delta, sell_delta),
        FormulaType::IvSkew => calc_iv_skew(buy_iv, sell_iv, buy_vega, sell_vega),
        FormulaType::Delta => calc_delta_combo(buy_delta, sell_delta),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_cost_width_perfect() {
        // net_cost = 10 - 8.5 = 1.5, width = |110 - 100| = 10, ratio = 0.15
        // net_delta = |0.60| - |0.30| = 0.30 >= 0.15 → Level 1
        let (val, level, _) = calc_cost_width(10.0, 8.5, 100.0, 110.0, 0.60, 0.30);
        assert!((val - 0.15).abs() < 1e-9);
        assert_eq!(level, 1);
    }

    #[test]
    fn test_cost_width_low_delta() {
        // ratio = 0.15 (good) but net_delta = 0.10 < 0.15 → downgrade to Level 2
        let (val, level, desc) = calc_cost_width(10.0, 8.5, 100.0, 110.0, 0.15, 0.05);
        assert!((val - 0.15).abs() < 1e-9);
        assert_eq!(level, 2); // Downgraded due to low delta
        assert!(desc.contains("低Δ"));
    }

    #[test]
    fn test_cost_width_passing() {
        // ratio = 3/10 = 0.30
        let (val, level, _) = calc_cost_width(8.0, 5.0, 100.0, 110.0, 0.40, 0.20);
        assert!((val - 0.30).abs() < 1e-9);
        assert_eq!(level, 2);
    }

    #[test]
    fn test_cost_width_marginal() {
        // ratio = 3.5/10 = 0.35
        let (val, level, _) = calc_cost_width(8.5, 5.0, 100.0, 110.0, 0.35, 0.20);
        assert!((val - 0.35).abs() < 1e-9);
        assert_eq!(level, 3);
    }

    #[test]
    fn test_cost_width_all() {
        // ratio = 5/10 = 0.50
        let (val, level, _) = calc_cost_width(10.0, 5.0, 100.0, 110.0, 0.40, 0.25);
        assert!((val - 0.50).abs() < 1e-9);
        assert_eq!(level, 4);
    }

    #[test]
    fn test_cost_width_negative() {
        // sell_price > buy_price → negative cost (credit spread)
        let (val, level, _) = calc_cost_width(3.0, 5.0, 100.0, 110.0, 0.30, 0.20);
        assert!(val < 0.0);
        assert_eq!(level, 1);
    }

    #[test]
    fn test_cost_width_zero_width() {
        let (val, level, _) = calc_cost_width(10.0, 5.0, 100.0, 100.0, 0.50, 0.30);
        assert_eq!(val, 1.0);
        assert_eq!(level, 4);
    }

    #[test]
    fn test_iv_skew_level1_raw() {
        // Raw IV skew (no vega): 0.35 - 0.20 = 0.15 (15%) → Level 1 (>8%)
        let (val, level, _) = calc_iv_skew(0.20, 0.35, 0.0, 0.0);
        assert!((val - 0.15).abs() < 1e-9);
        assert_eq!(level, 1);
    }

    #[test]
    fn test_iv_skew_level1_vega_weighted() {
        // Vega-weighted: sell_vega=10, sell_iv=0.30, buy_vega=15, buy_iv=0.20
        // weighted = (10*0.30 - 15*0.20) / (10+15) = (3.0 - 3.0) / 25 = 0.0
        // But let's test a real Level 1 case:
        // sell_vega=15, sell_iv=0.35, buy_vega=10, buy_iv=0.20
        // weighted = (15*0.35 - 10*0.20) / 25 = (5.25 - 2.0) / 25 = 0.13 (13%) → Level 1
        let (val, level, _) = calc_iv_skew(0.20, 0.35, 10.0, 15.0);
        assert!((val - 0.13).abs() < 1e-2);
        assert_eq!(level, 1);
    }

    #[test]
    fn test_iv_skew_level2() {
        // Raw IV: 0.27 - 0.20 = 0.07 (7%) → Level 2 (>4%)
        let (val, level, _) = calc_iv_skew(0.20, 0.27, 0.0, 0.0);
        assert!((val - 0.07).abs() < 1e-9);
        assert_eq!(level, 2);
    }

    #[test]
    fn test_iv_skew_level3() {
        // Raw IV: 0.22 - 0.20 = 0.02 (2%) → Level 3 (>0%)
        let (val, level, _) = calc_iv_skew(0.20, 0.22, 0.0, 0.0);
        assert!((val - 0.02).abs() < 1e-9);
        assert_eq!(level, 3);
    }

    #[test]
    fn test_iv_skew_negative() {
        // Negative skew: buying higher IV than selling
        let (val, level, _) = calc_iv_skew(0.30, 0.20, 0.0, 0.0);
        assert!(val < 0.0);
        assert_eq!(level, 4);
    }

    #[test]
    fn test_iv_skew_vega_asymmetry() {
        // Test vega asymmetry case from audit:
        // Buy ATM (high vega=20), Sell deep OTM (low vega=2)
        // Raw IV diff: 0.30 - 0.20 = 0.10 (10%) would be Level 1 in old system
        // Vega-weighted: (2*0.30 - 20*0.20) / 22 = (0.6 - 4.0) / 22 = -0.154 → Level 4
        // This correctly identifies that selling low-vega OTM doesn't capture much value
        let (val, level, _) = calc_iv_skew(0.20, 0.30, 20.0, 2.0);
        assert!(val < 0.0);
        assert_eq!(level, 4);
    }

    #[test]
    fn test_delta_golden_perfect() {
        // Perfect Level 1: net=0.20, buy_delta=0.50 (≥0.25), sell_delta=0.30 (≥0.15)
        let (val, level, desc) = calc_delta_combo(0.50, 0.30);
        assert!((val - 0.20).abs() < 1e-9);
        assert_eq!(level, 1);
        assert!(desc.contains("买Δ0.50"));
        assert!(desc.contains("卖Δ0.30"));
    }

    #[test]
    fn test_delta_golden_deep_otm() {
        // Downgrade: net=0.20 but buy_delta=0.22 < 0.25 (deep OTM spread)
        let (val, level, desc) = calc_delta_combo(0.22, 0.02);
        assert!((val - 0.20).abs() < 1e-9);
        assert_eq!(level, 2); // Downgraded from Level 1
        assert!(desc.contains("深虚"));
    }

    #[test]
    fn test_delta_golden_sell_too_otm() {
        // Downgrade: net=0.20 but sell_delta=0.10 < 0.15 (selling too far OTM)
        let (val, level, desc) = calc_delta_combo(0.30, 0.10);
        assert!((val - 0.20).abs() < 1e-9);
        assert_eq!(level, 2); // Downgraded from Level 1
        assert!(desc.contains("卖腿过虚"));
    }

    #[test]
    fn test_delta_acceptable() {
        // Level 2: net=0.30, sell_delta=0.15 (≥0.10)
        let (val, level, desc) = calc_delta_combo(0.45, 0.15);
        assert!((val - 0.30).abs() < 1e-9);
        assert_eq!(level, 2);
        assert!(desc.contains("0.10~0.35"));
    }

    #[test]
    fn test_delta_acceptable_sell_extreme_otm() {
        // Downgrade: net=0.30 but sell_delta=0.05 < 0.10 (extremely OTM)
        let (val, level, desc) = calc_delta_combo(0.35, 0.05);
        assert!((val - 0.30).abs() < 1e-9);
        assert_eq!(level, 3); // Downgraded from Level 2
        assert!(desc.contains("卖腿极虚"));
    }

    #[test]
    fn test_delta_positive() {
        // Level 3: net=0.50 (outside golden/acceptable range)
        let (val, level, _) = calc_delta_combo(0.80, 0.30);
        assert!((val - 0.50).abs() < 1e-9);
        assert_eq!(level, 3);
    }

    #[test]
    fn test_delta_negative() {
        // Level 4: net=-0.30 (negative net delta)
        let (val, level, _) = calc_delta_combo(0.20, 0.50);
        assert!((val - (-0.30)).abs() < 1e-9);
        assert_eq!(level, 4);
    }
}
