use std::collections::HashMap;
use std::fs;
use std::path::PathBuf;

use clap::Parser;
use dotenv;
use options_spread_scanner::{
    api_config, fetcher, OptionData, OptionType,
};

const RESULT_DIR: &str = "result";

#[derive(Parser)]
#[command(name = "iron-condor-scanner")]
#[command(about = "铁鹰式价差扫描器 - 震荡市场专用")]
struct Cli {
    #[arg(short, long, default_value = "iron_condor_report")]
    output: String,

    #[arg(short = 'F', long, default_value = "html")]
    format: String,

    #[arg(short, long)]
    symbol: Option<String>,

    #[arg(short, long, default_value = "1")]
    months: usize,

    /// Maximum quality level to show (1-4, default: 2)
    #[arg(short, long, default_value = "2")]
    level: u8,

    /// Top N results per quality level
    #[arg(short, long, default_value = "10")]
    top: usize,

    /// Minimum credit-to-width ratio (default: 0.30 = 30%)
    #[arg(long, default_value = "0.30")]
    min_credit_ratio: f64,

    /// Maximum total short delta (default: 0.30 = 30%)
    #[arg(long, default_value = "0.30")]
    max_short_delta: f64,

    /// Minimum wing symmetry ratio (default: 0.80 = 80%)
    #[arg(long, default_value = "0.80")]
    min_symmetry: f64,

    /// Target delta for short legs (default: 0.20)
    #[arg(long, default_value = "0.20")]
    target_delta: f64,

    /// Wing width in points (distance between short and long legs)
    #[arg(long, default_value = "100")]
    wing_width: f64,

    /// Minimum volume for each leg (0 to disable)
    #[arg(long, default_value = "100")]
    min_vol: f64,

    /// Minimum abs(delta) for each leg (0 to disable)
    #[arg(long, default_value = "0.05")]
    min_delta: f64,

    /// Minimum risk-reward ratio (0 to disable)
    #[arg(long, default_value = "0.3")]
    min_rr: f64,

    /// Minimum max profit in yuan (0 to disable)
    #[arg(long, default_value = "1000")]
    min_profit: f64,

    /// Show only Super Level 1 (Asymmetric Iron Condor) opportunities
    #[arg(long, default_value = "false")]
    super_only: bool,

    /// Market scene for Super Level 1 criteria (common, crash_bottom, high_consolidation, rally_fading)
    #[arg(long, default_value = "common")]
    scene: String,
}

#[derive(Debug, Clone)]
struct IronCondor {
    product: String,
    month: String,

    // Call spread (upper wing)
    buy_call_code: String,
    buy_call_strike: f64,
    buy_call_price: f64,
    buy_call_delta: f64,
    buy_call_vol: f64,

    sell_call_code: String,
    sell_call_strike: f64,
    sell_call_price: f64,
    sell_call_delta: f64,
    sell_call_vol: f64,

    // Put spread (lower wing)
    sell_put_code: String,
    sell_put_strike: f64,
    sell_put_price: f64,
    sell_put_delta: f64,
    sell_put_vol: f64,

    buy_put_code: String,
    buy_put_strike: f64,
    buy_put_price: f64,
    buy_put_delta: f64,
    buy_put_vol: f64,

    // Metrics
    call_wing_width: f64,
    put_wing_width: f64,
    total_credit: f64,
    total_credit_money: f64,
    max_loss: f64,
    max_loss_money: f64,
    credit_to_width_ratio: f64,
    profit_zone_width: f64,
    multiplier: f64,

    // Audit metrics
    total_short_delta: f64,
    wing_symmetry: f64,
    quality_level: u8,
    quality_name: String,

    // Super Level 1 metrics (Asymmetric Iron Condor)
    iv_skew_gap: f64,           // IV_Put - IV_Call
    efficiency_score: f64,       // E = (Credit/Width) * (1 + Skew/IV_Call)
    balance_factor: f64,         // B = Min_Width / Max_Width
    net_delta: f64,              // Net delta of entire position
    is_super_level1: bool,       // Whether this qualifies as Super Level 1
}

