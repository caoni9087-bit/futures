use std::collections::HashMap;

use crate::formula::{calc_formula, check_super_level1};
use crate::types::*;

/// Group options by month
fn group_by_month(options: &[OptionData]) -> HashMap<String, Vec<&OptionData>> {
    let mut map: HashMap<String, Vec<&OptionData>> = HashMap::new();
    for opt in options {
        map.entry(opt.month.clone()).or_default().push(opt);
    }
    map
}

/// Check if a pair passes a formula at the given max_level, return SpreadCombo if so
fn check_pair(
    buy: &OptionData,
    sell: &OptionData,
    direction: SpreadDirection,
    formula: FormulaType,
    max_level: u8,
    multiplier: f64,
    product: &str,
    scene: MarketScene,
) -> Option<SpreadCombo> {
    // Basic filters
    if buy.price <= 0.0 || sell.price <= 0.0 || buy.strike == sell.strike {
        return None;
    }

    let (value, level, desc) = calc_formula(
        formula,
        buy.price,
        sell.price,
        buy.strike,
        sell.strike,
        buy.iv,
        sell.iv,
        buy.delta,
        sell.delta,
        buy.vega,
        sell.vega,
    );

    if level > max_level {
        return None;
    }

    // Point-based values (for ratio calculations)
    let net_cost_points = buy.price - sell.price;
    let width_points = (sell.strike - buy.strike).abs();
    let max_profit_points = if net_cost_points > 0.0 {
        width_points - net_cost_points
    } else {
        width_points + net_cost_points.abs()
    };

    // Real money values (points * multiplier = yuan per contract)
    let net_cost_money = net_cost_points * multiplier;
    let width_money = width_points * multiplier;
    let max_profit_money = max_profit_points * multiplier;

    // Risk-reward based on net cost
    let risk_reward = if net_cost_money > 0.0 {
        RiskReward::Finite((max_profit_money / net_cost_money * 100.0).round() / 100.0)
    } else {
        RiskReward::Infinite
    };

    // Check Super Level 1 (AAA级) with market scene
    let (is_super_level1, super_level1_desc) = check_super_level1(
        buy.price,
        sell.price,
        buy.strike,
        sell.strike,
        buy.iv,
        sell.iv,
        buy.delta,
        sell.delta,
        buy.vega,
        sell.vega,
        scene,
    );

    Some(SpreadCombo {
        direction,
        month: buy.month.clone(),
        product: product.to_string(),
        formula,
        level,
        level_name: level_name(formula, level).to_string(),
        desc,
        value,
        net_cost: (net_cost_points * 100.0).round() / 100.0,
        width: (width_points * 100.0).round() / 100.0,
        max_profit: (max_profit_points * 100.0).round() / 100.0,
        risk_reward,
        net_cost_money: (net_cost_money * 100.0).round() / 100.0,
        width_money: (width_money * 100.0).round() / 100.0,
        max_profit_money: (max_profit_money * 100.0).round() / 100.0,
        multiplier,
        buy_code: buy.code.clone(),
        buy_strike: buy.strike,
        buy_price: buy.price,
        buy_iv: buy.iv,
        buy_delta: buy.delta,
        buy_vol: buy.volume,
        buy_vega: buy.vega,
        sell_code: sell.code.clone(),
        sell_strike: sell.strike,
        sell_price: sell.price,
        sell_iv: sell.iv,
        sell_delta: sell.delta,
        sell_vol: sell.volume,
        sell_vega: sell.vega,
        is_super_level1,
        super_level1_desc,
    })
}

/// Sort combos by formula-specific criteria
fn sort_combos(combos: &mut [SpreadCombo], formula: FormulaType) {
    match formula {
        FormulaType::CostWidth => {
            combos.sort_by(|a, b| a.value.abs().partial_cmp(&b.value.abs()).unwrap());
        }
        FormulaType::IvSkew => {
            combos.sort_by(|a, b| b.value.partial_cmp(&a.value).unwrap());
        }
        FormulaType::Delta => {
            combos.sort_by(|a, b| {
                (a.value - 0.20)
                    .abs()
                    .partial_cmp(&(b.value - 0.20).abs())
                    .unwrap()
            });
        }
    }
}

