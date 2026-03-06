//! Combined Scanner - Vertical Spreads + Iron Condors + Calendar Spreads
//!
//! Scans directional (vertical spreads), range-bound (iron condors), and
//! theta/IV term structure (calendar spreads) strategies,
//! outputting only Super Level 1 (AAA级) combos from each system.

use std::fs;
use std::path::PathBuf;

use clap::Parser;
use dotenv;

use options_spread_scanner::{
    api_config, calendar, fetcher, iron_condor, scanner, CalendarConfig, CalendarType,
    FormulaType, IronCondorConfig, MarketScene, RiskReward, ScanConfig, SpreadCombo,
};

const RESULT_DIR: &str = "result";

#[derive(Parser)]
#[command(name = "combined-scanner")]
#[command(about = "组合扫描器 - 垂直价差 + 铁鹰式，仅输出Super Level 1 (AAA级)")]
struct Cli {
    #[arg(short, long, default_value = "combined_report")]
    output: String,

    #[arg(short, long)]
    symbol: Option<String>,

    #[arg(short, long, default_value = "1")]
    months: usize,

    /// Maximum mode: relax all filters to get MAXIMUM Super Level 1 combos
    /// Default: false (use standard filters, only output Super Level 1)
    #[arg(long, default_value = "false")]
    maximum: bool,

    /// Market scene for Super Level 1 criteria (common, crash_bottom, high_consolidation, rally_fading)
    #[arg(long, default_value = "common")]
    scene: String,

    // Default filter values (used when maximum = false)
    /// Minimum volume per option (default: 100, set to 0 with --maximum)
    #[arg(long, default_value = "100")]
    min_vol: f64,

    /// Minimum abs(delta) for each leg (default: 0.05, set to 0 with --maximum)
    #[arg(long, default_value = "0.05")]
    min_delta: f64,

    /// Minimum risk-reward ratio (default: 3.0, set to 0 with --maximum)
    #[arg(long, default_value = "3.0")]
    min_rr: f64,

    /// Minimum max profit in yuan (default: 2000, set to 0 with --maximum)
    #[arg(long, default_value = "2000")]
    min_profit: f64,

    /// Calendar spread type (common, seasonal, event)
    #[arg(long, default_value = "common")]
    calendar_type: String,

    /// Calendar month gap override (0 = use calendar-type default)
    #[arg(long, default_value = "0")]
    month_gap: u32,
}

fn parse_scene(s: &str) -> MarketScene {
    match s.to_lowercase().replace("_", "").as_str() {
        "common" | "常规" | "常规行情" => MarketScene::Common,
        "crashbottom" | "暴跌" | "暴跌抄底" | "抄底" => MarketScene::CrashBottom,
        "highconsolidation" | "震荡" | "高位震荡" | "横盘" => MarketScene::HighConsolidation,
        "rallyfading" | "暴涨" | "暴涨摸高" | "摸高" => MarketScene::RallyFading,
        _ => {
            eprintln!("⚠️ Unknown scene '{}', using common", s);
            MarketScene::Common
        }
    }
}

fn parse_calendar_type(s: &str) -> CalendarType {
    match s.to_lowercase().replace("_", "").as_str() {
        "common" | "指数收租" | "基准" => CalendarType::Common,
        "seasonal" | "天然气" | "季节性" => CalendarType::Seasonal,
        "event" | "财报" | "财报狙击" | "事件" => CalendarType::Event,
        _ => {
            eprintln!("⚠️ Unknown calendar type '{}', using common", s);
            CalendarType::Common
        }
    }
}

#[derive(Debug, Clone)]
struct ScanResults {
    product: String,
    exchange: String,
    spread_combos: Vec<SpreadCombo>,   // Only Super Level 1
    iron_condors: Vec<iron_condor::IronCondor>,  // Only Super Level 1
    calendar_spreads: Vec<calendar::CalendarSpread>,  // Only Super Level 1
}

