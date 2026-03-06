use std::collections::HashMap;
use std::fs;
use std::path::PathBuf;

use clap::Parser;
use dotenv;
use options_spread_scanner::{
    api_config, fetcher, llm, scanner, FormulaType, RiskReward, ScanConfig, SpreadCombo,
};

const RESULT_DIR: &str = "result";
const DEFAULT_LEVEL: u8 = 2;
const DEFAULT_TOP: usize = 10;
const DEFAULT_BATCH: usize = 100;

#[derive(Parser)]
#[command(name = "spread-scanner")]
#[command(about = "期权价差组合扫描器 - Rust 高性能引擎")]
struct Cli {
    #[arg(short, long, default_value = "scan_report")]
    output: String,

    #[arg(short = 'F', long, default_value = "html")]
    format: String,

    #[arg(short, long)]
    symbol: Option<String>,

    #[arg(short, long, default_value = "1")]
    months: usize,

    #[arg(short, long, default_value = "all")]
    formula: String,

    #[arg(short, long, default_value = "2")]
    level: u8,

    #[arg(short, long, default_value = "10")]
    top: usize,

    #[arg(short, long, default_value = "100")]
    batch: usize,

    #[arg(long)]
    llm: bool,

    /// Filter to show only Super Level 1 (AAA级) combos
    #[arg(long)]
    super_only: bool,

    /// Market scene for Super Level 1 criteria (common, crash_bottom, high_consolidation, rally_fading)
    #[arg(long, default_value = "common")]
    scene: String,

    #[arg(long, default_value = "100")]
    min_vol: f64,

    /// Minimum abs(delta) for each leg (combos with any leg below this are filtered out)
    #[arg(long, default_value = "0.05")]
    min_delta: f64,

    /// Minimum risk-reward ratio (combos below this are filtered out)
    #[arg(long, default_value = "3.0")]
    min_rr: f64,

    /// Minimum max profit in yuan (combos below this are filtered out)
    #[arg(long, default_value = "2000")]
    min_profit: f64,
}

fn parse_formulas(s: &str) -> Vec<FormulaType> {
    match s {
        "all" => vec![FormulaType::CostWidth, FormulaType::IvSkew, FormulaType::Delta],
        "cost_width" => vec![FormulaType::CostWidth],
        "iv_skew" => vec![FormulaType::IvSkew],
        "delta" => vec![FormulaType::Delta],
        _ => {
            eprintln!("⚠️ Unknown formula '{}', using all", s);
            vec![FormulaType::CostWidth, FormulaType::IvSkew, FormulaType::Delta]
        }
    }
}

