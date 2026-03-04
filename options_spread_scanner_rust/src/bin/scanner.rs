use std::collections::HashMap;
use std::fs;
use std::path::PathBuf;

use clap::Parser;
use dotenv::dotenv;
use options_spread_scanner::{
    api_config, fetcher, llm, scanner, FormulaType, RiskReward, ScanConfig, SpreadCombo,
};

const RESULT_DIR: &str = "result";
const DEFAULT_LEVEL: u8 = 2;
const DEFAULT_TOP: usize = 10;
const DEFAULT_BATCH: usize = 5;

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

    #[arg(short, long, default_value = "5")]
    batch: usize,

    #[arg(long)]
    llm: bool,

    #[arg(long, default_value = "0")]
    min_vol: f64,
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
    let config = ScanConfig {
        formulas,
        max_level: cli.level,
        top_n: cli.top,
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
    let combos: Vec<SpreadCombo> = result
        .results
        .values()
        .flat_map(|levels| levels.values())
        .flatten()
        .cloned()
        .collect();

    let total = combos.len();
    if total > 0 {
        eprintln!("✅ {} 找到 {} 个组合", product, total);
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

