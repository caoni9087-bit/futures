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

    /// Minimum credit-to-width ratio (default: 0.30 = 30%)
    #[arg(long, default_value = "0.30")]
    min_credit_ratio: f64,

    /// Target delta for short legs (default: 0.20)
    #[arg(long, default_value = "0.20")]
    target_delta: f64,

    /// Wing width in points (distance between short and long legs)
    #[arg(long, default_value = "100")]
    wing_width: f64,

    #[arg(long, default_value = "100")]
    min_vol: f64,

    /// Minimum total credit in yuan
    #[arg(long, default_value = "1000")]
    min_credit: f64,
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

                // Check delta target for short call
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

                        // Check delta target for short put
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
                        if total_credit_money < cli.min_credit {
                            continue;
                        }

                        // Max loss is the larger wing width minus total credit
                        let max_wing = call_wing.max(put_wing);
                        let max_loss = max_wing - total_credit;
                        let max_loss_money = max_loss * multiplier;

                        // Credit-to-width ratio
                        let credit_ratio = total_credit / max_wing;

                        if credit_ratio < cli.min_credit_ratio {
                            continue;
                        }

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
                        });
                    }
                }
            }
        }
    }

    // Sort by credit-to-width ratio (higher is better)
    condors.sort_by(|a, b| b.credit_to_width_ratio.partial_cmp(&a.credit_to_width_ratio).unwrap());

    condors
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
        .condor.excellent { border-left-color: #27ae60; }
        .condor.good { border-left-color: #f39c12; }
        .leg { display: inline-block; margin: 5px 10px; padding: 8px; background: #ecf0f1; border-radius: 4px; }
        .leg.buy { background: #e8f5e9; }
        .leg.sell { background: #ffebee; }
        .metrics { margin-top: 10px; padding: 10px; background: #f8f9fa; border-radius: 4px; }
        .metric { display: inline-block; margin-right: 20px; }
        .label { font-weight: bold; color: #555; }
        .value { color: #2c3e50; }
        .excellent-badge { background: #27ae60; color: white; padding: 3px 8px; border-radius: 3px; font-size: 12px; }
        .good-badge { background: #f39c12; color: white; padding: 3px 8px; border-radius: 3px; font-size: 12px; }
    </style>
</head>
<body>
    <h1>🦅 铁鹰式价差扫描报告</h1>
"#);

    // Summary
    let excellent_count = condors.iter().filter(|c| c.credit_to_width_ratio >= 0.40).count();
    let good_count = condors.iter().filter(|c| c.credit_to_width_ratio >= 0.30 && c.credit_to_width_ratio < 0.40).count();

    html.push_str(&format!(r#"
    <div class="summary">
        <h2>扫描摘要</h2>
        <p>找到 <strong>{}</strong> 个铁鹰式组合</p>
        <p>优秀组合 (收租比 ≥40%): <strong>{}</strong> 个</p>
        <p>及格组合 (收租比 ≥30%): <strong>{}</strong> 个</p>
        <p>最低收租比要求: <strong>{:.1}%</strong></p>
        <p>目标Delta: <strong>{:.2}</strong></p>
        <p>翅膀宽度: <strong>{:.0} 点</strong></p>
    </div>
"#, condors.len(), excellent_count, good_count, cli.min_credit_ratio * 100.0, cli.target_delta, cli.wing_width));

    // Condors
    for condor in condors {
        let class = if condor.credit_to_width_ratio >= 0.40 {
            "condor excellent"
        } else if condor.credit_to_width_ratio >= 0.30 {
            "condor good"
        } else {
            "condor"
        };

        let badge = if condor.credit_to_width_ratio >= 0.40 {
            r#"<span class="excellent-badge">优秀</span>"#
        } else if condor.credit_to_width_ratio >= 0.30 {
            r#"<span class="good-badge">及格</span>"#
        } else {
            ""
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
    </div>
"#,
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
        ));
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
        let excellent = condors.iter().filter(|c| c.credit_to_width_ratio >= 0.40).count();
        eprintln!("✅ {} 找到 {} 个铁鹰组合 (其中 {} 个优秀)", product, condors.len(), excellent);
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

    // Sort all condors by credit ratio
    all_condors.sort_by(|a, b| b.credit_to_width_ratio.partial_cmp(&a.credit_to_width_ratio).unwrap());

    // Generate report
    let html = generate_html_report(&all_condors, &cli);
    let output_path = PathBuf::from(RESULT_DIR).join(format!("{}.html", cli.output));

    fs::write(&output_path, html).unwrap_or_else(|e| {
        eprintln!("❌ Failed to write report: {}", e);
        std::process::exit(1);
    });

    eprintln!("\n✅ Report generated: {}", output_path.display());
    eprintln!("📊 Total iron condors: {}", all_condors.len());

    let excellent = all_condors.iter().filter(|c| c.credit_to_width_ratio >= 0.40).count();
    let good = all_condors.iter().filter(|c| c.credit_to_width_ratio >= 0.30 && c.credit_to_width_ratio < 0.40).count();

    eprintln!("   优秀 (≥40%): {}", excellent);
    eprintln!("   及格 (≥30%): {}", good);
}