/// Scan a single product for both vertical spreads and iron condors
fn scan_product(product: &str, cli: &Cli) -> Option<ScanResults> {
    let api_cfg = api_config::get_api_config(product)?;

    eprintln!("🚀 Fetching {} from {} ...", product, api_cfg.exchange);

    let all_options = match fetcher::fetch_all_options(&api_cfg) {
        Ok(opts) => opts,
        Err(e) => {
            eprintln!("❌ {} fetch failed: {}", product, e);
            return None;
        }
    };

    // Apply volume filter
    let min_vol = if cli.maximum { 0.0 } else { cli.min_vol };
    let (filtered, filtered_msg) = if min_vol > 0.0 {
        let original_count = all_options.len();
        let filtered: Vec<_> = all_options.into_iter().filter(|o| o.volume >= min_vol).collect();
        let after_count = filtered.len();
        let msg = if original_count != after_count {
            Some(format!("{} 期权因成交量 < {} 被过滤", original_count - after_count, min_vol as i32))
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

    let scene = parse_scene(&cli.scene);

    // === Vertical Spreads ===
    let spread_config = ScanConfig {
        formulas: vec![FormulaType::CostWidth, FormulaType::IvSkew, FormulaType::Delta],
        max_level: 4,  // Get all levels, we'll filter for Super Level 1 later
        top_n: 999,  // Get all, we'll filter later
        multiplier: api_cfg.multiplier,
        product: product.to_string(),
        scene,
    };

    let spread_result = scanner::scan(&options, &spread_config);

    // Collect all spreads and filter for Super Level 1
    let mut all_spreads: Vec<SpreadCombo> = spread_result
        .results
        .values()
        .flat_map(|levels| levels.values())
        .flatten()
        .cloned()
        .collect();

    // Apply filters (only when maximum = false)
    let min_delta = if cli.maximum { 0.0 } else { cli.min_delta };
    let min_rr = if cli.maximum { 0.0 } else { cli.min_rr };
    let min_profit = if cli.maximum { 0.0 } else { cli.min_profit };

    if min_delta > 0.0 {
        let before = all_spreads.len();
        all_spreads.retain(|c| c.buy_delta.abs() >= min_delta && c.sell_delta.abs() >= min_delta);
        if before - all_spreads.len() > 0 {
            eprintln!("   {} 价差组合因 |delta| < {} 被过滤", before - all_spreads.len(), min_delta);
        }
    }

    if min_vol > 0.0 {
        let before = all_spreads.len();
        let threshold_low = min_vol;
        let threshold_high = min_vol * 10.0;
        all_spreads.retain(|c| {
            let min_leg_vol = c.buy_vol.min(c.sell_vol);
            let max_leg_vol = c.buy_vol.max(c.sell_vol);
            min_leg_vol >= threshold_low && max_leg_vol >= threshold_high
        });
        if before - all_spreads.len() > 0 {
            eprintln!("   {} 价差组合因流动性不足被过滤", before - all_spreads.len());
        }
    }

    if min_rr > 0.0 {
        let before = all_spreads.len();
        all_spreads.retain(|c| match &c.risk_reward {
            RiskReward::Infinite => true,
            RiskReward::Finite(v) => *v >= min_rr,
        });
        if before - all_spreads.len() > 0 {
            eprintln!("   {} 价差组合因盈亏比 < {} 被过滤", before - all_spreads.len(), min_rr);
        }
    }

    if min_profit > 0.0 {
        let before = all_spreads.len();
        all_spreads.retain(|c| c.max_profit_money >= min_profit);
        if before - all_spreads.len() > 0 {
            eprintln!("   {} 价差组合因最大收益 < ¥{:.0} 被过滤", before - all_spreads.len(), min_profit);
        }
    }

    // Filter for Super Level 1 only
    let super_spreads: Vec<SpreadCombo> = all_spreads
        .into_iter()
        .filter(|c| c.is_super_level1)
        .collect();

    // === Iron Condors ===
    let iron_config = IronCondorConfig {
        max_level: 4,  // Get all levels, we'll filter for Super Level 1 later
        top_n: 999,  // Get all, we'll filter later
        min_credit_ratio: if cli.maximum { 0.05 } else { 0.30 },  // Relaxed for maximum
        max_short_delta: 0.30,
        min_symmetry: if cli.maximum { 0.20 } else { 0.80 },  // Relaxed for maximum
        target_delta: 0.20,
        wing_width: 100.0,
        min_vol,
        min_delta,
        min_rr: if cli.maximum { 0.0 } else { 0.3 },
        min_profit: if cli.maximum { 0.0 } else { 1000.0 },
    };

    let all_iron_condors = iron_condor::find_iron_condors(&options, &iron_config, api_cfg.multiplier, product);

    // Filter for Super Level 1 only
    let super_iron_condors: Vec<iron_condor::IronCondor> = all_iron_condors
        .into_iter()
        .filter(|c| c.is_super_level1)
        .collect();

    // === Calendar Spreads ===
    // IMPORTANT: Use `filtered` (all months) not `options` (month-limited)
    // Calendar spreads need cross-month pairing
    let cal_type = parse_calendar_type(&cli.calendar_type);
    let (_, _, _, _, type_min_gap, _) = cal_type.thresholds();
    let effective_gap = if cli.month_gap > 0 { cli.month_gap } else { type_min_gap };

    let calendar_config = CalendarConfig {
        min_month_gap: effective_gap,
        max_atm_distance: if cli.maximum { 0.25 } else { 0.15 },
        min_vol: if cli.maximum { 0.0 } else { min_vol },
        min_delta: if cli.maximum { 0.0 } else { min_delta },
        max_level: 4,
        top_n: 999,
        ..CalendarConfig::default()
    };

    let mut all_calendar_spreads = calendar::find_calendar_spreads(&filtered, &calendar_config, api_cfg.multiplier, product, cal_type);

    // Apply asymmetric volume liquidity filter (same logic as vertical spreads)
    if min_vol > 0.0 {
        let before = all_calendar_spreads.len();
        let threshold_low = min_vol;
        let threshold_high = min_vol * 10.0;
        all_calendar_spreads.retain(|c| {
            let min_leg_vol = c.sell_vol.min(c.buy_vol);
            let max_leg_vol = c.sell_vol.max(c.buy_vol);
            min_leg_vol >= threshold_low && max_leg_vol >= threshold_high
        });
        if all_calendar_spreads.len() < before {
            eprintln!("   {} 日历价差因流动性不足被过滤", before - all_calendar_spreads.len());
        }
    }

    // Filter for Super Level 1 only
    let super_calendar_spreads: Vec<calendar::CalendarSpread> = all_calendar_spreads
        .into_iter()
        .filter(|c| c.is_super_level1)
        .collect();

    // Report results
    let total_super = super_spreads.len() + super_iron_condors.len() + super_calendar_spreads.len();
    if total_super > 0 {
        eprintln!(
            "✅ {} 找到 {} 个AAA级组合 (垂直价差: {}, 铁鹰式: {}, 日历价差: {})",
            product, total_super, super_spreads.len(), super_iron_condors.len(), super_calendar_spreads.len()
        );
    } else {
        eprintln!("   {} 无AAA级组合", product);
    }

    if total_super == 0 && cli.symbol.is_some() {
        // Still return empty results for single product mode
        return Some(ScanResults {
            product: product.to_string(),
            exchange: api_cfg.exchange,
            spread_combos: super_spreads,
            iron_condors: super_iron_condors,
            calendar_spreads: super_calendar_spreads,
        });
    }

    Some(ScanResults {
        product: product.to_string(),
        exchange: api_cfg.exchange,
        spread_combos: super_spreads,
        iron_condors: super_iron_condors,
        calendar_spreads: super_calendar_spreads,
    })
}

fn generate_combined_html(
    results: &[ScanResults],
    cli: &Cli,
) -> String {
    let timestamp = chrono::Local::now().format("%Y-%m-%d %H:%M:%S").to_string();
    let scene = parse_scene(&cli.scene);
    let mode_desc = if cli.maximum {
        "最大模式 (所有筛选已放宽)"
    } else {
        "标准模式"
    };

    let total_products = results.len();
    let total_spreads: usize = results.iter().map(|r| r.spread_combos.len()).sum();
    let total_iron_condors: usize = results.iter().map(|r| r.iron_condors.len()).sum();
    let total_calendars: usize = results.iter().map(|r| r.calendar_spreads.len()).sum();
    let total_super = total_spreads + total_iron_condors + total_calendars;

    let mut html = String::from(r#"<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>组合扫描报告 - Super Level 1 (AAA级)</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #f5f7fa; }
        .container { max-width: 1600px; margin: 0 auto; padding: 20px; }

        .header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            border-radius: 12px;
            margin-bottom: 20px;
            text-align: center;
        }
        .header h1 { font-size: 28px; margin-bottom: 10px; }
        .header .meta { font-size: 14px; opacity: 0.9; }

        .summary {
            background: white;
            padding: 20px;
            border-radius: 12px;
            margin-bottom: 20px;
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 15px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }
        .summary-item { text-align: center; padding: 10px; }
        .summary-label { font-size: 12px; color: #6b7280; margin-bottom: 5px; }
        .summary-value { font-size: 24px; font-weight: bold; color: #2c3e50; }
        .summary-value.highlight { color: #667eea; }

        .section-header {
            background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
            color: white;
            padding: 15px 20px;
            border-radius: 12px;
            margin-bottom: 20px;
            display: flex;
            justify-content: space-between;
            align-items: center;
        }
        .section-header.iron {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        }
        .section-count { background: rgba(255,255,255,0.2); padding: 5px 15px; border-radius: 20px; }

        .combo-card {
            background: white;
            padding: 15px;
            margin-bottom: 15px;
            border-radius: 8px;
            border-left: 4px solid #ffd700;
            box-shadow: 0 2px 4px rgba(0,0,0,0.05);
        }
        .combo-card:hover { box-shadow: 0 4px 12px rgba(0,0,0,0.1); }
        .combo-card.iron-card {
            border-left-color: #9b59b6;
        }

        .combo-title { font-weight: bold; color: #2c3e50; }
        .super-badge {
            background: linear-gradient(135deg, #ffd700 0%, #ffed4e 100%);
            color: #000;
            padding: 3px 10px;
            border-radius: 12px;
            font-size: 12px;
            font-weight: bold;
        }

        .combo-header {
            display: flex;
            justify-content: space-between;
            margin-bottom: 10px;
        }
        .combo-details {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 12px;
            margin-bottom: 12px;
        }
        .leg { background: #f8f9fa; padding: 10px; border-radius: 6px; font-size: 13px; }
        .leg.buy { border-left: 3px solid #10b981; }
        .leg.sell { border-left: 3px solid #ef4444; }
        .leg-row { display: flex; justify-content: space-between; margin-bottom: 3px; }

        .metrics {
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
            background: #f1f5f9;
            padding: 10px;
            border-radius: 6px;
            font-size: 13px;
        }
        .metric { display: flex; gap: 5px; }
        .metric-label { color: #6b7280; }
        .metric-value { font-weight: bold; color: #2c3e50; }

        .iron-legs {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 8px;
            margin-bottom: 10px;
        }
        .iron-leg {
            padding: 8px;
            border-radius: 4px;
            font-size: 12px;
            text-align: center;
        }
        .iron-leg.buy { background: #e8f5e9; }
        .iron-leg.sell { background: #ffebee; }

        .super-desc {
            margin-top: 10px;
            padding: 8px 12px;
            background: linear-gradient(to right, #fff9e6 0%, #fffbf0 100%);
            border-left: 3px solid #ffd700;
            border-radius: 0 4px 4px 0;
            font-size: 13px;
            color: #666;
        }

        .product-section {
            margin-bottom: 20px;
        }
        .product-header {
            background: #e2e8f0;
            padding: 12px 18px;
            border-radius: 8px;
            margin-bottom: 10px;
            font-weight: bold;
            color: #475569;
            cursor: pointer;
            display: flex;
            justify-content: space-between;
            align-items: center;
            user-select: none;
        }
        .product-header:hover { opacity: 0.85; }
        .product-header .toggle { transition: transform 0.3s; }
        .product-header.collapsed .toggle { transform: rotate(-90deg); }
        .product-content {
            max-height: 0;
            overflow: hidden;
            transition: max-height 0.3s ease-out;
        }
        .product-content.expanded {
            max-height: none;
        }

        .no-results {
            text-align: center;
            padding: 40px;
            color: #6b7280;
            font-style: italic;
        }

        /* Audit Tags for Super Level 1 */
        .audit-tags-section {
            padding: 12px;
        }
        .audit-phase {
            margin-bottom: 10px;
        }
        .audit-phase-title {
            font-size: 11px;
            font-weight: bold;
            color: #666;
            margin-bottom: 5px;
        }
        .audit-tag {
            display: inline-block;
            padding: 3px 8px;
            margin: 2px 2px 2px 0;
            border-radius: 4px;
            font-size: 10px;
            font-weight: bold;
            cursor: help;
            position: relative;
        }
        .audit-tag.pass {
            background: #e0e0e0;
            color: #666;
        }
        .audit-tag.fail {
            background: #ef5350;
            color: white;
        }
        .audit-tag.computed-pass {
            background: #4caf50;
            color: white;
        }
        .audit-tag.computed-fail {
            background: #ef5350;
            color: white;
        }
        .audit-tag .tooltip {
            visibility: hidden;
            width: 280px;
            background-color: #333;
            color: #fff;
            text-align: left;
            border-radius: 6px;
            padding: 10px;
            position: absolute;
            z-index: 1000;
            top: 50%;
            left: 105%;
            transform: translateY(-50%);
            opacity: 0;
            transition: opacity 0.3s;
            font-size: 11px;
            font-weight: normal;
            line-height: 1.4;
            box-shadow: 0 4px 12px rgba(0,0,0,0.3);
        }
        .audit-tag .tooltip::after {
            content: "";
            position: absolute;
            top: 50%;
            left: -5px;
            margin-top: -5px;
            border-width: 5px;
            border-style: solid;
            border-color: transparent #333 transparent transparent;
        }
        .audit-tag:hover .tooltip {
            visibility: visible;
            opacity: 1;
        }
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
    <div class="container">
        <div class="header">
            <h1>📊 组合扫描报告 - Super Level 1 (AAA级)</h1>
            <div class="meta">
                扫描时间: {timestamp} | 市场场景: {type_name} | 模式: {mode_desc}
            </div>
        </div>

        <div class="summary">
            <div class="summary-item">
                <div class="summary-label">扫描品种</div>
                <div class="summary-value">{total_products}</div>
            </div>
            <div class="summary-item">
                <div class="summary-label">AAA级总数</div>
                <div class="summary-value highlight">{total_super}</div>
            </div>
            <div class="summary-item">
                <div class="summary-label">垂直价差</div>
                <div class="summary-value" style="color: #10b981;">{total_spreads}</div>
            </div>
            <div class="summary-item">
                <div class="summary-label">铁鹰式</div>
                <div class="summary-value" style="color: #9b59b6;">{total_iron_condors}</div>
            </div>
            <div class="summary-item">
                <div class="summary-label">日历价差</div>
                <div class="summary-value" style="color: #e67e22;">{total_calendars}</div>
            </div>
        </div>"#);

    html = html.replace("{timestamp}", &timestamp);
    html = html.replace("{type_name}", scene.name_cn());
    html = html.replace("{mode_desc}", mode_desc);
    html = html.replace("{total_products}", &total_products.to_string());
    html = html.replace("{total_super}", &total_super.to_string());
    html = html.replace("{total_spreads}", &total_spreads.to_string());
    html = html.replace("{total_iron_condors}", &total_iron_condors.to_string());
    html = html.replace("{total_calendars}", &total_calendars.to_string());

    let mut panel_id = 0usize;

    // === Vertical Spreads Section ===
    html.push_str(r#"
        <div class="section-header">
            <span>📈 垂直价差 (Bull Call / Bear Put)</span>
            <span class="section-count">"#);
    html.push_str(&total_spreads.to_string());
    html.push_str(r#" 个AAA级</span>
        </div>
    "#);

    if total_spreads == 0 {
        html.push_str(r#"<div class="no-results">未找到AAA级垂直价差组合</div>"#);
    } else {
        let mut first_shown = true;
        for result in results {
            if result.spread_combos.is_empty() {
                continue;
            }

            let collapsed_class = if first_shown { "" } else { " collapsed" };
            let expanded_class = if first_shown { " expanded" } else { "" };
            first_shown = false;

            html.push_str(&format!(
                "<div class='product-section'>\
                 <div id='product-header-{}' class='product-header{}' onclick=\"toggleProduct('{}')\">\
                 <span>📈 {} ({}) - {} 个AAA级</span><span class='toggle'>▼</span></div>\
                 <div id='product-content-{}' class='product-content{}'>\n",
                panel_id, collapsed_class, panel_id, result.product, result.exchange, result.spread_combos.len(),
                panel_id, expanded_class
            ));

            for combo in &result.spread_combos {
                html.push_str(&generate_spread_card_html(combo));
            }

            html.push_str("</div></div>\n");
            panel_id += 1;
        }
    }

    // === Iron Condors Section ===
    html.push_str(r#"
        <div class="section-header iron">
            <span>🦅 铁鹰式 (Iron Condor)</span>
            <span class="section-count">"#);
    html.push_str(&total_iron_condors.to_string());
    html.push_str(r#" 个AAA级</span>
        </div>
    "#);

    if total_iron_condors == 0 {
        html.push_str(r#"<div class="no-results">未找到AAA级铁鹰式组合</div>"#);
    } else {
        let mut first_shown = true;
        for result in results {
            if result.iron_condors.is_empty() {
                continue;
            }

            let collapsed_class = if first_shown { "" } else { " collapsed" };
            let expanded_class = if first_shown { " expanded" } else { "" };
            first_shown = false;

            html.push_str(&format!(
                "<div class='product-section'>\
                 <div id='product-header-{}' class='product-header{}' onclick=\"toggleProduct('{}')\">\
                 <span>🦅 {} ({}) - {} 个AAA级</span><span class='toggle'>▼</span></div>\
                 <div id='product-content-{}' class='product-content{}'>\n",
                panel_id, collapsed_class, panel_id, result.product, result.exchange, result.iron_condors.len(),
                panel_id, expanded_class
            ));

            for condor in &result.iron_condors {
                html.push_str(&generate_iron_condor_card_html(condor));
            }

            html.push_str("</div></div>\n");
            panel_id += 1;
        }
    }

    // === Calendar Spreads Section ===
    html.push_str(r#"
        <div class="section-header" style="background: linear-gradient(135deg, #e67e22 0%, #f39c12 100%);">
            <span>📅 日历价差 (Calendar Spread)</span>
            <span class="section-count">"#);
    html.push_str(&total_calendars.to_string());
    html.push_str(r#" 个AAA级</span>
        </div>
    "#);

    if total_calendars == 0 {
        html.push_str(r#"<div class="no-results">未找到AAA级日历价差组合</div>"#);
    } else {
        let mut first_shown = true;
        for result in results {
            if result.calendar_spreads.is_empty() {
                continue;
            }

            let collapsed_class = if first_shown { "" } else { " collapsed" };
            let expanded_class = if first_shown { " expanded" } else { "" };
            first_shown = false;

            html.push_str(&format!(
                "<div class='product-section'>\
                 <div id='product-header-{}' class='product-header{}' onclick=\"toggleProduct('{}')\">\
                 <span>📅 {} ({}) - {} 个AAA级</span><span class='toggle'>▼</span></div>\
                 <div id='product-content-{}' class='product-content{}'>\n",
                panel_id, collapsed_class, panel_id, result.product, result.exchange, result.calendar_spreads.len(),
                panel_id, expanded_class
            ));

            for cal in &result.calendar_spreads {
                html.push_str(&generate_calendar_card_html(cal));
            }

            html.push_str("</div></div>\n");
            panel_id += 1;
        }
    }

    html.push_str(r#"
    </div>
</body>
</html>"#);

    html
}

fn generate_spread_card_html(combo: &SpreadCombo) -> String {
    let mut card_html = format!(r#"<div class="combo-card">
        <div class="combo-header">
            <span class="combo-title">{} {}</span>
            <span class="super-badge">💎 AAA</span>
        </div>
        <div class="combo-details">
            <div class="leg buy">
                <div style="font-weight: bold; margin-bottom: 5px;">📥 买入腿</div>
                <div class="leg-row"><span>代码</span><span>{}</span></div>
                <div class="leg-row"><span>行权价</span><span>{:.0}</span></div>
                <div class="leg-row"><span>价格</span><span>{:.2}</span></div>
                <div class="leg-row"><span>IV</span><span>{:.1}%</span></div>
                <div class="leg-row"><span>Delta</span><span>{:.3}</span></div>
            </div>
            <div class="leg sell">
                <div style="font-weight: bold; margin-bottom: 5px;">📤 卖出腿</div>
                <div class="leg-row"><span>代码</span><span>{}</span></div>
                <div class="leg-row"><span>行权价</span><span>{:.0}</span></div>
                <div class="leg-row"><span>价格</span><span>{:.2}</span></div>
                <div class="leg-row"><span>IV</span><span>{:.1}%</span></div>
                <div class="leg-row"><span>Delta</span><span>{:.3}</span></div>
            </div>
        </div>
        <div class="metrics">
            <span class="metric"><span class="metric-label">净成本:</span><span class="metric-value">{:.2} (¥{:.0})</span></span>
            <span class="metric"><span class="metric-label">盈亏比:</span><span class="metric-value">{}</span></span>
            <span class="metric"><span class="metric-label">最大收益:</span><span class="metric-value">¥{:.0}</span></span>
        </div>
        <div class="super-desc">{}</div>"#,
        combo.direction.icon(),
        combo.month,
        combo.buy_code,
        combo.buy_strike,
        combo.buy_price,
        combo.buy_iv * 100.0,
        combo.buy_delta,
        combo.sell_code,
        combo.sell_strike,
        combo.sell_price,
        combo.sell_iv * 100.0,
        combo.sell_delta,
        combo.net_cost,
        combo.net_cost_money,
        combo.risk_reward,
        combo.max_profit_money,
        combo.super_level1_desc
    );

    // Add audit tags below the main card content
    card_html.push_str(&generate_spread_audit_tags_html(combo));
    card_html.push_str("\n    </div>");
    card_html
}

fn generate_iron_condor_card_html(condor: &iron_condor::IronCondor) -> String {
    let mut card_html = format!(r#"<div class="combo-card iron-card">
        <div class="combo-header">
            <span class="combo-title">🦅 铁鹰式 {}</span>
            <span class="super-badge">💎 AAA (不对称)</span>
        </div>
        <div class="iron-legs">
            <div class="iron-leg buy">
                <div style="font-weight: bold;">Buy Call</div>
                <div>{:.0}</div>
                <div>@{:.2}</div>
            </div>
            <div class="iron-leg sell">
                <div style="font-weight: bold;">Sell Call</div>
                <div>{:.0}</div>
                <div>@{:.2}</div>
            </div>
            <div class="iron-leg sell">
                <div style="font-weight: bold;">Sell Put</div>
                <div>{:.0}</div>
                <div>@{:.2}</div>
            </div>
            <div class="iron-leg buy">
                <div style="font-weight: bold;">Buy Put</div>
                <div>{:.0}</div>
                <div>@{:.2}</div>
            </div>
        </div>
        <div class="metrics">
            <span class="metric"><span class="metric-label">收租比:</span><span class="metric-value">{:.1}%</span></span>
            <span class="metric"><span class="metric-label">权利金:</span><span class="metric-value">¥{:.0}</span></span>
            <span class="metric"><span class="metric-label">盈利区间:</span><span class="metric-value">{:.0} - {:.0}</span></span>
            <span class="metric"><span class="metric-label">效率分数:</span><span class="metric-value">{:.3}</span></span>
            <span class="metric"><span class="metric-label">IV偏度:</span><span class="metric-value">+{:.1}%</span></span>
            <span class="metric"><span class="metric-label">净Delta:</span><span class="metric-value">{:.3}</span></span>
        </div>
        <div class="super-desc">{}</div>"#,
        condor.month,
        condor.buy_call_strike, condor.buy_call_price,
        condor.sell_call_strike, condor.sell_call_price,
        condor.sell_put_strike, condor.sell_put_price,
        condor.buy_put_strike, condor.buy_put_price,
        condor.credit_to_width_ratio * 100.0,
        condor.total_credit_money,
        condor.sell_put_strike, condor.sell_call_strike,
        condor.efficiency_score,
        condor.iv_skew_gap * 100.0,
        condor.net_delta,
        condor.super_level1_desc
    );

    // Add audit tags below the main card content
    card_html.push_str(&generate_iron_condor_audit_tags_html(condor));
    card_html.push_str("\n    </div>");
    card_html
}

/// Generate audit tags HTML for vertical spreads
fn generate_spread_audit_tags_html(combo: &SpreadCombo) -> String {
    use options_spread_scanner::SpreadDirection;

    let is_bull = matches!(combo.direction, SpreadDirection::BullCall);

    // Calculate audit metrics
    let cost_width_ratio = combo.net_cost / combo.width;
    let net_delta = combo.buy_delta.abs() - combo.sell_delta.abs();
    let iv_skew = combo.sell_iv - combo.buy_iv;

    // Phase 2: Math Metrics
    let cost_width_pass = if is_bull {
        cost_width_ratio <= 0.25
    } else {
        cost_width_ratio <= 0.30
    };
    let cost_width_class = if cost_width_pass { "computed-pass" } else { "computed-fail" };
    let cost_width_tooltip = format!(
        "性价比审计: 成本宽度比 {:.1}%。{} 要求 {}。{}",
        cost_width_ratio * 100.0,
        if is_bull { "看涨" } else { "看跌" },
        if is_bull { "≤25%" } else { "≤30%" },
        if cost_width_pass { "✓ 符合 Super Level 1 标准" } else { "✗ 未达标" }
    );

    let net_delta_pass = net_delta >= 0.15 && net_delta <= 0.25;
    let net_delta_class = if net_delta_pass { "computed-pass" } else { "computed-fail" };
    let net_delta_tooltip = format!(
        "胜率平衡审计: 净Delta {:.3}，要求 0.15~0.25。{}",
        net_delta,
        if net_delta_pass { "✓ 符合标准" } else { "✗ 未达标" }
    );

    let buy_delta_pass = combo.buy_delta.abs() >= 0.30 && combo.buy_delta.abs() <= 0.55;
    let buy_delta_class = if buy_delta_pass { "computed-pass" } else { "computed-fail" };
    let buy_delta_tooltip = format!(
        "质量门槛审计: 买入腿Delta {:.3}，要求 0.30~0.55 (近ATM)。{}",
        combo.buy_delta.abs(),
        if buy_delta_pass { "✓ 符合标准" } else { "✗ 未达标" }
    );

    let iv_skew_pass = iv_skew >= 0.05;
    let iv_skew_class = if iv_skew_pass { "computed-pass" } else { "computed-fail" };
    let iv_skew_tooltip = format!(
        "偏度套利审计: IV偏度 {:.1}%，要求 ≥5%。卖出腿IV应高于买入腿。{}",
        iv_skew * 100.0,
        if iv_skew_pass { "✓ 符合标准" } else { "✗ 未达标" }
    );

    // Phase 3: Execution Quality
    let slippage_estimate = combo.buy_price * 0.01 + combo.sell_price * 0.01;
    let slippage_ratio = slippage_estimate / combo.net_cost;
    let slippage_pass = slippage_ratio < 0.10;
    let slippage_class = if slippage_pass { "computed-pass" } else { "computed-fail" };
    let slippage_tooltip = format!(
        "流动性磨损审计: 预估滑点占成本 {:.1}%，要求 <10%。{}",
        slippage_ratio * 100.0,
        if slippage_pass { "✓ 符合标准" } else { "✗ 可能存在较大滑点" }
    );

    let oi_pass = combo.buy_vol > 500.0 && combo.sell_vol > 500.0;
    let oi_class = if oi_pass { "computed-pass" } else { "computed-fail" };
    let oi_tooltip = format!(
        "持仓深度审计: 买入腿成交量 {:.0}，卖出腿成交量 {:.0}。要求两腿均 >500。{}",
        combo.buy_vol,
        combo.sell_vol,
        if oi_pass { "✓ 符合标准" } else { "✗ 流动性不足" }
    );

    // DTE is a manual check item - always grey
    let dte_class = "pass";
    let dte_tooltip = "时间衰减审计: 建议持仓期 20~45 天。需手动检查到期日。";

    format!(
        r#"
        <div class="audit-tags-section">
            <div style="font-size: 11px; font-weight: bold; color: #9b59b6; margin-bottom: 8px;">
                🔍 Super Level 1 审计标签
            </div>

            <div class="audit-phase">
                <div class="audit-phase-title">Phase 1: 趋势确认 (展示项)</div>
                <span class="audit-tag pass">
                    均线排列审计
                    <span class="tooltip">需手动确认：标的价格是否站上（看涨）或跌破（看跌）20日及60日均线。</span>
                </span>
                <span class="audit-tag pass">
                    动能放量审计
                    <span class="tooltip">需手动确认：最近3个交易日的成交量是否配合趋势方向放大。</span>
                </span>
                <span class="audit-tag pass">
                    波动率环境审计
                    <span class="tooltip">需手动确认：IV Rank < 50% 为低波环境，适合做多波动率（买入价差）。</span>
                </span>
            </div>

            <div class="audit-phase">
                <div class="audit-phase-title">Phase 2: 组合构建 (数学指标)</div>
                <span class="audit-tag {}">
                    性价比审计
                    <span class="tooltip">{}</span>
                </span>
                <span class="audit-tag {}">
                    胜率平衡审计
                    <span class="tooltip">{}</span>
                </span>
                <span class="audit-tag {}">
                    质量门槛审计
                    <span class="tooltip">{}</span>
                </span>
                <span class="audit-tag {}">
                    偏度套利审计
                    <span class="tooltip">{}</span>
                </span>
            </div>

            <div class="audit-phase">
                <div class="audit-phase-title">Phase 3: 执行质量</div>
                <span class="audit-tag {}">
                    流动性磨损审计
                    <span class="tooltip">{}</span>
                </span>
                <span class="audit-tag {}">
                    持仓深度审计
                    <span class="tooltip">{}</span>
                </span>
                <span class="audit-tag {}">
                    时间衰减审计
                    <span class="tooltip">{}</span>
                </span>
            </div>

            <div class="audit-phase">
                <div class="audit-phase-title">Phase 4: 管理与特别通行证 (提示项)</div>
                <span class="audit-tag pass">
                    止盈止损设定
                    <span class="tooltip">收益 50%-75% 止盈；价格破买入行权价或亏损 50% 成本时止损。</span>
                </span>
                <span class="audit-tag pass">
                    时间止损预警
                    <span class="tooltip">持仓 10 个交易日无突破强制离场，防止 Theta 吞噬。</span>
                </span>
                <span class="audit-tag pass">
                    牛市偏度提示
                    <span class="tooltip">寻找"隐性右偏"：市场大涨时虚值 Call 的 IV 常被推高。若 Sell Leg IV 显著高于 Buy Leg，即为"白嫖"情绪溢价，可适当放宽其他要求。</span>
                </span>
                <span class="audit-tag pass">
                    熊市膨胀提示
                    <span class="tooltip">警惕"IV 膨胀"：大跌时 Put 极贵，Cost-Width Ratio 允许放宽至 30%。不要死守 25% 门槛，因为 Delta 端的快速收益将覆盖额外成本。</span>
                </span>
            </div>
        </div>"#,
        cost_width_class, cost_width_tooltip,
        net_delta_class, net_delta_tooltip,
        buy_delta_class, buy_delta_tooltip,
        iv_skew_class, iv_skew_tooltip,
        slippage_class, slippage_tooltip,
        oi_class, oi_tooltip,
        dte_class, dte_tooltip,
    )
}

/// Generate audit tags HTML for iron condors
fn generate_iron_condor_audit_tags_html(condor: &iron_condor::IronCondor) -> String {
    // Calculate audit tag statuses
    // 1. Delta 负相关审计: Net Delta should be close to 0 (|net_delta| <= 0.05)
    let delta_audit_pass = condor.net_delta.abs() <= 0.05;
    let delta_audit_class = if delta_audit_pass { "computed-pass" } else { "computed-fail" };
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
    let liquidity_audit_class = if liquidity_audit_pass { "computed-pass" } else { "computed-fail" };
    let liquidity_audit_tooltip = format!(
        "最小成交量: {:.0}。流动性不足会导致滑点损失。{}",
        min_vol,
        if liquidity_audit_pass { "✓ 通过" } else { "✗ 未通过：存在流动性不足的腿，实际成交可能有较大滑点" }
    );

    // 3. 事件审计: Always grey (no computation)
    let event_audit_class = "pass";
    let event_audit_tooltip = "需手动检查近期重大事件（财报、政策、交割日等）。重大事件可能导致IV和价格剧烈波动，影响策略表现。";

    // 4. 效率分数审计
    let efficiency_pass = condor.efficiency_score >= 0.55;
    let efficiency_class = if efficiency_pass { "computed-pass" } else { "computed-fail" };
    let efficiency_tooltip = format!(
        "效率分数审计: 当前效率分数 {:.3}，要求 ≥0.55。{}",
        condor.efficiency_score,
        if efficiency_pass { "✓ 通过" } else { "✗ 未通过" }
    );

    // 5. IV偏度审计
    let iv_skew_pass = condor.iv_skew_gap > 0.08;
    let iv_skew_class = if iv_skew_pass { "computed-pass" } else { "computed-fail" };
    let iv_skew_tooltip = format!(
        "IV偏度审计: Put IV - Call IV = {:.1}%，要求 >8%。{}",
        condor.iv_skew_gap * 100.0,
        if iv_skew_pass { "✓ 通过" } else { "✗ 未通过" }
    );

    // 6. 平衡因子审计
    let balance_pass = condor.balance_factor >= 0.5 && condor.balance_factor <= 0.8;
    let balance_class = if balance_pass { "computed-pass" } else { "computed-fail" };
    let balance_tooltip = format!(
        "平衡因子审计: 当前 {:.1}%，要求 50%~80%（允许不对称）。{}",
        condor.balance_factor * 100.0,
        if balance_pass { "✓ 通过" } else { "✗ 未通过" }
    );

    format!(
        r#"
        <div class="audit-tags-section">
            <div style="font-size: 11px; font-weight: bold; color: #9b59b6; margin-bottom: 8px;">
                🔍 Super Level 1 审计标签 (不对称铁鹰)
            </div>

            <div class="audit-phase">
                <div class="audit-phase-title">Phase 1: 市场环境 (展示项)</div>
                <span class="audit-tag pass">
                    震荡区间确认
                    <span class="tooltip">需手动确认：标的是否处于明确的震荡区间，近期波动幅度是否稳定。</span>
                </span>
                <span class="audit-tag pass">
                    波动率环境
                    <span class="tooltip">需手动确认：IV Rank > 50% 为高波环境，适合卖出波动率（铁鹰式）。</span>
                </span>
            </div>

            <div class="audit-phase">
                <div class="audit-phase-title">Phase 2: 组合构建 (数学指标)</div>
                <span class="audit-tag {}">
                    效率分数审计
                    <span class="tooltip">{}</span>
                </span>
                <span class="audit-tag {}">
                    IV偏度审计
                    <span class="tooltip">{}</span>
                </span>
                <span class="audit-tag {}">
                    平衡因子审计
                    <span class="tooltip">{}</span>
                </span>
                <span class="audit-tag {}">
                    Delta负相关审计
                    <span class="tooltip">{}</span>
                </span>
            </div>

            <div class="audit-phase">
                <div class="audit-phase-title">Phase 3: 执行质量</div>
                <span class="audit-tag {}">
                    流动性磨损审计
                    <span class="tooltip">{}</span>
                </span>
                <span class="audit-tag {}">
                    事件审计
                    <span class="tooltip">{}</span>
                </span>
            </div>

            <div class="audit-phase">
                <div class="audit-phase-title">Phase 4: 管理与风险提示</div>
                <span class="audit-tag pass">
                    止盈管理
                    <span class="tooltip">收益达到最大利润的30-50%或时间流逝50%时立即退出。临期Gamma风险指数级上升。</span>
                </span>
                <span class="audit-tag pass">
                    止损设定
                    <span class="tooltip">价格突破任一短腿行权价或亏损达到最大亏损的50%时止损。</span>
                </span>
                <span class="audit-tag pass">
                    调整策略
                    <span class="tooltip">标的价格接近短腿时，考虑移仓或提前平仓，避免被行权风险。</span>
                </span>
            </div>
        </div>"#,
        efficiency_class, efficiency_tooltip,
        iv_skew_class, iv_skew_tooltip,
        balance_class, balance_tooltip,
        delta_audit_class, delta_audit_tooltip,
        liquidity_audit_class, liquidity_audit_tooltip,
        event_audit_class, event_audit_tooltip,
    )
}

/// Generate card HTML for calendar spreads
fn generate_calendar_card_html(cal: &calendar::CalendarSpread) -> String {
    let opt_type_label = match cal.opt_type {
        options_spread_scanner::OptionType::Call => "Call",
        options_spread_scanner::OptionType::Put => "Put",
    };

    let mut card_html = format!(r#"<div class="combo-card" style="border-left-color: #e67e22;">
        <div class="combo-header">
            <span class="combo-title">📅 日历价差 {} {:.0} ({} → {})</span>
            <span class="super-badge">💎 AAA</span>
        </div>
        <div class="combo-details">
            <div class="leg sell">
                <div style="font-weight: bold; margin-bottom: 5px;">📤 卖出近月 ({})</div>
                <div class="leg-row"><span>代码</span><span>{}</span></div>
                <div class="leg-row"><span>行权价</span><span>{:.0}</span></div>
                <div class="leg-row"><span>价格</span><span>{:.2}</span></div>
                <div class="leg-row"><span>IV</span><span>{:.1}%</span></div>
                <div class="leg-row"><span>Delta</span><span>{:.3}</span></div>
                <div class="leg-row"><span>Theta</span><span>{:.4}</span></div>
            </div>
            <div class="leg buy">
                <div style="font-weight: bold; margin-bottom: 5px;">📥 买入远月 ({})</div>
                <div class="leg-row"><span>代码</span><span>{}</span></div>
                <div class="leg-row"><span>行权价</span><span>{:.0}</span></div>
                <div class="leg-row"><span>价格</span><span>{:.2}</span></div>
                <div class="leg-row"><span>IV</span><span>{:.1}%</span></div>
                <div class="leg-row"><span>Delta</span><span>{:.3}</span></div>
                <div class="leg-row"><span>Theta</span><span>{:.4}</span></div>
            </div>
        </div>
        <div class="metrics">
            <span class="metric"><span class="metric-label">IV差:</span><span class="metric-value">{:+.1}%</span></span>
            <span class="metric"><span class="metric-label">Theta比:</span><span class="metric-value">{:.2}x</span></span>
            <span class="metric"><span class="metric-label">净Delta:</span><span class="metric-value">{:.3}</span></span>
            <span class="metric"><span class="metric-label">净成本:</span><span class="metric-value">{:.2} (¥{:.0})</span></span>
            <span class="metric"><span class="metric-label">跨月:</span><span class="metric-value">{}个月</span></span>
            <span class="metric"><span class="metric-label">远月IV分位:</span><span class="metric-value">{:.0}%</span></span>
        </div>
        <div class="super-desc">{}</div>"#,
        opt_type_label,
        cal.strike,
        cal.near_month,
        cal.far_month,
        // Sell leg (near month)
        cal.near_month,
        cal.sell_code,
        cal.strike,
        cal.sell_price,
        cal.sell_iv * 100.0,
        cal.sell_delta,
        cal.sell_theta,
        // Buy leg (far month)
        cal.far_month,
        cal.buy_code,
        cal.strike,
        cal.buy_price,
        cal.buy_iv * 100.0,
        cal.buy_delta,
        cal.buy_theta,
        // Metrics
        cal.iv_diff * 100.0,
        cal.theta_ratio,
        cal.net_delta,
        cal.net_cost,
        cal.net_cost_money,
        cal.month_gap,
        cal.far_iv_percentile * 100.0,
        cal.super_level1_desc
    );

    card_html.push_str(&generate_calendar_audit_tags_html(cal));
    card_html.push_str("\n    </div>");
    card_html
}

/// Generate audit tags HTML for calendar spreads
fn generate_calendar_audit_tags_html(cal: &calendar::CalendarSpread) -> String {
    let (t_iv, t_theta, t_delta, t_atm, t_gap_min, t_gap_max) = cal.calendar_type.thresholds();
    let type_name = cal.calendar_type.name_cn();

    let gap_desc = match t_gap_max {
        Some(max) if max == t_gap_min => format!("={}个月", t_gap_min),
        Some(max) => format!("{}~{}个月", t_gap_min, max),
        None => format!("≥{}个月", t_gap_min),
    };

    // Rule 1: IV期限结构审计
    let iv_diff_pass = cal.iv_diff >= t_iv;
    let iv_diff_class = if iv_diff_pass { "computed-pass" } else { "pass" };
    let iv_diff_tooltip = format!(
        "期限结构倒挂审计({})：近月IV - 远月IV = {:+.1}%，要求≥{:.0}%。只有当近月IV显著高于远月时，你卖出的权利金才具有超额恐慌溢价，这是日历价差获利的核心动力。",
        type_name, cal.iv_diff * 100.0, t_iv * 100.0
    );

    // Rule 2: Theta效率审计
    let theta_pass = cal.theta_ratio >= t_theta;
    let theta_class = if theta_pass { "computed-pass" } else { "pass" };
    let theta_tooltip = format!(
        "时间价值杠杆审计({})：|近月Theta|/|远月Theta| = {:.2}x，要求≥{:.1}x。确保你每天收割的「租金」远超你支付的持仓成本。",
        type_name, cal.theta_ratio, t_theta
    );

    // Rule 3: Delta敞口审计
    let delta_pass = cal.net_delta.abs() <= t_delta;
    let delta_class = if delta_pass { "computed-pass" } else { "pass" };
    let delta_tooltip = format!(
        "中性对冲审计({})：|Net Delta| = {:.3}，要求≤{:.2}。日历价差应保持方向中性，Net Delta越小代表组合对标的小幅波动越不敏感。",
        type_name, cal.net_delta.abs(), t_delta
    );

    // Rule 4: 值平度审计
    let atm_pass = cal.atm_distance <= t_atm;
    let atm_class = if atm_pass { "computed-pass" } else { "pass" };
    let atm_tooltip = format!(
        "行权精准度审计({})：ATM距离 = {:.1}%，要求≤{:.0}%。标的价格距离行权价越近，Theta损耗最快。超出意味着组合已偏离「盈利帐篷」中心，收割效率将大幅衰减。",
        type_name, cal.atm_distance * 100.0, t_atm * 100.0
    );

    // Rule 5: 月份跨度审计
    let month_gap_pass = cal.month_gap >= t_gap_min && t_gap_max.map_or(true, |max| cal.month_gap <= max);
    let month_gap_class = if month_gap_pass { "computed-pass" } else { "pass" };
    let month_gap_tooltip = format!(
        "期限利差审计({})：跨{}个月，要求{}。拉开近远月的时间价值损耗梯度，但也需警惕远端Vega敞口的扩大。",
        type_name, cal.month_gap, gap_desc
    );

    // Bonus: 远月Vega风险审计
    let far_iv_pct_pass = cal.far_iv_percentile < 0.30;
    let far_iv_pct_class = if far_iv_pct_pass { "computed-pass" } else { "pass" };
    let far_iv_pct_tooltip = format!(
        "远月Vega风险审计：远月IV分位 {:.0}%，要求<30%。远月IV处于高位时买入成本高，且整体波动率下降会导致远月腿巨亏（Vega crush）。",
        cal.far_iv_percentile * 100.0
    );

    format!(
        r#"
        <div class="audit-tags-section">
            <div style="font-size: 11px; font-weight: bold; color: #e67e22; margin-bottom: 8px;">
                🔍 Super Level 1 审计标签 (日历价差 · {})
            </div>

            <div class="audit-phase">
                <span class="audit-tag {}">
                    IV期限结构审计
                    <span class="tooltip">{}</span>
                </span>
                <span class="audit-tag {}">
                    Theta效率审计
                    <span class="tooltip">{}</span>
                </span>
                <span class="audit-tag {}">
                    Delta敞口审计
                    <span class="tooltip">{}</span>
                </span>
                <span class="audit-tag {}">
                    值平度审计
                    <span class="tooltip">{}</span>
                </span>
                <span class="audit-tag {}">
                    月份跨度审计
                    <span class="tooltip">{}</span>
                </span>
                <span class="audit-tag {}">
                    远月Vega风险审计
                    <span class="tooltip">{}</span>
                </span>
            </div>
        </div>"#,
        type_name,
        iv_diff_class, iv_diff_tooltip,
        theta_class, theta_tooltip,
        delta_class, delta_tooltip,
        atm_class, atm_tooltip,
        month_gap_class, month_gap_tooltip,
        far_iv_pct_class, far_iv_pct_tooltip,
    )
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

    let products: Vec<&str> = match &cli.symbol {
        Some(product) => {
            if api_config::get_api_config(product).is_none() {
                eprintln!("❌ Unknown product: {}", product);
                eprintln!("Available: {}", api_config::list_products().join(", "));
                std::process::exit(1);
            }
            vec![product]
        }
        None => {
            let all = api_config::list_products();
            eprintln!("🔄 Scanning all {} products for Super Level 1 combos...", all.len());
            all
        }
    };

    let mut results: Vec<ScanResults> = Vec::new();

    for product in products {
        if let Some(result) = scan_product(product, &cli) {
            if !result.spread_combos.is_empty() || !result.iron_condors.is_empty() || !result.calendar_spreads.is_empty() || cli.symbol.is_some() {
                results.push(result);
            }
        }
    }

    if results.is_empty() {
        eprintln!("⚠️ No Super Level 1 results found");
        eprintln!("   Try using --maximum flag to relax all filters");
        return;
    }

    // Generate combined HTML report
    let html = generate_combined_html(&results, &cli);
    let output_path = PathBuf::from(RESULT_DIR).join(format!("{}.html", cli.output));

    fs::write(&output_path, html).unwrap_or_else(|e| {
        eprintln!("❌ Failed to write report: {}", e);
        std::process::exit(1);
    });

    eprintln!("\n✅ Report generated: {}", output_path.display());

    // Print summary
    let total_spreads: usize = results.iter().map(|r| r.spread_combos.len()).sum();
    let total_iron_condors: usize = results.iter().map(|r| r.iron_condors.len()).sum();
    let total_calendars: usize = results.iter().map(|r| r.calendar_spreads.len()).sum();
    let total_super = total_spreads + total_iron_condors + total_calendars;

    eprintln!("📊 Summary:");
    eprintln!("   Total Super Level 1 (AAA级): {}", total_super);
    eprintln!("   Vertical Spreads: {}", total_spreads);
    eprintln!("   Iron Condors: {}", total_iron_condors);
    eprintln!("   Calendar Spreads: {}", total_calendars);
}