fn parse_scene(s: &str) -> options_spread_scanner::MarketScene {
    use options_spread_scanner::MarketScene;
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

#[derive(Debug, Clone)]
struct ProductResult {
    product: String,
    exchange: String,
    months: Vec<String>,
    total_options: usize,
    combos: Vec<SpreadCombo>,
}

fn scan_single_product(product: &str, cli: &Cli) -> Option<ProductResult> {
    let api_cfg = api_config::get_api_config(product)?;

    eprintln!("🚀 Fetching {} from {} ...", product, api_cfg.exchange);

    let all_options = match fetcher::fetch_all_options(&api_cfg) {
        Ok(opts) => opts,
        Err(e) => {
            eprintln!("❌ {} fetch failed: {}", product, e);
            return None;
        }
    };

    // Filter by liquidity (volume threshold)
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

    let formulas = parse_formulas(&cli.formula);
    let scene = parse_scene(&cli.scene);
    let config = ScanConfig {
        formulas,
        max_level: cli.level,
        top_n: cli.top,
        multiplier: api_cfg.multiplier,
        product: product.to_string(),
        scene,
    };

    let mut months: Vec<String> = options
        .iter()
        .map(|o| o.month.clone())
        .collect::<std::collections::HashSet<_>>()
        .into_iter()
        .collect();
    months.sort();

    eprintln!(
        "🔍 {} 扫描 {} 条期权, 月份: {}, 等级门槛: {}",
        product, total_options, months.join(", "), cli.level
    );

    let result = scanner::scan(&options, &config);

    // Flatten all combos from all formulas and levels
    let mut combos: Vec<SpreadCombo> = result
        .results
        .values()
        .flat_map(|levels| levels.values())
        .flatten()
        .cloned()
        .collect();

    // Filter by min delta (remove combos where any leg has abs(delta) < threshold)
    if cli.min_delta > 0.0 {
        let before = combos.len();
        combos.retain(|c| c.buy_delta.abs() >= cli.min_delta && c.sell_delta.abs() >= cli.min_delta);
        let filtered = before - combos.len();
        if filtered > 0 {
            eprintln!("   {} 组合因 |delta| < {} 被过滤", filtered, cli.min_delta);
        }
    }

    // Filter by combo liquidity: min leg >= min_vol, max leg >= 10 * min_vol
    if cli.min_vol > 0.0 {
        let before = combos.len();
        let threshold_low = cli.min_vol;
        let threshold_high = cli.min_vol * 10.0;
        combos.retain(|c| {
            let min_leg_vol = c.buy_vol.min(c.sell_vol);
            let max_leg_vol = c.buy_vol.max(c.sell_vol);
            min_leg_vol >= threshold_low && max_leg_vol >= threshold_high
        });
        let filtered = before - combos.len();
        if filtered > 0 {
            eprintln!("   {} 组合因流动性不足被过滤 (min<{} 或 max<{})", filtered, threshold_low as i32, threshold_high as i32);
        }
    }

    // Filter by min risk-reward ratio
    if cli.min_rr > 0.0 {
        let before = combos.len();
        combos.retain(|c| match &c.risk_reward {
            RiskReward::Infinite => true,
            RiskReward::Finite(v) => *v >= cli.min_rr,
        });
        let filtered = before - combos.len();
        if filtered > 0 {
            eprintln!("   {} 组合因盈亏比 < {} 被过滤", filtered, cli.min_rr);
        }
    }

    // Filter by min max profit
    if cli.min_profit > 0.0 {
        let before = combos.len();
        combos.retain(|c| c.max_profit_money >= cli.min_profit);
        let filtered = before - combos.len();
        if filtered > 0 {
            eprintln!("   {} 组合因最大收益 < ¥{:.0} 被过滤", filtered, cli.min_profit);
        }
    }

    // Filter by Super Level 1 (AAA级) if requested
    if cli.super_only {
        let before = combos.len();
        combos.retain(|c| c.is_super_level1);
        let filtered = before - combos.len();
        if filtered > 0 {
            eprintln!("   {} 组合因未达AAA级被过滤", filtered);
        }
    }

    let total = combos.len();
    let super_count = combos.iter().filter(|c| c.is_super_level1).count();

    if total > 0 {
        if super_count > 0 {
            eprintln!("✅ {} 找到 {} 个组合 (其中 {} 个AAA级-{})", product, total, super_count, scene.name_cn());
        } else {
            eprintln!("✅ {} 找到 {} 个组合", product, total);
        }
    } else {
        eprintln!("   {} 无匹配组合", product);
    }

    Some(ProductResult {
        product: product.to_string(),
        exchange: api_cfg.exchange,
        months,
        total_options,
        combos,
    })
}

/// Group combos by formula type
fn group_by_formula(combos: &[SpreadCombo]) -> HashMap<FormulaType, Vec<&SpreadCombo>> {
    let mut groups: HashMap<FormulaType, Vec<&SpreadCombo>> = HashMap::new();
    for combo in combos {
        groups.entry(combo.formula).or_default().push(combo);
    }
    groups
}

/// Get sortable risk_reward value (Infinite = f64::MAX, Finite = value)
fn risk_reward_sort_value(combo: &SpreadCombo) -> f64 {
    match &combo.risk_reward {
        RiskReward::Infinite => f64::MAX,
        RiskReward::Finite(v) => *v,
    }
}

/// Format a combo for LLM analysis
fn format_combo_for_llm(combo: &SpreadCombo) -> String {
    format!(
        r#"组合类型: {}
月份: {}
买入腿: {} 行权价{} 价格{:.2} IV{:.1}% Delta{:.3}
卖出腿: {} 行权价{} 价格{:.2} IV{:.1}% Delta{:.3}
净成本: {:.2}点 (¥{:.0})
宽度: {:.2}点 (¥{:.0})
最大收益: ¥{:.0}
盈亏比: {}"#,
        combo.direction.label(),
        combo.month,
        combo.buy_code, combo.buy_strike, combo.buy_price, combo.buy_iv * 100.0, combo.buy_delta,
        combo.sell_code, combo.sell_strike, combo.sell_price, combo.sell_iv * 100.0, combo.sell_delta,
        combo.net_cost, combo.net_cost_money,
        combo.width, combo.width_money,
        combo.max_profit_money,
        combo.risk_reward
    )
}

/// Generate audit tags HTML for Super Level 1 combos
fn generate_audit_tags_html_scanner(combo: &SpreadCombo) -> String {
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
    let cost_width_class = if cost_width_pass { "fail" } else { "pass" }; // Red if pass (rule met)
    let cost_width_tooltip = format!(
        "性价比审计: 成本宽度比 {:.1}%。{} 要求 {}。{}",
        cost_width_ratio * 100.0,
        if is_bull { "看涨" } else { "看跌" },
        if is_bull { "≤25%" } else { "≤30%" },
        if cost_width_pass { "✓ 符合 Super Level 1 标准" } else { "✗ 未达标" }
    );

    let net_delta_pass = net_delta >= 0.15 && net_delta <= 0.25;
    let net_delta_class = if net_delta_pass { "fail" } else { "pass" };
    let net_delta_tooltip = format!(
        "胜率平衡审计: 净Delta {:.3}，要求 0.15~0.25。{}",
        net_delta,
        if net_delta_pass { "✓ 符合标准" } else { "✗ 未达标" }
    );

    let buy_delta_pass = combo.buy_delta.abs() >= 0.35 && combo.buy_delta.abs() <= 0.50;
    let buy_delta_class = if buy_delta_pass { "fail" } else { "pass" };
    let buy_delta_tooltip = format!(
        "质量门槛审计: 买入腿Delta {:.3}，要求 0.35~0.50 (近ATM)。{}",
        combo.buy_delta.abs(),
        if buy_delta_pass { "✓ 符合标准" } else { "✗ 未达标" }
    );

    let iv_skew_pass = iv_skew > 0.03;
    let iv_skew_class = if iv_skew_pass { "fail" } else { "pass" };
    let iv_skew_tooltip = format!(
        "偏度套利审计: IV偏度 {:.1}%，要求 >3%。卖出腿IV应高于买入腿。{}",
        iv_skew * 100.0,
        if iv_skew_pass { "✓ 符合标准" } else { "✗ 未达标" }
    );

    // Phase 3: Execution Quality
    let slippage_estimate = combo.buy_price * 0.01 + combo.sell_price * 0.01; // 1% bid-ask estimate
    let slippage_ratio = slippage_estimate / combo.net_cost;
    let slippage_pass = slippage_ratio < 0.10;
    let slippage_class = if slippage_pass { "fail" } else { "pass" };
    let slippage_tooltip = format!(
        "流动性磨损审计: 预估滑点占成本 {:.1}%，要求 <10%。{}",
        slippage_ratio * 100.0,
        if slippage_pass { "✓ 符合标准" } else { "✗ 可能存在较大滑点" }
    );

    let oi_pass = combo.buy_vol > 500.0 && combo.sell_vol > 500.0;
    let oi_class = if oi_pass { "fail" } else { "pass" };
    let oi_tooltip = format!(
        "持仓深度审计: 买入腿成交量 {:.0}，卖出腿成交量 {:.0}。要求两腿均 >500。{}",
        combo.buy_vol,
        combo.sell_vol,
        if oi_pass { "✓ 符合标准" } else { "✗ 流动性不足" }
    );

    // DTE audit - always grey (we don't have DTE data)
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

fn main() {
    // Load .env from multiple possible locations
    // Try: current dir -> parent dir -> grandparent dir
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
            eprintln!("🔄 Scanning all {} products ...", all.len());
            all
        }
    };

    let mut results: Vec<ProductResult> = Vec::new();

    for product in products {
        if let Some(result) = scan_single_product(product, &cli) {
            if !result.combos.is_empty() || cli.symbol.is_some() {
                results.push(result);
            }
        }
    }

    if results.is_empty() {
        eprintln!("⚠️ No results found");
        return;
    }

    // LLM analysis if enabled
    let llm_analyses: HashMap<String, String> = if cli.llm {
        eprintln!("🤖 Running LLM analysis...");
        let client = llm::LlmClient::from_env();

        // Check if API key is configured
        if !client.is_configured() {
            eprintln!("   ❌ VOLCENGINE_API_KEY not found in environment");
            eprintln!("      Please set VOLCENGINE_API_KEY in .env file or environment");
            HashMap::new()
        } else {
            eprintln!("   ✓ API key configured, Using model: {}", client.model_name());

            // Collect all combos with their descriptions
            let all_combos: Vec<(String, &SpreadCombo)> = results
                .iter()
                .flat_map(|r| r.combos.iter().map(|c| (format_combo_for_llm(c), c)))
                .collect();

            if all_combos.is_empty() {
                eprintln!("   No combos to analyze");
                HashMap::new()
            } else {
                eprintln!("   Analyzing {} combos in batches of {}...", all_combos.len(), cli.batch);

                let mut analyses = HashMap::new();
                for chunk in all_combos.chunks(cli.batch) {
                    let descriptions: Vec<String> = chunk.iter().map(|(d, _)| d.clone()).collect();
                    let product = chunk.first().map(|(_, c)| c.product.as_str()).unwrap_or("");

                    match client.analyze_batch(product, &descriptions) {
                        Ok(batch_analyses) => {
                            for ((desc, _), analysis) in chunk.iter().zip(batch_analyses.iter()) {
                                analyses.insert(desc.clone(), analysis.clone());
                            }
                            eprintln!("   ✓ Analyzed batch of {} combos", chunk.len());
                        }
                        Err(e) => {
                            eprintln!("   ⚠️ LLM analysis failed: {}", e);
                            break;
                        }
                    }
                }
                analyses
            }
        }
    } else {
        HashMap::new()
    };

    // Generate output
    let output_path = PathBuf::from(RESULT_DIR).join(&cli.output);
    let html = generate_combined_html(&results, &cli, &llm_analyses);
    let final_path = output_path.with_extension("html");
    fs::write(&final_path, html).unwrap_or_else(|e| {
        eprintln!("❌ Cannot write {}: {}", final_path.display(), e);
        std::process::exit(1);
    });
    eprintln!("📄 HTML report saved: {}", final_path.display());
}