fn find_iron_condors(
    options: &[OptionData],
    cli: &Cli,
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
                if cli.min_vol > 0.0 {
                    if sell_call.volume < cli.min_vol || buy_call.volume < cli.min_vol {
                        continue;
                    }
                }

                // Filter 2: Delta filter for call legs (minimum abs delta)
                if cli.min_delta > 0.0 {
                    if sell_call.delta.abs() < cli.min_delta || buy_call.delta.abs() < cli.min_delta {
                        continue;
                    }
                }

                // Check delta target for short call (flexible range)
                if sell_call.delta.abs() < cli.target_delta * 0.8
                    || sell_call.delta.abs() > cli.target_delta * 1.5 {
                    continue;
                }

                // Check wing width
                let call_wing = buy_call.strike - sell_call.strike;
                if (call_wing - cli.wing_width).abs() > cli.wing_width * 0.3 {
                    continue;
                }

                // Find put spreads (sell higher strike, buy lower strike)
                for k in 0..puts.len() {
                    for l in (k + 1)..puts.len() {
                        let buy_put = puts[k];
                        let sell_put = puts[l];

                        // Filter 1: Volume filter for put legs
                        if cli.min_vol > 0.0 {
                            if sell_put.volume < cli.min_vol || buy_put.volume < cli.min_vol {
                                continue;
                            }
                        }

                        // Filter 2: Delta filter for put legs (minimum abs delta)
                        if cli.min_delta > 0.0 {
                            if sell_put.delta.abs() < cli.min_delta || buy_put.delta.abs() < cli.min_delta {
                                continue;
                            }
                        }

                        // Check delta target for short put (flexible range)
                        if sell_put.delta.abs() < cli.target_delta * 0.8
                            || sell_put.delta.abs() > cli.target_delta * 1.5 {
                            continue;
                        }

                        // Check wing width
                        let put_wing = sell_put.strike - buy_put.strike;
                        if (put_wing - cli.wing_width).abs() > cli.wing_width * 0.3 {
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
                        if cli.min_profit > 0.0 && max_profit_money < cli.min_profit {
                            continue;
                        }

                        // Credit-to-width ratio
                        let credit_ratio = total_credit / max_wing;

                        if credit_ratio < cli.min_credit_ratio {
                            continue;
                        }

                        // Risk-reward ratio (for iron condors, this is credit/max_loss)
                        let risk_reward = total_credit / max_loss;

                        // Filter 3: Minimum risk-reward filter
                        if cli.min_rr > 0.0 && risk_reward < cli.min_rr {
                            continue;
                        }

                        // Audit Enhancement 1: Total Short Delta Check
                        let total_short_delta = sell_call.delta.abs() + sell_put.delta.abs();
                        if total_short_delta > cli.max_short_delta {
                            continue;
                        }

                        // Audit Enhancement 2: Wing Symmetry Check
                        let min_wing = call_wing.min(put_wing);
                        let wing_symmetry = min_wing / max_wing;
                        if wing_symmetry < cli.min_symmetry {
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
                        let balance_factor = wing_symmetry; // Already calculated above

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
                            sell_call_code: sell_call.code.clone(),
                            sell_call_strike: sell_call.strike,
                            sell_call_price: sell_call.price,
                            sell_call_delta: sell_call.delta,
                            sell_call_vol: sell_call.volume,
                            sell_put_code: sell_put.code.clone(),
                            sell_put_strike: sell_put.strike,
                            sell_put_price: sell_put.price,
                            sell_put_delta: sell_put.delta,
                            sell_put_vol: sell_put.volume,
                            buy_put_code: buy_put.code.clone(),
                            buy_put_strike: buy_put.strike,
                            buy_put_price: buy_put.price,
                            buy_put_delta: buy_put.delta,
                            buy_put_vol: buy_put.volume,
                            call_wing_width: call_wing,
                            put_wing_width: put_wing,
                            total_credit: total_credit,
                            total_credit_money,
                            max_loss,
                            max_loss_money,
                            credit_to_width_ratio: credit_ratio,
                            profit_zone_width: profit_zone,
                            multiplier,
                            total_short_delta,
                            wing_symmetry,
                            quality_level,
                            quality_name,
                            iv_skew_gap,
                            efficiency_score,
                            balance_factor,
                            net_delta,
                            is_super_level1,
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

    // Filter by level (keep only condors with quality_level <= cli.level)
    let mut filtered_condors: Vec<IronCondor> = condors
        .into_iter()
        .filter(|c| c.quality_level <= cli.level)
        .collect();

    // Apply top N filter per quality level
    if cli.top > 0 {
        let mut by_level: HashMap<u8, Vec<IronCondor>> = HashMap::new();
        for condor in filtered_condors {
            by_level.entry(condor.quality_level).or_default().push(condor);
        }

        let mut result = Vec::new();
        for level in 1..=cli.level {
            if let Some(mut condors_at_level) = by_level.remove(&level) {
                condors_at_level.truncate(cli.top);
                result.extend(condors_at_level);
            }
        }
        filtered_condors = result;
    }

    filtered_condors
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

fn generate_html_report(condors: &[IronCondor], cli: &Cli) -> String {
    let mut html = String::from(r#"<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>铁鹰式价差扫描报告</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 20px; background: #f5f5f5; }
        h1 { color: #2c3e50; }
        .summary { background: white; padding: 15px; border-radius: 8px; margin-bottom: 20px; }
        .condor { background: white; padding: 15px; margin-bottom: 15px; border-radius: 8px; border-left: 4px solid #3498db; }
        .condor.super { border-left-color: #9b59b6; border-left-width: 8px; background: linear-gradient(to right, #f8f5ff 0%, white 10%); box-shadow: 0 4px 6px rgba(155, 89, 182, 0.2); }
        .condor.perfect { border-left-color: #27ae60; }
        .condor.excellent { border-left-color: #2ecc71; }
        .condor.good { border-left-color: #f39c12; }
        .condor.marginal { border-left-color: #e74c3c; }
        .leg { display: inline-block; margin: 5px 10px; padding: 8px; background: #ecf0f1; border-radius: 4px; }
        .leg.buy { background: #e8f5e9; }
        .leg.sell { background: #ffebee; }
        .metrics { margin-top: 10px; padding: 10px; background: #f8f9fa; border-radius: 4px; }
        .metric { display: inline-block; margin-right: 20px; }
        .label { font-weight: bold; color: #555; }
        .value { color: #2c3e50; }
        .super-badge { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 5px 12px; border-radius: 4px; font-size: 13px; font-weight: bold; box-shadow: 0 2px 4px rgba(102, 126, 234, 0.3); }
        .perfect-badge { background: #27ae60; color: white; padding: 3px 8px; border-radius: 3px; font-size: 12px; }
        .excellent-badge { background: #2ecc71; color: white; padding: 3px 8px; border-radius: 3px; font-size: 12px; }
        .good-badge { background: #f39c12; color: white; padding: 3px 8px; border-radius: 3px; font-size: 12px; }
        .marginal-badge { background: #e74c3c; color: white; padding: 3px 8px; border-radius: 3px; font-size: 12px; }
        .audit-section { margin-top: 10px; padding: 10px; background: #e8f5e9; border-radius: 4px; border-left: 3px solid #27ae60; }
        .super-section { margin-top: 10px; padding: 12px; background: linear-gradient(to right, #f8f5ff 0%, #fff 100%); border-radius: 4px; border-left: 3px solid #9b59b6; }
        .audit-tag { display: inline-block; padding: 4px 10px; margin: 5px 5px 5px 0; border-radius: 4px; font-size: 12px; font-weight: bold; cursor: help; position: relative; }
        .audit-tag.pass { background: #e0e0e0; color: #666; }
        .audit-tag.fail { background: #ef5350; color: white; }
        .audit-tag .tooltip { visibility: hidden; width: 280px; background-color: #333; color: #fff; text-align: left; border-radius: 6px; padding: 10px; position: absolute; z-index: 1; bottom: 125%; left: 50%; margin-left: -140px; opacity: 0; transition: opacity 0.3s; font-size: 12px; font-weight: normal; line-height: 1.4; }
        .audit-tag .tooltip::after { content: ""; position: absolute; top: 100%; left: 50%; margin-left: -5px; border-width: 5px; border-style: solid; border-color: #333 transparent transparent transparent; }
        .audit-tag:hover .tooltip { visibility: visible; opacity: 1; }
        .product-section { margin-bottom: 20px; }
        .product-header { background: linear-gradient(135deg, #9b59b6 0%, #8e44ad 100%); color: white; padding: 12px 18px; border-radius: 8px; margin-bottom: 10px; font-weight: bold; font-size: 15px; cursor: pointer; display: flex; justify-content: space-between; align-items: center; user-select: none; }
        .product-header:hover { opacity: 0.9; }
        .product-header .toggle { transition: transform 0.3s; }
        .product-header.collapsed .toggle { transform: rotate(-90deg); }
        .product-content { max-height: 0; overflow: hidden; transition: max-height 0.3s ease-out; }
        .product-content.expanded { max-height: none; }
    </style>
    <script>
        function toggleProduct(id) {
            const content = document.getElementById('product-content-' + id);
            const header = document.getElementById('product-header-' + id);
            if (content.classList.contains('expanded')) {
                content.classList.remove('expanded');
                header.classList.add('collapsed');
            } else {
                content.classList.add('expanded');
                header.classList.remove('collapsed');
            }
        }
    </script>
</head>
<body>
    <h1>🦅 铁鹰式价差扫描报告</h1>
"#);

    // Summary
    let super_count = condors.iter().filter(|c| c.is_super_level1).count();
    let perfect_count = condors.iter().filter(|c| c.quality_level == 1).count();
    let excellent_count = condors.iter().filter(|c| c.quality_level == 2).count();
    let good_count = condors.iter().filter(|c| c.quality_level == 3).count();
    let marginal_count = condors.iter().filter(|c| c.quality_level == 4).count();

    html.push_str(&format!(r#"
    <div class="summary">
        <h2>扫描摘要</h2>
        <p>找到 <strong>{}</strong> 个铁鹰式组合</p>
        <h3>🏆 Super Level 1 (不对称铁鹰)</h3>
        <p style="color: #9b59b6; font-weight: bold;">Super Level 1: <strong>{}</strong> 个 - 收租比≥45%, 效率分数≥0.55, IV偏度>8%, Delta中性</p>
        <h3>质量等级分布</h3>
        <p>完美 (Level 1): <strong>{}</strong> 个 - 收租比≥40%, Short Delta≤30%, 对称性≥80%</p>
        <p>优秀 (Level 2): <strong>{}</strong> 个 - 收租比≥30%, Short Delta≤30%, 对称性≥80%</p>
        <p>及格 (Level 3): <strong>{}</strong> 个 - 收租比≥30% 但有风险隐患</p>
        <p>勉强 (Level 4): <strong>{}</strong> 个 - 收租比<30%</p>
        <h3>扫描参数</h3>
        <p>最低收租比要求: <strong>{:.1}%</strong></p>
        <p>最大Short Delta: <strong>{:.1}%</strong></p>
        <p>最小对称性: <strong>{:.1}%</strong></p>
        <p>目标Delta: <strong>{:.2}</strong></p>
        <p>翅膀宽度: <strong>{:.0} 点</strong></p>
    </div>
"#, condors.len(), super_count, perfect_count, excellent_count, good_count, marginal_count,
    cli.min_credit_ratio * 100.0, cli.max_short_delta * 100.0, cli.min_symmetry * 100.0,
    cli.target_delta, cli.wing_width));

    // Group condors by product
    let mut product_order: Vec<String> = Vec::new();
    let mut by_product: HashMap<String, Vec<&IronCondor>> = HashMap::new();
    for condor in condors {
        if !by_product.contains_key(&condor.product) {
            product_order.push(condor.product.clone());
        }
        by_product.entry(condor.product.clone()).or_default().push(condor);
    }

    for (idx, prod) in product_order.iter().enumerate() {
        let prod_condors = &by_product[prod];
        let prod_super = prod_condors.iter().filter(|c| c.is_super_level1).count();

        let collapsed_class = if idx == 0 { "" } else { " collapsed" };
        let expanded_class = if idx == 0 { " expanded" } else { "" };

        html.push_str(&format!(r#"
    <div class="product-section">
        <div id="product-header-{}" class="product-header{}" onclick="toggleProduct('{}')">
            <span>🦅 {} ({} 个组合, {} 个Super Level 1)</span>
            <span class="toggle">▼</span>
        </div>
        <div id="product-content-{}" class="product-content{}">
"#, idx, collapsed_class, idx, prod, prod_condors.len(), prod_super, idx, expanded_class));

    for condor in prod_condors {
        // Determine class and badge based on Super Level 1 first, then quality level
        let (class, badge): (&str, String) = if condor.is_super_level1 {
            ("condor super", r#"<span class="super-badge">🏆 Super Level 1 (不对称铁鹰)</span>"#.to_string())
        } else {
            match condor.quality_level {
                1 => ("condor perfect", r#"<span class="perfect-badge">完美</span>"#.to_string()),
                2 => ("condor excellent", r#"<span class="excellent-badge">优秀</span>"#.to_string()),
                3 => ("condor good", format!(r#"<span class="good-badge">{}</span>"#, condor.quality_name)),
                4 => ("condor marginal", r#"<span class="marginal-badge">勉强</span>"#.to_string()),
                _ => ("condor", "".to_string()),
            }
        };

        html.push_str(&format!(r#"
    <div class="{}">
        <h3>{} - {} {}</h3>
        <div>
            <div class="leg buy">买入Call: {} @ {:.2} (Δ{:.3})</div>
            <div class="leg sell">卖出Call: {} @ {:.2} (Δ{:.3})</div>
            <div class="leg sell">卖出Put: {} @ {:.2} (Δ{:.3})</div>
            <div class="leg buy">买入Put: {} @ {:.2} (Δ{:.3})</div>
        </div>
        <div class="metrics">
            <div class="metric">
                <span class="label">收租比:</span>
                <span class="value">{:.1}%</span>
            </div>
            <div class="metric">
                <span class="label">总权利金:</span>
                <span class="value">¥{:.0}</span>
            </div>
            <div class="metric">
                <span class="label">最大亏损:</span>
                <span class="value">¥{:.0}</span>
            </div>
            <div class="metric">
                <span class="label">盈利区间:</span>
                <span class="value">{:.0} - {:.0} ({:.0}点)</span>
            </div>
            <div class="metric">
                <span class="label">Call翅膀:</span>
                <span class="value">{:.0}点</span>
            </div>
            <div class="metric">
                <span class="label">Put翅膀:</span>
                <span class="value">{:.0}点</span>
            </div>
        </div>
        <div class="audit-section">
            <div class="metric">
                <span class="label">📊 Total Short Delta:</span>
                <span class="value">{:.1}%</span>
            </div>
            <div class="metric">
                <span class="label">⚖️ Wing Symmetry:</span>
                <span class="value">{:.1}%</span>
            </div>
            <div class="metric">
                <span class="label">🏆 Quality Level:</span>
                <span class="value">Level {} - {}</span>
            </div>
        </div>"#,
            class,
            condor.product, condor.month, badge,
            condor.buy_call_strike, condor.buy_call_price, condor.buy_call_delta,
            condor.sell_call_strike, condor.sell_call_price, condor.sell_call_delta,
            condor.sell_put_strike, condor.sell_put_price, condor.sell_put_delta,
            condor.buy_put_strike, condor.buy_put_price, condor.buy_put_delta,
            condor.credit_to_width_ratio * 100.0,
            condor.total_credit_money,
            condor.max_loss_money,
            condor.sell_put_strike, condor.sell_call_strike, condor.profit_zone_width,
            condor.call_wing_width,
            condor.put_wing_width,
            condor.total_short_delta * 100.0,
            condor.wing_symmetry * 100.0,
            condor.quality_level,
            condor.quality_name,
        ));

        // Add Super Level 1 section if applicable
        if condor.is_super_level1 {
            // Calculate audit tag statuses
            // 1. Delta 负相关审计: Net Delta should be close to 0 (|net_delta| <= 0.05)
            let delta_audit_pass = condor.net_delta.abs() <= 0.05;
            let delta_audit_class = if delta_audit_pass { "pass" } else { "fail" };
            let delta_audit_tooltip = format!(
                "净Delta应接近0以保持中性，当前净Delta为{:.3}。{}",
                condor.net_delta,
                if delta_audit_pass { "✓ 通过" } else { "✗ 未通过：净Delta偏离0过多，存在方向性风险" }
            );

            // 2. 流动性磨损审计: Check if any leg has low volume (< 50 as threshold)
            let min_vol = condor.buy_call_vol.min(condor.sell_call_vol)
                .min(condor.sell_put_vol)
                .min(condor.buy_put_vol);
            let liquidity_audit_pass = min_vol >= 50.0;
            let liquidity_audit_class = if liquidity_audit_pass { "pass" } else { "fail" };
            let liquidity_audit_tooltip = format!(
                "最小成交量: {:.0}。流动性不足会导致滑点损失。{}",
                min_vol,
                if liquidity_audit_pass { "✓ 通过" } else { "✗ 未通过：存在流动性不足的腿，实际成交可能有较大滑点" }
            );

            // 3. 事件审计: Always grey (no computation)
            let event_audit_class = "pass";
            let event_audit_tooltip = "需手动检查近期重大事件（财报、政策、交割日等）。重大事件可能导致IV和价格剧烈波动，影响策略表现。";

            html.push_str(&format!(r#"
        <div class="super-section">
            <h4 style="color: #9b59b6; margin-top: 0;">🏆 Super Level 1 不对称铁鹰指标</h4>
            <div class="metric">
                <span class="label">💎 效率分数 (E):</span>
                <span class="value">{:.3}</span>
            </div>
            <div class="metric">
                <span class="label">📈 IV偏度差:</span>
                <span class="value">{:.1}%</span>
            </div>
            <div class="metric">
                <span class="label">⚖️ 平衡因子 (B):</span>
                <span class="value">{:.1}%</span>
            </div>
            <div class="metric">
                <span class="label">🎯 净Delta:</span>
                <span class="value">{:.3}</span>
            </div>
            <div class="metric">
                <span class="label">📊 Put/Call宽度比:</span>
                <span class="value">{:.2}:1</span>
            </div>
            <div style="margin-top: 15px; padding-top: 10px; border-top: 1px solid #e0e0e0;">
                <h5 style="margin: 0 0 8px 0; color: #666; font-size: 13px;">审计标签</h5>
                <span class="audit-tag {}">
                    Delta 负相关审计
                    <span class="tooltip">{}</span>
                </span>
                <span class="audit-tag {}">
                    流动性磨损审计
                    <span class="tooltip">{}</span>
                </span>
                <span class="audit-tag {}">
                    事件审计
                    <span class="tooltip">{}</span>
                </span>
            </div>
            <p style="margin-top: 10px; color: #666; font-size: 13px;">
                ⚠️ <strong>风险提示:</strong> Super Level 1 策略收租比极高(≥45%)，但盈亏平衡点离当前价格很近。
                必须在达到最大利润的30-50%或时间流逝50%时立即退出，临期Gamma风险指数级上升。
            </p>
        </div>"#,
                condor.efficiency_score,
                condor.iv_skew_gap * 100.0,
                condor.balance_factor * 100.0,
                condor.net_delta,
                condor.put_wing_width / condor.call_wing_width,
                delta_audit_class,
                delta_audit_tooltip,
                liquidity_audit_class,
                liquidity_audit_tooltip,
                event_audit_class,
                event_audit_tooltip,
            ));
        }

        html.push_str(&format!(r#"
    </div>
"#));
    }

        html.push_str("        </div>\n    </div>\n");
    }

    html.push_str("</body></html>");
    html
}

fn scan_single_product(product: &str, cli: &Cli) -> Option<Vec<IronCondor>> {
    let api_cfg = api_config::get_api_config(product)?;

    eprintln!("🚀 Fetching {} from {} ...", product, api_cfg.exchange);

    let all_options = match fetcher::fetch_all_options(&api_cfg) {
        Ok(opts) => opts,
        Err(e) => {
            eprintln!("❌ {} fetch failed: {}", product, e);
            return None;
        }
    };

    // Filter by volume
    let (filtered, filtered_msg) = if cli.min_vol > 0.0 {
        let original_count = all_options.len();
        let filtered: Vec<_> = all_options.into_iter().filter(|o| o.volume >= cli.min_vol).collect();
        let after_count = filtered.len();
        let msg = if original_count != after_count {
            Some(format!("{} 期权因成交量 < {} 被过滤", original_count - after_count, cli.min_vol as i32))
        } else {
            None
        };
        (filtered, msg)
    } else {
        (all_options, None)
    };

    if let Some(msg) = &filtered_msg {
        eprintln!("   {}", msg);
    }

    let options = fetcher::filter_months(&filtered, cli.months);
    let total_options = options.len();

    if total_options == 0 {
        eprintln!("⚠️ {}: no options found", product);
        return None;
    }

    eprintln!("🔍 {} 扫描 {} 条期权", product, total_options);

    let condors = find_iron_condors(&options, cli, api_cfg.multiplier, product);

    if condors.is_empty() {
        eprintln!("   {} 无匹配铁鹰组合", product);
        None
    } else {
        let super_count = condors.iter().filter(|c| c.is_super_level1).count();
        let perfect_or_excellent = condors.iter().filter(|c| c.quality_level <= 2).count();
        if super_count > 0 {
            eprintln!("✅ {} 找到 {} 个铁鹰组合 (其中 {} 个Super Level 1, {} 个完美/优秀)",
                product, condors.len(), super_count, perfect_or_excellent);
        } else {
            eprintln!("✅ {} 找到 {} 个铁鹰组合 (其中 {} 个完美/优秀)", product, condors.len(), perfect_or_excellent);
        }
        Some(condors)
    }
}

fn main() {
    // Load .env
    let env_paths = [".env", "../.env", "../../.env"];
    for path in &env_paths {
        if dotenv::from_path(path).is_ok() {
            break;
        }
    }

    let cli = Cli::parse();

    // Create result directory
    fs::create_dir_all(RESULT_DIR).unwrap_or_else(|e| {
        eprintln!("❌ Cannot create {} directory: {}", RESULT_DIR, e);
        std::process::exit(1);
    });

    let mut all_condors = Vec::new();

    if let Some(symbol) = &cli.symbol {
        // Single product
        if let Some(condors) = scan_single_product(symbol, &cli) {
            all_condors.extend(condors);
        }
    } else {
        // All products
        let products = api_config::get_all_products();
        eprintln!("📊 Scanning {} products for iron condors...\n", products.len());

        for product in products {
            if let Some(condors) = scan_single_product(&product, &cli) {
                all_condors.extend(condors);
            }
        }
    }

    if all_condors.is_empty() {
        eprintln!("\n⚠️ No iron condors found matching criteria");
        return;
    }

    // Filter for Super Level 1 only if requested
    let condors_to_report: Vec<_> = if cli.super_only {
        let super_count = all_condors.iter().filter(|c| c.is_super_level1).count();
        if super_count == 0 {
            eprintln!("\n⚠️ No Super Level 1 iron condors found matching criteria");
            eprintln!("   Super Level 1 requires:");
            eprintln!("   - Credit-to-Width Ratio ≥ 45%");
            eprintln!("   - Efficiency Score ≥ 0.55");
            eprintln!("   - Balance Factor 50% ~ 80%");
            eprintln!("   - Net Delta -0.05 ~ +0.05");
            eprintln!("   - IV Skew Gap > 8%");
            return;
        }
        eprintln!("🏆 Filtering for Super Level 1 only ({} found)", super_count);
        all_condors.into_iter().filter(|c| c.is_super_level1).collect()
    } else {
        all_condors
    };

    // Sort all condors by Super Level 1 first, then quality level, then by credit-to-width ratio
    let mut sorted_condors = condors_to_report;
    sorted_condors.sort_by(|a, b| {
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

    // Generate report
    let html = generate_html_report(&sorted_condors, &cli);
    let output_path = PathBuf::from(RESULT_DIR).join(format!("{}.html", cli.output));

    fs::write(&output_path, html).unwrap_or_else(|e| {
        eprintln!("❌ Failed to write report: {}", e);
        std::process::exit(1);
    });

    eprintln!("\n✅ Report generated: {}", output_path.display());
    eprintln!("📊 Total iron condors: {}", sorted_condors.len());

    let super_count = sorted_condors.iter().filter(|c| c.is_super_level1).count();
    let perfect = sorted_condors.iter().filter(|c| c.quality_level == 1).count();
    let excellent = sorted_condors.iter().filter(|c| c.quality_level == 2).count();
    let good = sorted_condors.iter().filter(|c| c.quality_level == 3).count();
    let marginal = sorted_condors.iter().filter(|c| c.quality_level == 4).count();

    if super_count > 0 {
        eprintln!("\n🏆 Super Level 1 (不对称铁鹰): {}", super_count);
    }
    eprintln!("   完美 (Level 1): {}", perfect);
    eprintln!("   优秀 (Level 2): {}", excellent);
    eprintln!("   及格 (Level 3): {}", good);
    eprintln!("   勉强 (Level 4): {}", marginal);
}
