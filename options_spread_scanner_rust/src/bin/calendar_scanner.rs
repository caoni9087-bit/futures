use std::collections::HashMap;
use std::fs;
use std::path::PathBuf;

use clap::Parser;
use dotenv;
use options_spread_scanner::{
    api_config, calendar, fetcher, CalendarConfig, CalendarType,
};

const RESULT_DIR: &str = "result";

#[derive(Parser)]
#[command(name = "calendar-scanner")]
#[command(about = "日历价差扫描器 - 跨月Theta收割")]
struct Cli {
    #[arg(short, long, default_value = "calendar_report")]
    output: String,

    #[arg(short = 'F', long, default_value = "html")]
    format: String,

    #[arg(short, long)]
    symbol: Option<String>,

    /// Maximum quality level to show (1-4, default: 2)
    #[arg(short, long, default_value = "2")]
    level: u8,

    /// Top N results per quality level
    #[arg(short, long, default_value = "10")]
    top: usize,

    /// Calendar spread type (common, seasonal, event)
    #[arg(long, default_value = "common")]
    calendar_type: String,

    /// Month gap override (0 = use calendar-type default)
    #[arg(long, default_value = "0")]
    month_gap: u32,

    /// Maximum ATM distance (default: 0.15 = 15%)
    #[arg(long, default_value = "0.15")]
    max_atm_distance: f64,

    /// Minimum volume for each leg (0 to disable)
    #[arg(long, default_value = "100")]
    min_vol: f64,

    /// Minimum abs(delta) for each leg (0 to disable)
    #[arg(long, default_value = "0.05")]
    min_delta: f64,

    /// Show only Super Level 1 (AAA级) opportunities
    #[arg(long, default_value = "false")]
    super_only: bool,