fn generate_combined_html(
    results: &[ProductResult],
    cli: &Cli,
    llm_analyses: &HashMap<String, String>,
) -> String {
    let mut html = String::new();

    html.push_str(r#"<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>期权价差组合扫描报告</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #f5f7fa; }
        .container { max-width: 1400px; margin: 0 auto; padding: 20px; }
        h1 { text-align: center; color: #2c3e50; margin-bottom: 20px; }
        .summary { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px; border-radius: 12px; margin-bottom: 20px; display: flex; justify-content: space-around; }
        .tab-container { background: white; border-radius: 12px; overflow: hidden; box-shadow: 0 2px 8px rgba(0,0,0,0.1); }
        .tab-nav { display: flex; border-bottom: 1px solid #e9ecef; }
        .tab-btn { flex: 1; padding: 15px 20px; border: none; background: none; cursor: pointer; font-size: 16px; font-weight: bold; color: #6c757d; transition: all 0.3s; }
        .tab-btn:hover { background: #f8f9fa; }
        .tab-btn.active { color: #667eea; border-bottom: 3px solid #667eea; }
        .tab-content { padding: 20px; }
        .tab-pane { display: none; }
        .tab-pane.active { display: block; }
        .product-section { background: #f8f9fa; border-radius: 12px; margin-bottom: 20px; border: 1px solid #e9ecef; }
        .product-header { background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%); color: white; padding: 15px 20px; cursor: pointer; display: flex; justify-content: space-between; align-items: center; border-radius: 12px 12px 0 0; user-select: none; }
        .product-header:hover { opacity: 0.9; }
        .product-header .toggle { transition: transform 0.3s; }
        .product-header.collapsed .toggle { transform: rotate(-90deg); }
        .product-content { max-height: 0; overflow: hidden; }
        .product-content.expanded { max-height: none; }
        .formula-section { margin-bottom: 20px; border: 1px solid #e9ecef; border-radius: 8px; }
        .formula-header { padding: 12px 16px; cursor: pointer; font-weight: bold; }
        .formula-costwidth { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; }
        .formula-ivskew { background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); color: white; }
        .formula-delta { background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%); color: white; }
        .level-content { max-height: 0; overflow: hidden; }
        .level-content.expanded { max-height: none; }
        .combo-card { padding: 16px; border-bottom: 1px solid #eee; background: white; }
        .combo-card:last-child { border-bottom: none; border-radius: 0 0 8px 8px; }
        .combo-header { display: flex; justify-content: space-between; margin-bottom: 10px; }
        .combo-type { font-weight: bold; }
        .level-1 { background: #d4edda; color: #155724; padding: 3px 10px; border-radius: 15px; font-size: 11px; }
        .level-2 { background: #fff3cd; color: #856404; padding: 3px 10px; border-radius: 15px; font-size: 11px; }
        .level-3 { background: #f8d7da; color: #721c24; padding: 3px 10px; border-radius: 15px; font-size: 11px; }
        .combo-details { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
        .leg { background: #f8f9fa; padding: 10px; border-radius: 6px; }
        .leg-title { font-weight: bold; margin-bottom: 6px; }
        .leg-row { display: flex; justify-content: space-between; font-size: 13px; margin-bottom: 3px; }
        .combo-metrics { display: flex; flex-wrap: wrap; gap: 12px; background: #e9ecef; padding: 8px 12px; border-radius: 6px; }
        .rr-infinite { background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; font-weight: bold; }
        .rr-high { color: #28a745; font-weight: bold; }
        .rr-good { color: #17a2b8; font-weight: bold; }
        .toggle { transition: transform 0.3s; }
        .collapsed .toggle { transform: rotate(-90deg); }
        .product-tag { display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 11px; background: #667eea; color: white; margin-left: 8px; }
        .llm-analysis { margin-top: 12px; padding: 12px; background: linear-gradient(135deg, #e8f4f8 0%, #f0f7ff 100%); border-left: 4px solid #667eea; border-radius: 0 6px 6px 0; font-size: 13px; line-height: 1.6; }
        .llm-title { font-weight: bold; color: #667eea; margin-bottom: 6px; }
        .super-level1 { border: 3px solid #ffd700; box-shadow: 0 0 15px rgba(255, 215, 0, 0.3); }
        .super-badge { background: linear-gradient(135deg, #ffd700 0%, #ffed4e 100%); color: #000; padding: 2px 8px; border-radius: 12px; font-size: 11px; font-weight: bold; margin-left: 8px; }
        .super-level1-indicator { margin-top: 12px; padding: 12px; background: linear-gradient(135deg, #fff9e6 0%, #fffbf0 100%); border-left: 4px solid #ffd700; border-radius: 0 6px 6px 0; }
        .super-title { font-weight: bold; color: #d4a017; margin-bottom: 6px; font-size: 14px; }
        .super-desc { font-size: 13px; color: #666; line-height: 1.6; }

        /* Audit Tags for Super Level 1 */
        .audit-tags-section { margin-top: 12px; padding: 12px; background: linear-gradient(to right, #f8f5ff 0%, #fff 100%); border-radius: 8px; border-left: 3px solid #9b59b6; }
        .audit-phase { margin-bottom: 10px; }
        .audit-phase-title { font-size: 12px; font-weight: bold; color: #666; margin-bottom: 5px; }
        .audit-tag { display: inline-block; padding: 3px 8px; margin: 2px 2px 2px 0; border-radius: 4px; font-size: 10px; font-weight: bold; cursor: help; position: relative; }
        .audit-tag.pass { background: #e0e0e0; color: #666; }
        .audit-tag.fail { background: #ef5350; color: white; }
        .audit-tag .tooltip { visibility: hidden; width: 300px; background-color: #333; color: #fff; text-align: left; border-radius: 6px; padding: 10px; position: absolute; z-index: 1000; bottom: 125%; left: 50%; margin-left: -150px; opacity: 0; transition: opacity 0.3s; font-size: 11px; font-weight: normal; line-height: 1.4; box-shadow: 0 4px 12px rgba(0,0,0,0.3); }
        .audit-tag .tooltip::after { content: ""; position: absolute; top: 100%; left: 50%; margin-left: -5px; border-width: 5px; border-style: solid; border-color: #333 transparent transparent transparent; }
        .audit-tag:hover .tooltip { visibility: visible; opacity: 1; }
    </style>
    <script>
        function switchTab(tabName) {
            document.querySelectorAll('.tab-btn').forEach(btn => btn.classList.remove('active'));
            document.querySelectorAll('.tab-pane').forEach(pane => pane.classList.remove('active'));
            document.getElementById('tab-btn-' + tabName).classList.add('active');
            document.getElementById('tab-' + tabName).classList.add('active');
        }
        function toggleLevel(id) {
            const content = document.getElementById('level-content-' + id);
            const header = document.getElementById('formula-header-' + id);
            if (content.classList.contains('expanded')) {
                content.classList.remove('expanded');
                header.classList.add('collapsed');
            } else {
                content.classList.add('expanded');
                header.classList.remove('collapsed');
            }
        }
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
        <h1>📊 期权价差组合扫描报告</h1>
"#);

    // Summary
    let total_products = results.len();
    let total_combos: usize = results.iter().map(|r| r.combos.len()).sum();
    let total_super: usize = results.iter().flat_map(|r| &r.combos).filter(|c| c.is_super_level1).count();

    html.push_str(&format!(
        r#"        <div class="summary">
            <div>扫描品种: <strong>{}</strong></div>
            <div>匹配组合: <strong>{}</strong></div>
            <div>💎 AAA级: <strong>{}</strong></div>
        </div>
"#,
        total_products, total_combos, total_super
    ));

    // Tab container
    html.push_str(r#"        <div class="tab-container">
            <div class="tab-nav">
                <button class="tab-btn active" onclick="switchTab('product')" id="tab-btn-product">📁 按品种聚合</button>
                <button class="tab-btn" onclick="switchTab('ranking')" id="tab-btn-ranking">🏆 全部按盈亏比</button>
            </div>
"#);

    // Tab 1: Group by Product (existing logic)
    html.push_str(r#"            <div id="tab-product" class="tab-content tab-pane active">
"#);

    for (idx, result) in results.iter().enumerate() {
        let collapsed_class = if idx == 0 { "" } else { " collapsed" };
        let expanded_class = if idx == 0 { " expanded" } else { "" };
        let super_count = result.combos.iter().filter(|c| c.is_super_level1).count();

        html.push_str(&format!(
            r#"                <div class="product-section">
                    <div id="product-header-{}" class="product-header{}" onclick="toggleProduct('{}')">
                        <span>📈 {} ({}) - {} 组合, {} 个AAA级</span>
                        <span class="toggle">▼</span>
                    </div>
                    <div id="product-content-{}" class="product-content{}">
"#,
            idx, collapsed_class, idx, result.product, result.exchange, result.combos.len(), super_count,
            idx, expanded_class
        ));

        if result.combos.is_empty() {
            html.push_str(r#"                    <div style="padding:20px;text-align:center;">无匹配组合</div>
"#);
        } else {
            let formula_groups = group_by_formula(&result.combos);

            for formula in [FormulaType::CostWidth, FormulaType::IvSkew, FormulaType::Delta] {
                let mut combos_for_formula = match formula_groups.get(&formula) {
                    Some(c) => c.clone(),
                    None => continue,
                };

                if combos_for_formula.is_empty() {
                    continue;
                }

                combos_for_formula.sort_by(|a, b| {
                    let a_val = risk_reward_sort_value(a);
                    let b_val = risk_reward_sort_value(b);
                    b_val.partial_cmp(&a_val).unwrap_or(std::cmp::Ordering::Equal)
                });

                let formula_names = ["成本宽度比", "IV偏度套利", "Delta胜率搭配"];
                let formula_idx = match formula {
                    FormulaType::CostWidth => 0,
                    FormulaType::IvSkew => 1,
                    FormulaType::Delta => 2,
                };
                let formula_class = match formula {
                    FormulaType::CostWidth => "formula-costwidth",
                    FormulaType::IvSkew => "formula-ivskew",
                    FormulaType::Delta => "formula-delta",
                };

                let section_id = format!("p{}-{}", idx, formula_idx);
                html.push_str(&format!(
                    r#"                    <div class="formula-section">
                        <div id="formula-header-{}" class="formula-header {} collapsed" onclick="toggleLevel('{}')">
                            <span>📊 {} ({})</span>
                            <span class="toggle">▼</span>
                        </div>
                        <div id="level-content-{}" class="level-content">
"#,
                    section_id, formula_class, section_id, formula_names[formula_idx], combos_for_formula.len(), section_id
                ));

                for combo in &combos_for_formula {
                    let level_class = match combo.level {
                        1 => "level-1",
                        2 => "level-2",
                        3 => "level-3",
                        _ => "level-3",
                    };

                    let rr_display = match &combo.risk_reward {
                        RiskReward::Infinite => "∞".to_string(),
                        RiskReward::Finite(v) => format!("{:.2}", v),
                    };
                    let rr_highlight = match &combo.risk_reward {
                        RiskReward::Infinite => "rr-infinite",
                        RiskReward::Finite(v) if *v >= 3.0 => "rr-high",
                        RiskReward::Finite(v) if *v >= 2.0 => "rr-good",
                        _ => "",
                    };

                    html.push_str(&format!(
                        r#"                        <div class="combo-card{}">
                            <div class="combo-header">
                                <span class="combo-type">{} {}{}</span>
                                <span class="{}">{}级</span>
                            </div>
                            <div class="combo-details">
                                <div class="leg">
                                    <div class="leg-title">📥 买入腿</div>
                                    <div class="leg-row"><span>代码</span><span>{}</span></div>
                                    <div class="leg-row"><span>行权价</span><span>{}</span></div>
                                    <div class="leg-row"><span>价格</span><span>{}</span></div>
                                    <div class="leg-row"><span>IV</span><span>{:.2}%</span></div>
                                    <div class="leg-row"><span>Delta</span><span>{:.4}</span></div>
                                </div>
                                <div class="leg">
                                    <div class="leg-title">📤 卖出腿</div>
                                    <div class="leg-row"><span>代码</span><span>{}</span></div>
                                    <div class="leg-row"><span>行权价</span><span>{}</span></div>
                                    <div class="leg-row"><span>价格</span><span>{}</span></div>
                                    <div class="leg-row"><span>IV</span><span>{:.2}%</span></div>
                                    <div class="leg-row"><span>Delta</span><span>{:.4}</span></div>
                                </div>
                            </div>
                            <div class="combo-metrics">
                                <span class="{}">📊 盈亏比: <strong>{}</strong></span>
                                <span>💰 净成本: <strong>{:.2}</strong> (¥{:.0})</span>
                                <span>📏 宽度: <strong>{:.2}</strong> (¥{:.0})</span>
                                <span>🏆 最大收益: <strong>¥{:.0}</strong></span>
                                <span style="color: #667eea; font-size: 0.9em;">📐 {}</span>
                            </div>"#,
                        if combo.is_super_level1 { " super-level1" } else { "" },
                        combo.direction.label(),
                        combo.month,
                        if combo.is_super_level1 { " <span class=\"super-badge\">💎 AAA</span>" } else { "" },
                        level_class,
                        combo.level,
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
                        rr_highlight,
                        rr_display,
                        combo.net_cost,
                        combo.net_cost_money,
                        combo.width,
                        combo.width_money,
                        combo.max_profit_money,
                        combo.desc  // Add formula description
                    ));

                    // Add Super Level 1 indicator if applicable
                    if combo.is_super_level1 {
                        html.push_str(&format!(
                            r#"
                            <div class="super-level1-indicator">
                                <div class="super-title">💎 Super Level 1 (AAA级)</div>
                                <div class="super-desc">{}</div>
                            </div>"#,
                            combo.super_level1_desc
                        ));

                        // Add audit tags section
                        html.push_str(&generate_audit_tags_html_scanner(combo));
                    }

                    // Add LLM analysis if available
                    let combo_key = format_combo_for_llm(combo);
                    if let Some(analysis) = llm_analyses.get(&combo_key) {
                        html.push_str(&format!(
                            r#"
                            <div class="llm-analysis">
                                <div class="llm-title">🤖 AI分析</div>
                                <div>{}</div>
                            </div>"#,
                            analysis.replace('\n', "<br>")
                        ));
                    }

                    html.push_str("\n                        </div>\n");
                }

                html.push_str("                    </div>\n                </div>\n");
            }
        }

        html.push_str("            </div>\n            </div>\n");
    }

    html.push_str("        </div>\n"); // End tab-product

    // Tab 2: All combos sorted by risk-reward
    // Collect all combos and sort by risk-reward first so we know the count
    let mut all_combos: Vec<&SpreadCombo> = results.iter().flat_map(|r| r.combos.iter()).collect();
    all_combos.sort_by(|a, b| {
        let a_val = risk_reward_sort_value(a);
        let b_val = risk_reward_sort_value(b);
        b_val.partial_cmp(&a_val).unwrap_or(std::cmp::Ordering::Equal)
    });

    html.push_str(&format!(r#"            <div id="tab-ranking" class="tab-content tab-pane">
                <div class="formula-section">
                    <div class="formula-header" style="background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); color: white; cursor: default;">
                        <span>🏆 全部组合按盈亏比排序 (共{}个)</span>
                    </div>
                    <div class="level-content expanded">
"#, all_combos.len()));

    for combo in &all_combos {
        let level_class = match combo.level {
            1 => "level-1",
            2 => "level-2",
            3 => "level-3",
            _ => "level-3",
        };

        let rr_display = match &combo.risk_reward {
            RiskReward::Infinite => "∞".to_string(),
            RiskReward::Finite(v) => format!("{:.2}", v),
        };
        let rr_highlight = match &combo.risk_reward {
            RiskReward::Infinite => "rr-infinite",
            RiskReward::Finite(v) if *v >= 3.0 => "rr-high",
            RiskReward::Finite(v) if *v >= 2.0 => "rr-good",
            _ => "",
        };

        html.push_str(&format!(
            r#"                    <div class="combo-card">
                        <div class="combo-header">
                            <span class="combo-type">{} {} <span class="product-tag">{}</span></span>
                            <span class="{}">{}级</span>
                        </div>
                        <div class="combo-details">
                            <div class="leg">
                                <div class="leg-title">📥 买入腿</div>
                                <div class="leg-row"><span>代码</span><span>{}</span></div>
                                <div class="leg-row"><span>行权价</span><span>{}</span></div>
                                <div class="leg-row"><span>价格</span><span>{}</span></div>
                                <div class="leg-row"><span>IV</span><span>{:.2}%</span></div>
                                <div class="leg-row"><span>Delta</span><span>{:.4}</span></div>
                            </div>
                            <div class="leg">
                                <div class="leg-title">📤 卖出腿</div>
                                <div class="leg-row"><span>代码</span><span>{}</span></div>
                                <div class="leg-row"><span>行权价</span><span>{}</span></div>
                                <div class="leg-row"><span>价格</span><span>{}</span></div>
                                <div class="leg-row"><span>IV</span><span>{:.2}%</span></div>
                                <div class="leg-row"><span>Delta</span><span>{:.4}</span></div>
                            </div>
                        </div>
                        <div class="combo-metrics">
                            <span class="{}">📊 盈亏比: <strong>{}</strong></span>
                            <span>💰 净成本: <strong>{:.2}</strong> (¥{:.0})</span>
                            <span>📏 宽度: <strong>{:.2}</strong> (¥{:.0})</span>
                            <span>🏆 最大收益: <strong>¥{:.0}</strong></span>
                            <span style="color: #667eea; font-size: 0.9em;">📐 {}</span>
                        </div>"#,
            combo.direction.label(),
            combo.month,
            combo.product,
            level_class,
            combo.level,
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
            rr_highlight,
            rr_display,
            combo.net_cost,
            combo.net_cost_money,
            combo.width,
            combo.width_money,
            combo.max_profit_money,
            combo.desc  // Add formula description
        ));

        // Add LLM analysis if available
        let combo_key = format_combo_for_llm(combo);
        if let Some(analysis) = llm_analyses.get(&combo_key) {
            html.push_str(&format!(
                r#"
                        <div class="llm-analysis">
                            <div class="llm-title">🤖 AI分析</div>
                            <div>{}</div>
                        </div>"#,
                analysis.replace('\n', "<br>")
            ));
        }

        html.push_str("\n                    </div>\n");
    }

    html.push_str(r#"                </div>
            </div>
        </div>
"#);

    html.push_str("    </div>\n"); // End tab-container
    html.push_str("    </div>\n</body>\n</html>\n");

    html
}

