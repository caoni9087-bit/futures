//! 手动价差分析工具
//! 
//! 输入两个期权合约代码，自动获取行情数据，应用三个公式进行判定，
//! 并使用 LLM 生成分析报告和操作建议。

use clap::Parser;
use dotenv;
use std::path::PathBuf;

use options_spread_scanner::{
    api_config, fetcher, formula, llm, types::*, MarketScene,
};

#[derive(Parser)]
#[command(name = "manual-spread")]
#[command(about = "手动价差分析 - 输入两个合约代码，获取判定和LLM建议")]
struct Cli {
    /// 买入腿合约代码 (例如: fu2509C3000)
    #[arg(short = 'b', long)]
    buy: String,

    /// 卖出腿合约代码 (例如: fu2509C3100)
    #[arg(short = 's', long)]
    sell: String,

    /// 品种名称或代码 (例如: 燃油, fu)
    #[arg(short = 'p', long)]
    product: Option<String>,

    /// 市场场景 (common, crash_bottom, high_consolidation, rally_fading)
    #[arg(long, default_value = "common")]
    scene: String,

    /// 输出文件名 (保存到 result/ 目录)
    #[arg(short, long, default_value = "manual_spread_report")]
    output: String,

    /// 启用LLM分析
    #[arg(long, default_value = "true")]
    llm: bool,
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

/// 从 API 获取单个期权合约数据
fn fetch_option(code: &str, api_cfg: &api_config::ApiConfig) -> Result<OptionData, String> {
    eprintln!("🔍 正在查询合约 {} ...", code);
    
    // 获取该品种所有期权
    let all_options = fetcher::fetch_all_options(api_cfg)?;
    
    // 查找匹配的合约
    all_options
        .into_iter()
        .find(|opt| opt.code.to_lowercase() == code.to_lowercase())
        .ok_or_else(|| format!("❌ 合约 {} 未找到", code))
}

/// 确定价差方向 (Bull Call or Bear Put)
fn determine_direction(
    buy_opt: &OptionData,
    sell_opt: &OptionData,
) -> Result<SpreadDirection, String> {
    // 检查必须是同类型期权
    if buy_opt.opt_type != sell_opt.opt_type {
        return Err("❌ 两个合约必须是同类型 (都是Call或都是Put)".to_string());
    }

    // 检查必须是同月份
    if buy_opt.month != sell_opt.month {
        return Err("❌ 两个合约必须是同月份".to_string());
    }

    match buy_opt.opt_type {
        OptionType::Call => {
            if buy_opt.strike < sell_opt.strike {
                Ok(SpreadDirection::BullCall)
            } else {
                Err("❌ Bull Call Spread: 买入腿行权价应低于卖出腿".to_string())
            }
        }
        OptionType::Put => {
            if buy_opt.strike > sell_opt.strike {
                Ok(SpreadDirection::BearPut)
            } else {
                Err("❌ Bear Put Spread: 买入腿行权价应高于卖出腿".to_string())
            }
        }
    }
}

/// 应用三个公式并生成分析结果
fn analyze_spread(
    buy_opt: &OptionData,
    sell_opt: &OptionData,
    direction: SpreadDirection,
    multiplier: f64,
    product: &str,
    scene: MarketScene,
) -> SpreadCombo {
    // 计算三个公式
    let (cost_width_value, cost_width_level, cost_width_desc) = formula::calc_cost_width(
        buy_opt.price,
        sell_opt.price,
        buy_opt.strike,
        sell_opt.strike,
        buy_opt.delta,
        sell_opt.delta,
    );

    let (iv_skew_value, iv_skew_level, iv_skew_desc) = formula::calc_iv_skew(
        buy_opt.iv,
        sell_opt.iv,
        buy_opt.vega,
        sell_opt.vega,
    );

    let (delta_value, delta_level, delta_desc) = formula::calc_delta_combo(
        buy_opt.delta,
        sell_opt.delta,
    );

    // 计算基础指标
    let net_cost_points = buy_opt.price - sell_opt.price;
    let width_points = (sell_opt.strike - buy_opt.strike).abs();
    let max_profit_points = if net_cost_points > 0.0 {
        width_points - net_cost_points
    } else {
        width_points + net_cost_points.abs()
    };

    let net_cost_money = net_cost_points * multiplier;
    let width_money = width_points * multiplier;
    let max_profit_money = max_profit_points * multiplier;

    let risk_reward = if net_cost_money > 0.0 {
        RiskReward::Finite((max_profit_money / net_cost_money * 100.0).round() / 100.0)
    } else {
        RiskReward::Infinite
    };

    // 检查 Super Level 1
    let (is_super_level1, super_level1_desc) = formula::check_super_level1(
        buy_opt.price,
        sell_opt.price,
        buy_opt.strike,
        sell_opt.strike,
        buy_opt.iv,
        sell_opt.iv,
        buy_opt.delta,
        sell_opt.delta,
        buy_opt.vega,
        sell_opt.vega,
        scene,
    );

    SpreadCombo {
        direction,
        month: buy_opt.month.clone(),
        product: product.to_string(),
        formula: FormulaType::CostWidth, // 主公式
        level: cost_width_level.min(iv_skew_level).min(delta_level), // 取最低等级
        level_name: format!("综合等级 {}", cost_width_level.min(iv_skew_level).min(delta_level)),
        desc: format!(
            "成本宽度比: {} | IV偏度: {} | Delta搭配: {}",
            cost_width_desc, iv_skew_desc, delta_desc
        ),
        value: cost_width_value,
        net_cost: (net_cost_points * 100.0).round() / 100.0,
        width: (width_points * 100.0).round() / 100.0,
        max_profit: (max_profit_points * 100.0).round() / 100.0,
        risk_reward,
        net_cost_money: (net_cost_money * 100.0).round() / 100.0,
        width_money: (width_money * 100.0).round() / 100.0,
        max_profit_money: (max_profit_money * 100.0).round() / 100.0,
        multiplier,
        buy_code: buy_opt.code.clone(),
        buy_strike: buy_opt.strike,
        buy_price: buy_opt.price,
        buy_iv: buy_opt.iv,
        buy_delta: buy_opt.delta,
        buy_vol: buy_opt.volume,
        buy_vega: buy_opt.vega,
        sell_code: sell_opt.code.clone(),
        sell_strike: sell_opt.strike,
        sell_price: sell_opt.price,
        sell_iv: sell_opt.iv,
        sell_delta: sell_opt.delta,
        sell_vol: sell_opt.volume,
        sell_vega: sell_opt.vega,
        is_super_level1,
        super_level1_desc,
    }
}

/// 生成LLM分析提示词
fn generate_llm_prompt(combo: &SpreadCombo, scene: MarketScene) -> String {
    format!(
        r#"作为期权交易专家，请分析以下价差组合，并给出详细的评价和操作建议。

## 组合信息
- 品种: {}
- 月份: {}
- 方向: {}
- 市场场景: {} ({})

## 买入腿
- 合约: {}
- 行权价: {:.0}
- 价格: {:.2}
- IV: {:.2}%
- Delta: {:.3}
- Vega: {:.4}
- 成交量: {:.0}

## 卖出腿
- 合约: {}
- 行权价: {:.0}
- 价格: {:.2}
- IV: {:.2}%
- Delta: {:.3}
- Vega: {:.4}
- 成交量: {:.0}

## 组合指标
- 净成本: {:.2} 点 (¥{:.0})
- 宽度: {:.0} 点 (¥{:.0})
- 最大利润: {:.2} 点 (¥{:.0})
- 盈亏比: {}
- 合约乘数: {}

## 公式判定结果
{}

## Super Level 1 状态
- 是否达到AAA级: {}
- 说明: {}

请从以下方面进行分析：

1. **组合结构评价** (2-3句话)
   - 该价差组合的结构是否合理？
   - 成本效率如何？盈亏比是否有吸引力？

2. **市场适应性** (2-3句话)
   - 在当前"{}"场景下，这个组合是否合适？
   - 需要什么样的市场走势才能盈利？

3. **风险点识别** (2-3句话)
   - 主要风险在哪里？(方向风险、波动率风险、时间衰减)
   - 流动性是否充足？

4. **操作建议** (3-4句话)
   - 是否建议执行这个组合？为什么？
   - 如果执行，建议的仓位大小是多少？
   - 止盈和止损位应该设在哪里？
   - 需要注意哪些关键时间点或市场信号？

请用简洁、专业的语言，直接给出判断和建议，避免套话。"#,
        combo.product,
        combo.month,
        combo.direction.label(),
        scene.name_cn(),
        scene.description(),
        combo.buy_code,
        combo.buy_strike,
        combo.buy_price,
        combo.buy_iv * 100.0,
        combo.buy_delta,
        combo.buy_vega,
        combo.buy_vol,
        combo.sell_code,
        combo.sell_strike,
        combo.sell_price,
        combo.sell_iv * 100.0,
        combo.sell_delta,
        combo.sell_vega,
        combo.sell_vol,
        combo.net_cost,
        combo.net_cost_money,
        combo.width,
        combo.width_money,
        combo.max_profit,
        combo.max_profit_money,
        combo.risk_reward,
        combo.multiplier,
        combo.desc,
        if combo.is_super_level1 { "是 ✓" } else { "否 ✗" },
        combo.super_level1_desc,
        scene.name_cn(),
    )
}

/// 调用LLM进行分析
fn call_llm_analysis(prompt: &str) -> Result<String, String> {
    let client = llm::LlmClient::from_env();
    
    if !client.is_configured() {
        return Err("❌ LLM未配置: 请在.env文件中设置 VOLCENGINE_API_KEY".to_string());
    }

    eprintln!("🤖 正在调用LLM分析 (模型: {}) ...", client.model_name());

    let api_key = std::env::var("VOLCENGINE_API_KEY")
        .map_err(|_| "VOLCENGINE_API_KEY not set".to_string())?;

    let timeout = std::env::var("LLM_TIMEOUT")
        .ok()
        .and_then(|s| s.parse().ok())
        .unwrap_or(120);

    let http_client = reqwest::blocking::Client::builder()
        .timeout(std::time::Duration::from_secs(timeout))
        .build()
        .map_err(|e| format!("HTTP client error: {}", e))?;

    let body = serde_json::json!({
        "model": client.model_name(),
        "messages": [
            {"role": "system", "content": "你是专业的期权交易分析师，擅长评估价差组合的风险收益特征。"},
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.7
    });

    let resp = http_client
        .post("https://ark.cn-beijing.volces.com/api/v3/chat/completions")
        .header("Content-Type", "application/json")
        .header("Authorization", format!("Bearer {}", api_key))
        .json(&body)
        .send()
        .map_err(|e| format!("Request failed: {}", e))?;

    if !resp.status().is_success() {
        let status = resp.status();
        let text = resp.text().unwrap_or_default();
        return Err(format!("API error {}: {}", status, text));
    }

    let json: serde_json::Value = resp
        .json()
        .map_err(|e| format!("JSON parse error: {}", e))?;

    json.get("choices")
        .and_then(|c| c.as_array())
        .and_then(|arr| arr.first())
        .and_then(|c| c.get("message"))
        .and_then(|m| m.get("content"))
        .and_then(|c| c.as_str())
        .map(|s| s.to_string())
        .ok_or_else(|| "Unexpected API response format".to_string())
}

/// 生成HTML报告
fn generate_html_report(
    combo: &SpreadCombo,
    scene: MarketScene,
    llm_analysis: Option<&str>,
) -> String {
    let timestamp = chrono::Local::now().format("%Y-%m-%d %H:%M:%S").to_string();

    let llm_section = if let Some(analysis) = llm_analysis {
        format!(
            r#"
        <div class="llm-section">
            <h2>🤖 LLM 专业分析</h2>
            <div class="llm-content">{}</div>
        </div>"#,
            analysis.replace("\n", "<br>")
        )
    } else {
        String::new()
    };

    format!(
        r#"<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>手动价差分析报告</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 20px;
            color: #1f2937;
        }}
        .container {{
            max-width: 900px;
            margin: 0 auto;
            background: white;
            border-radius: 16px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            overflow: hidden;
        }}
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            text-align: center;
        }}
        .header h1 {{ font-size: 28px; margin-bottom: 8px; }}
        .header .subtitle {{ font-size: 16px; opacity: 0.9; }}
        
        .meta-info {{
            padding: 20px 30px;
            background: #f9fafb;
            border-bottom: 2px solid #e5e7eb;
        }}
        .meta-row {{
            display: flex;
            justify-content: space-between;
            margin-bottom: 10px;
        }}
        .meta-label {{ color: #6b7280; font-size: 14px; }}
        .meta-value {{ font-weight: 600; color: #1f2937; }}
        
        .content {{ padding: 30px; }}
        
        .section {{
            margin-bottom: 30px;
            padding: 20px;
            background: #f9fafb;
            border-radius: 12px;
            border-left: 4px solid #667eea;
        }}
        .section h2 {{
            color: #1f2937;
            margin-bottom: 15px;
            font-size: 20px;
        }}
        
        .legs {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
            margin-bottom: 20px;
        }}
        .leg {{
            padding: 15px;
            background: white;
            border-radius: 8px;
            border-left: 3px solid;
        }}
        .leg.buy {{ border-left-color: #10b981; }}
        .leg.sell {{ border-left-color: #ef4444; }}
        .leg h3 {{ margin-bottom: 12px; font-size: 16px; }}
        .leg .code {{
            font-family: monospace;
            font-size: 18px;
            font-weight: bold;
            color: #667eea;
            margin-bottom: 10px;
        }}
        .leg .detail {{
            display: flex;
            justify-content: space-between;
            margin-bottom: 6px;
            font-size: 14px;
        }}
        .leg .detail .label {{ color: #6b7280; }}
        .leg .detail .value {{ font-weight: 600; }}
        
        .metrics {{
            display: grid;
            grid-template-columns: repeat(2, 1fr);
            gap: 15px;
            margin-bottom: 20px;
        }}
        .metric {{
            padding: 12px;
            background: white;
            border-radius: 8px;
            text-align: center;
        }}
        .metric .label {{
            font-size: 12px;
            color: #6b7280;
            margin-bottom: 4px;
        }}
        .metric .value {{
            font-size: 20px;
            font-weight: bold;
            color: #1f2937;
        }}
        .metric.highlight .value {{ color: #667eea; }}
        
        .formulas {{
            background: white;
            padding: 15px;
            border-radius: 8px;
        }}
        .formula-item {{
            padding: 12px;
            margin-bottom: 10px;
            background: #f9fafb;
            border-radius: 6px;
            border-left: 3px solid #3b82f6;
        }}
        .formula-item:last-child {{ margin-bottom: 0; }}
        .formula-item .name {{
            font-weight: bold;
            color: #1f2937;
            margin-bottom: 4px;
        }}
        .formula-item .result {{
            font-size: 14px;
            color: #6b7280;
        }}
        
        .super-badge {{
            display: inline-block;
            padding: 8px 16px;
            background: linear-gradient(135deg, #ffd700 0%, #ffed4e 100%);
            color: #000;
            font-weight: bold;
            border-radius: 8px;
            margin-top: 10px;
            box-shadow: 0 2px 4px rgba(255, 215, 0, 0.3);
        }}
        .super-badge.fail {{
            background: #e5e7eb;
            color: #6b7280;
        }}
        
        .llm-section {{
            margin-top: 30px;
            padding: 25px;
            background: #fff;
            border-radius: 12px;
            border: 2px solid #667eea;
        }}
        .llm-section h2 {{
            color: #667eea;
            margin-bottom: 15px;
        }}
        .llm-content {{
            line-height: 1.8;
            color: #374151;
        }}
        
        .footer {{
            text-align: center;
            padding: 20px;
            color: #6b7280;
            font-size: 14px;
            border-top: 1px solid #e5e7eb;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📊 手动价差分析报告</h1>
            <div class="subtitle">{} · 市场场景: {}</div>
        </div>
        
        <div class="meta-info">
            <div class="meta-row">
                <span class="meta-label">分析时间</span>
                <span class="meta-value">{}</span>
            </div>
            <div class="meta-row">
                <span class="meta-label">品种</span>
                <span class="meta-value">{}</span>
            </div>
            <div class="meta-row">
                <span class="meta-label">方向</span>
                <span class="meta-value">{} {}</span>
            </div>
            <div class="meta-row">
                <span class="meta-label">月份</span>
                <span class="meta-value">{}</span>
            </div>
        </div>
        
        <div class="content">
            <div class="section">
                <h2>📋 组合详情</h2>
                <div class="legs">
                    <div class="leg buy">
                        <h3>📥 买入腿</h3>
                        <div class="code">{}</div>
                        <div class="detail">
                            <span class="label">行权价</span>
                            <span class="value">{:.0}</span>
                        </div>
                        <div class="detail">
                            <span class="label">价格</span>
                            <span class="value">{:.2}</span>
                        </div>
                        <div class="detail">
                            <span class="label">IV</span>
                            <span class="value">{:.2}%</span>
                        </div>
                        <div class="detail">
                            <span class="label">Delta</span>
                            <span class="value">{:.3}</span>
                        </div>
                        <div class="detail">
                            <span class="label">成交量</span>
                            <span class="value">{:.0}</span>
                        </div>
                    </div>
                    <div class="leg sell">
                        <h3>📤 卖出腿</h3>
                        <div class="code">{}</div>
                        <div class="detail">
                            <span class="label">行权价</span>
                            <span class="value">{:.0}</span>
                        </div>
                        <div class="detail">
                            <span class="label">价格</span>
                            <span class="value">{:.2}</span>
                        </div>
                        <div class="detail">
                            <span class="label">IV</span>
                            <span class="value">{:.2}%</span>
                        </div>
                        <div class="detail">
                            <span class="label">Delta</span>
                            <span class="value">{:.3}</span>
                        </div>
                        <div class="detail">
                            <span class="label">成交量</span>
                            <span class="value">{:.0}</span>
                        </div>
                    </div>
                </div>
                
                <div class="metrics">
                    <div class="metric">
                        <div class="label">净成本</div>
                        <div class="value">{:.2} 点</div>
                        <div class="label" style="margin-top: 4px;">¥{:.0}</div>
                    </div>
                    <div class="metric">
                        <div class="label">最大利润</div>
                        <div class="value" style="color: #10b981;">{:.2} 点</div>
                        <div class="label" style="margin-top: 4px;">¥{:.0}</div>
                    </div>
                    <div class="metric highlight">
                        <div class="label">盈亏比</div>
                        <div class="value">{}</div>
                    </div>
                    <div class="metric">
                        <div class="label">宽度</div>
                        <div class="value">{:.0} 点</div>
                        <div class="label" style="margin-top: 4px;">¥{:.0}</div>
                    </div>
                </div>
            </div>
            
            <div class="section">
                <h2>📐 三公式判定结果</h2>
                <div class="formulas">
                    <div class="formula-item">
                        <div class="name">🎯 成本宽度比 (Cost-Width Ratio)</div>
                        <div class="result">{}</div>
                    </div>
                    <div class="formula-item">
                        <div class="name">⚖️ IV偏度套利 (IV Skew Arbitrage)</div>
                        <div class="result">{}</div>
                    </div>
                    <div class="formula-item">
                        <div class="name">📊 Delta胜率搭配 (Delta Combo)</div>
                        <div class="result">{}</div>
                    </div>
                </div>
                <div class="super-badge{}">
                    {} Super Level 1 (AAA级): {}
                </div>
            </div>
            
            {}
        </div>
        
        <div class="footer">
            Generated by Manual Spread Analyzer · Powered by Rust
        </div>
    </div>
</body>
</html>"#,
        combo.direction.label(),
        scene.name_cn(),
        timestamp,
        combo.product,
        combo.direction.icon(),
        combo.direction.label(),
        combo.month,
        combo.buy_code,
        combo.buy_strike,
        combo.buy_price,
        combo.buy_iv * 100.0,
        combo.buy_delta,
        combo.buy_vol,
        combo.sell_code,
        combo.sell_strike,
        combo.sell_price,
        combo.sell_iv * 100.0,
        combo.sell_delta,
        combo.sell_vol,
        combo.net_cost,
        combo.net_cost_money,
        combo.max_profit,
        combo.max_profit_money,
        combo.risk_reward,
        combo.width,
        combo.width_money,
        combo.desc.split(" | ").nth(0).unwrap_or(""),
        combo.desc.split(" | ").nth(1).unwrap_or(""),
        combo.desc.split(" | ").nth(2).unwrap_or(""),
        if combo.is_super_level1 { "" } else { " fail" },
        if combo.is_super_level1 { "🏆" } else { "❌" },
        combo.super_level1_desc,
        llm_section,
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
    let scene = parse_scene(&cli.scene);

    eprintln!("🚀 手动价差分析工具");
    eprintln!("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━");
    eprintln!("买入合约: {}", cli.buy);
    eprintln!("卖出合约: {}", cli.sell);
    eprintln!("市场场景: {} ({})", scene.name_cn(), scene.description());
    eprintln!();

    // 从买入合约推断品种（如果用户未指定）
    let product_name = if let Some(ref p) = cli.product {
        p.clone()
    } else {
        // 从合约代码中提取品种前缀
        let prefix: String = cli.buy.chars().take_while(|c| c.is_alphabetic()).collect();
        eprintln!("ℹ️ 自动推断品种代码: {}", prefix);
        prefix
    };

    // 获取API配置
    let api_cfg = match api_config::get_api_config(&product_name) {
        Some(cfg) => cfg,
        None => {
            eprintln!("❌ 未知品种: {}", product_name);
            eprintln!("可用品种: {}", api_config::list_products().join(", "));
            std::process::exit(1);
        }
    };

    eprintln!("📍 品种: {} ({})", api_cfg.product_name, api_cfg.exchange);
    eprintln!();

    // 获取两个合约数据
    let buy_opt = match fetch_option(&cli.buy, &api_cfg) {
        Ok(opt) => {
            eprintln!("✅ 买入腿: {} @ {:.2}, 行权价 {:.0}, Delta {:.3}",
                opt.code, opt.price, opt.strike, opt.delta);
            opt
        }
        Err(e) => {
            eprintln!("{}", e);
            std::process::exit(1);
        }
    };

    let sell_opt = match fetch_option(&cli.sell, &api_cfg) {
        Ok(opt) => {
            eprintln!("✅ 卖出腿: {} @ {:.2}, 行权价 {:.0}, Delta {:.3}",
                opt.code, opt.price, opt.strike, opt.delta);
            opt
        }
        Err(e) => {
            eprintln!("{}", e);
            std::process::exit(1);
        }
    };

    eprintln!();

    // 确定价差方向
    let direction = match determine_direction(&buy_opt, &sell_opt) {
        Ok(dir) => {
            eprintln!("✅ 价差方向: {}", dir.label());
            dir
        }
        Err(e) => {
            eprintln!("{}", e);
            std::process::exit(1);
        }
    };

    eprintln!();
    eprintln!("🔍 应用三公式判定...");

    // 分析组合
    let combo = analyze_spread(
        &buy_opt,
        &sell_opt,
        direction,
        api_cfg.multiplier,
        &api_cfg.product_name,
        scene,
    );

    eprintln!();
    eprintln!("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━");
    eprintln!("📊 分析结果");
    eprintln!("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━");
    eprintln!("{}", combo.desc);
    eprintln!();
    eprintln!("净成本: {:.2} 点 (¥{:.0})", combo.net_cost, combo.net_cost_money);
    eprintln!("最大利润: {:.2} 点 (¥{:.0})", combo.max_profit, combo.max_profit_money);
    eprintln!("盈亏比: {}", combo.risk_reward);
    eprintln!();
    
    if combo.is_super_level1 {
        eprintln!("🏆 Super Level 1 (AAA级): {}", combo.super_level1_desc);
    } else {
        eprintln!("⚠️  未达到 Super Level 1 标准");
        eprintln!("   {}", combo.super_level1_desc);
    }
    eprintln!();

    // LLM分析
    let llm_analysis = if cli.llm {
        let prompt = generate_llm_prompt(&combo, scene);
        match call_llm_analysis(&prompt) {
            Ok(analysis) => {
                eprintln!("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━");
                eprintln!("🤖 LLM专业分析");
                eprintln!("━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━");
                eprintln!("{}", analysis);
                eprintln!();
                Some(analysis)
            }
            Err(e) => {
                eprintln!("⚠️  LLM分析失败: {}", e);
                None
            }
        }
    } else {
        None
    };

    // 生成HTML报告
    let html = generate_html_report(&combo, scene, llm_analysis.as_deref());
    let output_path = PathBuf::from("result").join(format!("{}.html", cli.output));

    std::fs::create_dir_all("result").unwrap_or_else(|e| {
        eprintln!("❌ 无法创建result目录: {}", e);
        std::process::exit(1);
    });

    std::fs::write(&output_path, html).unwrap_or_else(|e| {
        eprintln!("❌ 写入报告失败: {}", e);
        std::process::exit(1);
    });

    eprintln!("✅ 报告已生成: {}", output_path.display());
}
