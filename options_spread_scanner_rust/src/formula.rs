use crate::types::FormulaType;

/// Formula result: (value, level 1-4, description)
pub type FormulaResult = (f64, u8, String);

/// Formula 1: Cost-Width Ratio (成本宽度比)
/// net_cost / width = (buy_price - sell_price) / |sell_strike - buy_strike|
pub fn calc_cost_width(
    buy_price: f64,
    sell_price: f64,
    buy_strike: f64,
    sell_strike: f64,
) -> FormulaResult {
    let width = (sell_strike - buy_strike).abs();
    if width == 0.0 {
        return (1.0, 4, "宽度为0".to_string());
    }
    let net_cost = buy_price - sell_price;
    let ratio = net_cost / width;

    if ratio <= 0.0 {
        (ratio, 1, format!("负成本 ({:.1}%)", ratio * 100.0))
    } else if ratio <= 0.20 {
        (ratio, 1, format!("≤20% ({:.1}%)", ratio * 100.0))
    } else if ratio <= 0.33 {
        (ratio, 2, format!("≤33% ({:.1}%)", ratio * 100.0))
    } else if ratio <= 0.40 {
        (ratio, 3, format!("≤40% ({:.1}%)", ratio * 100.0))
    } else {
        (ratio, 4, format!(">40% ({:.1}%)", ratio * 100.0))
    }
}

/// Formula 2: IV Skew (IV偏度套利)
/// skew = sell_iv - buy_iv
pub fn calc_iv_skew(buy_iv: f64, sell_iv: f64) -> FormulaResult {
    let skew = sell_iv - buy_iv;

    if skew >= 0.10 {
        (skew, 1, format!(">10% (+{:.2}%)", skew * 100.0))
    } else if skew >= 0.05 {
        (skew, 2, format!(">5% (+{:.2}%)", skew * 100.0))
    } else if skew > 0.0 {
        (skew, 3, format!(">0% (+{:.2}%)", skew * 100.0))
    } else {
        (skew, 4, format!("≤0% ({:.2}%)", skew * 100.0))
    }
}

/// Formula 3: Delta Combo (Delta胜率搭配)
/// net = |buy_delta| - |sell_delta|
pub fn calc_delta_combo(buy_delta: f64, sell_delta: f64) -> FormulaResult {
    let net = buy_delta.abs() - sell_delta.abs();

    if (0.15..=0.25).contains(&net) {
        (net, 1, format!("0.15~0.25 ({:.3})", net))
    } else if (0.10..=0.35).contains(&net) {
        (net, 2, format!("0.10~0.35 ({:.3})", net))
    } else if net > 0.0 {
        (net, 3, format!(">0 ({:.3})", net))
    } else {
        (net, 4, format!("≤0 ({:.3})", net))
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
) -> FormulaResult {
    match formula {
        FormulaType::CostWidth => calc_cost_width(buy_price, sell_price, buy_strike, sell_strike),
        FormulaType::IvSkew => calc_iv_skew(buy_iv, sell_iv),
        FormulaType::Delta => calc_delta_combo(buy_delta, sell_delta),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn test_cost_width_perfect() {
        // net_cost = 10 - 5 = 5, width = |110 - 100| = 10, ratio = 0.5/1 = 0.15
        let (val, level, _) = calc_cost_width(10.0, 8.5, 100.0, 110.0);
        assert!((val - 0.15).abs() < 1e-9);
        assert_eq!(level, 1);
    }

    #[test]
    fn test_cost_width_passing() {
        // ratio = 3/10 = 0.30
        let (val, level, _) = calc_cost_width(8.0, 5.0, 100.0, 110.0);
        assert!((val - 0.30).abs() < 1e-9);
        assert_eq!(level, 2);
    }

    #[test]
    fn test_cost_width_marginal() {
        // ratio = 3.5/10 = 0.35
        let (val, level, _) = calc_cost_width(8.5, 5.0, 100.0, 110.0);
        assert!((val - 0.35).abs() < 1e-9);
        assert_eq!(level, 3);
    }

    #[test]
    fn test_cost_width_all() {
        // ratio = 5/10 = 0.50
        let (val, level, _) = calc_cost_width(10.0, 5.0, 100.0, 110.0);
        assert!((val - 0.50).abs() < 1e-9);
        assert_eq!(level, 4);
    }

    #[test]
    fn test_cost_width_negative() {
        // sell_price > buy_price → negative cost
        let (val, level, _) = calc_cost_width(3.0, 5.0, 100.0, 110.0);
        assert!(val < 0.0);
        assert_eq!(level, 1);
    }

    #[test]
    fn test_cost_width_zero_width() {
        let (val, level, _) = calc_cost_width(10.0, 5.0, 100.0, 100.0);
        assert_eq!(val, 1.0);
        assert_eq!(level, 4);
    }

    #[test]
    fn test_iv_skew_epic() {
        let (val, level, _) = calc_iv_skew(0.20, 0.35);
        assert!((val - 0.15).abs() < 1e-9);
        assert_eq!(level, 1);
    }

    #[test]
    fn test_iv_skew_passing() {
        let (val, level, _) = calc_iv_skew(0.20, 0.27);
        assert!((val - 0.07).abs() < 1e-9);
        assert_eq!(level, 2);
    }

    #[test]
    fn test_iv_skew_marginal() {
        let (val, level, _) = calc_iv_skew(0.20, 0.22);
        assert!((val - 0.02).abs() < 1e-9);
        assert_eq!(level, 3);
    }

    #[test]
    fn test_iv_skew_negative() {
        let (val, level, _) = calc_iv_skew(0.30, 0.20);
        assert!(val < 0.0);
        assert_eq!(level, 4);
    }

    #[test]
    fn test_delta_golden() {
        // net = 0.50 - 0.30 = 0.20
        let (val, level, _) = calc_delta_combo(0.50, 0.30);
        assert!((val - 0.20).abs() < 1e-9);
        assert_eq!(level, 1);
    }

    #[test]
    fn test_delta_acceptable() {
        // net = 0.45 - 0.15 = 0.30
        let (val, level, _) = calc_delta_combo(0.45, 0.15);
        assert!((val - 0.30).abs() < 1e-9);
        assert_eq!(level, 2);
    }

    #[test]
    fn test_delta_positive() {
        // net = 0.80 - 0.30 = 0.50
        let (val, level, _) = calc_delta_combo(0.80, 0.30);
        assert!((val - 0.50).abs() < 1e-9);
        assert_eq!(level, 3);
    }

    #[test]
    fn test_delta_negative() {
        // net = 0.20 - 0.50 = -0.30
        let (val, level, _) = calc_delta_combo(0.20, 0.50);
        assert!((val - (-0.30)).abs() < 1e-9);
        assert_eq!(level, 4);
    }
}