    /// Maximum mode: relax all filters to get MAXIMUM results
    /// Sets min_vol=0, min_delta=0, max_atm_distance=0.25, level=4, top=999
    #[arg(long, default_value = "false")]
    maximum: bool,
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

fn scan_product(product: &str, cli: &Cli) -> Option<Vec<calendar::CalendarSpread>> {
    let api_cfg = api_config::get_api_config(product)?;

    eprintln!("🚀 Fetching {} from {} ...", product, api_cfg.exchange);

    let all_options = match fetcher::fetch_all_options(&api_cfg) {
        Ok(opts) => opts,
        Err(e) => {
            eprintln!("❌ {} fetch failed: {}", product, e);
            return None;
        }
    };

    // Effective filter values (maximum mode relaxes everything)
    let min_vol = if cli.maximum { 0.0 } else { cli.min_vol };
    let min_delta = if cli.maximum { 0.0 } else { cli.min_delta };
    let max_atm_distance = if cli.maximum { 0.25 } else { cli.max_atm_distance };
    let max_level = if cli.maximum { 4 } else { cli.level };
    let top_n = if cli.maximum { 999 } else { cli.top };

    // Apply volume filter
    let filtered: Vec<_> = if min_vol > 0.0 {
        let original_count = all_options.len();
        let filtered: Vec<_> = all_options.into_iter().filter(|o| o.volume >= min_vol).collect();
        let after_count = filtered.len();
        if original_count != after_count {
            eprintln!("   {} 期权因成交量 < {} 被过滤", original_count - after_count, min_vol as i32);
        }
        filtered
    } else {
        all_options
    };

    if filtered.is_empty() {
        eprintln!("⚠️ {}: no options found", product);
        return None;
    }

    eprintln!("🔍 {} 扫描 {} 条期权", product, filtered.len());

    let cal_type = parse_calendar_type(&cli.calendar_type);
    let (_, _, _, _, type_min_gap, _) = cal_type.thresholds();
    let effective_gap = if cli.month_gap > 0 { cli.month_gap } else { type_min_gap };

    let config = CalendarConfig {
        min_month_gap: effective_gap,
        max_atm_distance,
        min_vol,
        min_delta,
        max_level,
        top_n,
        ..CalendarConfig::default()
    };

    let mut spreads = calendar::find_calendar_spreads(&filtered, &config, api_cfg.multiplier, product, cal_type);

    // Apply asymmetric volume liquidity filter
    if min_vol > 0.0 {
        let before = spreads.len();
        let threshold_low = min_vol;
        let threshold_high = min_vol * 10.0;
        spreads.retain(|c| {
            let min_leg_vol = c.sell_vol.min(c.buy_vol);
            let max_leg_vol = c.sell_vol.max(c.buy_vol);
            min_leg_vol >= threshold_low && max_leg_vol >= threshold_high
        });
        if spreads.len() < before {
            eprintln!("   {} 日历价差因流动性不足被过滤", before - spreads.len());
        }
    }

    // Filter for super_only if requested
    if cli.super_only {
        let before = spreads.len();
        spreads.retain(|c| c.is_super_level1);
        eprintln!("   {} 日历价差 (Super Level 1: {})", before, spreads.len());
    } else {
        let super_count = spreads.iter().filter(|c| c.is_super_level1).count();
        eprintln!("   {} 日历价差 (Super Level 1: {})", spreads.len(), super_count);
    }

    Some(spreads)
}

fn generate_html(spreads: &[calendar::CalendarSpread], cli: &Cli, product: &str) -> String {
    let timestamp = chrono::Local::now().format("%Y-%m-%d %H:%M:%S").to_string();
    let cal_type = parse_calendar_type(&cli.calendar_type);
    let type_name = cal_type.name_cn();

    let super_count = spreads.iter().filter(|c| c.is_super_level1).count();
    let product_count = {
        let mut prods: Vec<&str> = spreads.iter().map(|s| s.product.as_str()).collect();
        prods.sort();
        prods.dedup();
        prods.len()
    };

    let mut html = format!(r#"<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>日历价差扫描报告 - {}</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #f5f7fa; }}
        .container {{ max-width: 1400px; margin: 0 auto; padding: 20px; }}

        .header {{
            background: linear-gradient(135deg, #e67e22 0%, #f39c12 100%);
            color: white;
            padding: 30px;
            border-radius: 12px;
            margin-bottom: 20px;
            text-align: center;
        }}
        .header h1 {{ font-size: 28px; margin-bottom: 10px; }}
        .header .meta {{ font-size: 14px; opacity: 0.9; }}

        .summary {{
            background: white;
            padding: 20px;
            border-radius: 12px;
            margin-bottom: 20px;
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 15px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
        }}
        .summary-item {{ text-align: center; padding: 10px; }}
        .summary-label {{ font-size: 12px; color: #6b7280; margin-bottom: 5px; }}
        .summary-value {{ font-size: 24px; font-weight: bold; color: #e67e22; }}

        .combo-card {{
            background: white;
            padding: 15px;
            margin-bottom: 15px;
            border-radius: 8px;
            border-left: 4px solid #e67e22;
            box-shadow: 0 2px 4px rgba(0,0,0,0.05);
        }}
        .combo-card:hover {{ box-shadow: 0 4px 12px rgba(0,0,0,0.1); }}
        .combo-card.super {{ border-left-color: #ffd700; }}

        .combo-header {{
            display: flex;
            justify-content: space-between;
            margin-bottom: 10px;
            align-items: center;
        }}
        .combo-title {{ font-weight: bold; color: #2c3e50; font-size: 15px; }}
        .super-badge {{
            background: linear-gradient(135deg, #ffd700 0%, #ffed4e 100%);
            color: #000;
            padding: 3px 10px;
            border-radius: 12px;
            font-size: 12px;
            font-weight: bold;
        }}
        .level-badge {{
            background: #e2e8f0;
            color: #475569;
            padding: 3px 10px;
            border-radius: 12px;
            font-size: 12px;
            font-weight: bold;
        }}

        .combo-details {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 12px;
            margin-bottom: 12px;
        }}
        .leg {{ background: #f8f9fa; padding: 10px; border-radius: 6px; font-size: 13px; }}
        .leg.sell {{ border-left: 3px solid #ef4444; }}
        .leg.buy {{ border-left: 3px solid #10b981; }}
        .leg-row {{ display: flex; justify-content: space-between; margin-bottom: 3px; }}

        .metrics {{
            display: flex;
            flex-wrap: wrap;
            gap: 10px;
            background: #f1f5f9;
            padding: 10px;
            border-radius: 6px;
            font-size: 13px;
        }}
        .metric {{ display: flex; gap: 5px; }}
        .metric-label {{ color: #6b7280; }}
        .metric-value {{ font-weight: bold; color: #2c3e50; }}

        .super-desc {{
            margin-top: 10px;
            padding: 8px 12px;
            background: linear-gradient(to right, #fff9e6 0%, #fffbf0 100%);
            border-left: 3px solid #ffd700;
            border-radius: 0 4px 4px 0;
            font-size: 13px;
            color: #666;
        }}

        .no-results {{
            text-align: center;
            padding: 40px;
            color: #6b7280;
            font-style: italic;
        }}

        .product-section {{
            margin-bottom: 20px;
        }}
        .product-header {{
            background: linear-gradient(135deg, #e67e22 0%, #f39c12 100%);
            color: white;
            padding: 12px 18px;
            border-radius: 8px;
            margin-bottom: 10px;
            font-weight: bold;
            font-size: 15px;
            cursor: pointer;
            display: flex;
            justify-content: space-between;
            align-items: center;
            user-select: none;
        }}
        .product-header:hover {{ opacity: 0.9; }}
        .product-header .toggle {{ transition: transform 0.3s; }}
        .product-header.collapsed .toggle {{ transform: rotate(-90deg); }}
        .product-content {{
            max-height: 0;
            overflow: hidden;
            transition: max-height 0.3s ease-out;
        }}
        .product-content.expanded {{
            max-height: none;
        }}

        .audit-tags-section {{
            padding: 12px;
        }}
        .audit-phase {{
            margin-bottom: 10px;
        }}
        .audit-tag {{
            display: inline-block;
            padding: 3px 8px;
            margin: 2px 2px 2px 0;
            border-radius: 4px;
            font-size: 10px;
            font-weight: bold;
            cursor: help;
            position: relative;
        }}
        .audit-tag.pass {{
            background: #e0e0e0;
            color: #666;
        }}
        .audit-tag.computed-pass {{
            background: #4caf50;
            color: white;
        }}
        .audit-tag.computed-fail {{
            background: #ef5350;
            color: white;
        }}
        .audit-tag .tooltip {{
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
        }}
        .audit-tag .tooltip::after {{
            content: "";
            position: absolute;
            top: 50%;
            left: -5px;
            margin-top: -5px;
            border-width: 5px;
            border-style: solid;
            border-color: transparent #333 transparent transparent;
        }}
        .audit-tag:hover .tooltip {{
            visibility: visible;
            opacity: 1;
        }}
    </style>
    <script>
        function toggleProduct(id) {{
            const content = document.getElementById('product-content-' + id);
            const header = document.getElementById('product-header-' + id);
            if (content.classList.contains('expanded')) {{
                content.classList.remove('expanded');
                header.classList.add('collapsed');
            }} else {{
                content.classList.add('expanded');
                header.classList.remove('collapsed');
            }}
        }}
    </script>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📅 日历价差扫描报告</h1>
            <div class="meta">
                品种: {} | 类型: {} | 扫描时间: {} | 质量等级: ≤{}
            </div>
        </div>

        <div class="summary">
            <div class="summary-item">
                <div class="summary-label">品种数</div>
                <div class="summary-value">{}</div>
            </div>
            <div class="summary-item">
                <div class="summary-label">总数</div>
                <div class="summary-value">{}</div>
            </div>
            <div class="summary-item">
                <div class="summary-label">AAA级</div>
                <div class="summary-value">{}</div>
            </div>
            <div class="summary-item">
                <div class="summary-label">月份间距</div>
                <div class="summary-value">{}</div>
            </div>
        </div>
"#, product, product, type_name, timestamp, cli.level, product_count, spreads.len(), super_count,
    if cli.month_gap > 0 { format!("{}", cli.month_gap) } else { "自动".to_string() });

    if spreads.is_empty() {
        html.push_str(r#"<div class="no-results">未找到符合条件的日历价差组合</div>"#);
    } else {
        // Group spreads by product, preserving insertion order
        let mut product_order: Vec<String> = Vec::new();
        let mut by_product: HashMap<String, Vec<&calendar::CalendarSpread>> = HashMap::new();
        for spread in spreads {
            if !by_product.contains_key(&spread.product) {
                product_order.push(spread.product.clone());
            }
            by_product.entry(spread.product.clone()).or_default().push(spread);
        }

        for (idx, prod) in product_order.iter().enumerate() {
            let prod_spreads = &by_product[prod];
            let prod_super = prod_spreads.iter().filter(|c| c.is_super_level1).count();

            // Product collapsible header (first product expanded by default)
            let collapsed_class = if idx == 0 { "" } else { " collapsed" };
            let expanded_class = if idx == 0 { " expanded" } else { "" };

            html.push_str(&format!(r#"
        <div class="product-section">
            <div id="product-header-{}" class="product-header{}" onclick="toggleProduct('{}')">
                <span>📈 {} ({} 个组合, {} 个AAA级)</span>
                <span class="toggle">▼</span>
            </div>
            <div id="product-content-{}" class="product-content{}">
"#, idx, collapsed_class, idx, prod, prod_spreads.len(), prod_super, idx, expanded_class));

            for spread in prod_spreads {
                html.push_str(&generate_calendar_card_html(spread));
            }

            html.push_str("            </div>\n        </div>");
        }
    }

    html.push_str(r#"
    </div>
</body>
</html>"#);

    html
}

fn generate_calendar_card_html(spread: &calendar::CalendarSpread) -> String {
    let opt_type_label = match spread.opt_type {
        options_spread_scanner::OptionType::Call => "Call",
        options_spread_scanner::OptionType::Put => "Put",
    };

    let card_class = if spread.is_super_level1 { "combo-card super" } else { "combo-card" };
    let badge: String = if spread.is_super_level1 {
        r#"<span class="super-badge">💎 AAA</span>"#.to_string()
    } else {
        format!(r#"<span class="level-badge">L{} {}</span>"#, spread.quality_level, spread.quality_name)
    };

    let mut card = format!(r#"
        <div class="{}">
            <div class="combo-header">
                <span class="combo-title">📅 {} {:.0} ({} → {})</span>
                {}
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
                    <div class="leg-row"><span>成交量</span><span>{:.0}</span></div>
                </div>
                <div class="leg buy">
                    <div style="font-weight: bold; margin-bottom: 5px;">📥 买入远月 ({})</div>
                    <div class="leg-row"><span>代码</span><span>{}</span></div>
                    <div class="leg-row"><span>行权价</span><span>{:.0}</span></div>
                    <div class="leg-row"><span>价格</span><span>{:.2}</span></div>
                    <div class="leg-row"><span>IV</span><span>{:.1}%</span></div>
                    <div class="leg-row"><span>Delta</span><span>{:.3}</span></div>
                    <div class="leg-row"><span>Theta</span><span>{:.4}</span></div>
                    <div class="leg-row"><span>成交量</span><span>{:.0}</span></div>
                </div>
            </div>
            <div class="metrics">
                <span class="metric"><span class="metric-label">IV差:</span><span class="metric-value">{:+.1}%</span></span>
                <span class="metric"><span class="metric-label">Theta比:</span><span class="metric-value">{:.2}x</span></span>
                <span class="metric"><span class="metric-label">净Delta:</span><span class="metric-value">{:.3}</span></span>
                <span class="metric"><span class="metric-label">ATM距离:</span><span class="metric-value">{:.1}%</span></span>
                <span class="metric"><span class="metric-label">净成本:</span><span class="metric-value">{:.2} (¥{:.0})</span></span>
                <span class="metric"><span class="metric-label">跨月:</span><span class="metric-value">{}个月</span></span>
                <span class="metric"><span class="metric-label">远月IV分位:</span><span class="metric-value">{:.0}%</span></span>
            </div>"#,
        card_class,
        opt_type_label, spread.strike, spread.near_month, spread.far_month,
        badge,
        // Sell leg
        spread.near_month, spread.sell_code, spread.strike, spread.sell_price,
        spread.sell_iv * 100.0, spread.sell_delta, spread.sell_theta, spread.sell_vol,
        // Buy leg
        spread.far_month, spread.buy_code, spread.strike, spread.buy_price,
        spread.buy_iv * 100.0, spread.buy_delta, spread.buy_theta, spread.buy_vol,
        // Metrics
        spread.iv_diff * 100.0, spread.theta_ratio, spread.net_delta,
        spread.atm_distance * 100.0, spread.net_cost, spread.net_cost_money,
        spread.month_gap, spread.far_iv_percentile * 100.0
    );

    if spread.is_super_level1 {
        card.push_str(&format!(r#"
            <div class="super-desc">{}</div>"#, spread.super_level1_desc));
    }

    card.push_str(&generate_calendar_audit_tags_html(spread));
    card.push_str("\n        </div>");
    card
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
            vec![product.as_str()]
        }
        None => {
            // All products mode
            api_config::list_products()
        }
    };

    let mut all_spreads = Vec::new();
    for product in &products {
        if let Some(spreads) = scan_product(product, &cli) {
            all_spreads.extend(spreads);
        }
    }

    if all_spreads.is_empty() {
        eprintln!("⚠️ No calendar spreads found");
        std::process::exit(0);
    }

    // Generate output
    let output_path = PathBuf::from(RESULT_DIR).join(format!("{}.html", cli.output));
    let product_name = if products.len() == 1 { products[0] } else { "全部品种" };
    let html = generate_html(&all_spreads, &cli, product_name);

    fs::write(&output_path, html).unwrap_or_else(|e| {
        eprintln!("❌ Failed to write output: {}", e);
        std::process::exit(1);
    });

    eprintln!("✅ Report saved to: {}", output_path.display());
    eprintln!("📊 Summary:");
    eprintln!("   Total: {}", all_spreads.len());
    eprintln!("   Super Level 1 (AAA级): {}", all_spreads.iter().filter(|c| c.is_super_level1).count());
}