/// Main scan function — ports scan_by_formula from Python
pub fn scan(options: &[OptionData], config: &ScanConfig) -> ScanResult {
    let by_month = group_by_month(options);
    let mut result = ScanResult::new(&config.formulas);

    for (_month, opts) in &by_month {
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

        // Bull Call Spread: buy lower strike, sell higher strike
        if calls.len() >= 2 {
            for i in 0..calls.len() {
                for j in (i + 1)..calls.len() {
                    let buy = calls[i];
                    let sell = calls[j];
                    if buy.strike >= sell.strike {
                        continue;
                    }
                    for &formula in &config.formulas {
                        if let Some(combo) =
                            check_pair(buy, sell, SpreadDirection::BullCall, formula, config.max_level, config.multiplier, &config.product, config.scene)
                        {
                            let key = serde_json::to_value(formula)
                                .unwrap()
                                .as_str()
                                .unwrap()
                                .to_string();
                            if let Some(levels) = result.results.get_mut(&key) {
                                if let Some(vec) = levels.get_mut(&combo.level) {
                                    vec.push(combo);
                                }
                            }
                        }
                    }
                }
            }
        }

        // Bear Put Spread: buy higher strike, sell lower strike
        if puts.len() >= 2 {
            for i in 0..puts.len() {
                for j in (i + 1)..puts.len() {
                    let sell = puts[i];
                    let buy = puts[j];
                    if buy.strike <= sell.strike {
                        continue;
                    }
                    for &formula in &config.formulas {
                        if let Some(combo) =
                            check_pair(buy, sell, SpreadDirection::BearPut, formula, config.max_level, config.multiplier, &config.product, config.scene)
                        {
                            let key = serde_json::to_value(formula)
                                .unwrap()
                                .as_str()
                                .unwrap()
                                .to_string();
                            if let Some(levels) = result.results.get_mut(&key) {
                                if let Some(vec) = levels.get_mut(&combo.level) {
                                    vec.push(combo);
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    // Sort and truncate each formula/level
    for formula in &config.formulas {
        let key = serde_json::to_value(formula)
            .unwrap()
            .as_str()
            .unwrap()
            .to_string();
        if let Some(levels) = result.results.get_mut(&key) {
            for level in 1..=4u8 {
                if let Some(combos) = levels.get_mut(&level) {
                    sort_combos(combos, *formula);
                    combos.truncate(config.top_n);
                }
            }
        }
    }

    result
}

#[cfg(test)]
mod tests {
    use super::*;

    fn make_option(code: &str, price: f64, strike: f64, iv: f64, delta: f64, opt_type: OptionType, month: &str) -> OptionData {
        OptionData {
            code: code.to_string(),
            price,
            strike,
            iv,
            delta,
            gamma: 0.0,
            vega: 0.0,
            theta: 0.0,
            rho: 0.0,
            oi: 0.0,
            volume: 0.0,
            opt_type,
            month: month.to_string(),
        }
    }

    #[test]
    fn test_scan_bull_call() {
        let options = vec![
            make_option("fu2509C3000", 150.0, 3000.0, 0.25, 0.60, OptionType::Call, "2509"),
            make_option("fu2509C3100", 80.0, 3100.0, 0.22, 0.40, OptionType::Call, "2509"),
            make_option("fu2509C3200", 30.0, 3200.0, 0.20, 0.20, OptionType::Call, "2509"),
        ];
        let config = ScanConfig {
            formulas: vec![FormulaType::CostWidth],
            max_level: 4,
            top_n: 10,
            multiplier: 10.0,
            product: "test".to_string(),
            scene: MarketScene::Common,
        };
        let result = scan(&options, &config);
        let cw = result.results.get("cost_width").unwrap();
        let total: usize = cw.values().map(|v| v.len()).sum();
        // 3 calls → 3 pairs: (3000,3100), (3000,3200), (3100,3200)
        assert!(total > 0, "Should find at least one bull call spread");

        // Verify all are Bull Call
        for combos in cw.values() {
            for c in combos {
                assert_eq!(c.direction, SpreadDirection::BullCall);
                assert!(c.buy_strike < c.sell_strike);
            }
        }
    }

    #[test]
    fn test_scan_bear_put() {
        let options = vec![
            make_option("fu2509P3000", 30.0, 3000.0, 0.20, -0.20, OptionType::Put, "2509"),
            make_option("fu2509P3100", 80.0, 3100.0, 0.22, -0.40, OptionType::Put, "2509"),
            make_option("fu2509P3200", 150.0, 3200.0, 0.25, -0.60, OptionType::Put, "2509"),
        ];
        let config = ScanConfig {
            formulas: vec![FormulaType::CostWidth],
            max_level: 4,
            top_n: 10,
            multiplier: 10.0,
            product: "test".to_string(),
            scene: MarketScene::Common,
        };
        let result = scan(&options, &config);
        let cw = result.results.get("cost_width").unwrap();
        let total: usize = cw.values().map(|v| v.len()).sum();
        assert!(total > 0, "Should find at least one bear put spread");

        for combos in cw.values() {
            for c in combos {
                assert_eq!(c.direction, SpreadDirection::BearPut);
                assert!(c.buy_strike > c.sell_strike);
            }
        }
    }

    #[test]
    fn test_scan_respects_max_level() {
        let options = vec![
            // cost_width ratio = 70/100 = 0.70 → level 4
            make_option("fu2509C3000", 100.0, 3000.0, 0.25, 0.60, OptionType::Call, "2509"),
            make_option("fu2509C3100", 30.0, 3100.0, 0.22, 0.40, OptionType::Call, "2509"),
        ];
        let config = ScanConfig {
            formulas: vec![FormulaType::CostWidth],
            max_level: 2, // Only allow level 1 and 2
            top_n: 10,
            multiplier: 10.0,
            product: "test".to_string(),
            scene: MarketScene::Common,
        };
        let result = scan(&options, &config);
        let cw = result.results.get("cost_width").unwrap();
        let total: usize = cw.values().map(|v| v.len()).sum();
        assert_eq!(total, 0, "Level 4 combo should be filtered out at max_level=2");
    }

    #[test]
    fn test_scan_truncates_top_n() {
        // Create many options to generate many pairs
        let mut options = Vec::new();
        for i in 0..20 {
            let strike = 3000.0 + (i as f64) * 50.0;
            let price = 200.0 - (i as f64) * 8.0;
            options.push(make_option(
                &format!("fu2509C{}", strike as i32),
                price, strike, 0.25, 0.50 - (i as f64) * 0.02,
                OptionType::Call, "2509",
            ));
        }
        let config = ScanConfig {
            formulas: vec![FormulaType::CostWidth],
            max_level: 4,
            top_n: 5,
            multiplier: 10.0,
            product: "test".to_string(),
            scene: MarketScene::Common,
        };
        let result = scan(&options, &config);
        let cw = result.results.get("cost_width").unwrap();
        for combos in cw.values() {
            assert!(combos.len() <= 5, "Each level should have at most top_n combos");
        }
    }
}
