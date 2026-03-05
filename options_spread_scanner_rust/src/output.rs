use crate::types::*;
use std::collections::HashMap;

pub fn generate_html_report(
    product_name: &str,
    exchange: &str,
    months: &[String],
    results: &HashMap<String, LevelResults>,
    max_level: u8,
    total_options: usize,
    llm_analysis: Option<&str>,
) -> String {
    let timestamp = chrono::Local::now().format("%Y-%m-%d %H:%M:%S").to_string();

    let formulas_html = generate_formulas_html(results, max_level);
    let llm_html = llm_analysis.map(generate_llm_html).unwrap_or_default();

    format!(
        r#"<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{product_name} 期权价差扫描报告</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 20px;
            color: #1f2937;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            border-radius: 16px;
            box-shadow: 0 20px 60px rgba(0,0,0,0.3);
            overflow: hidden;
        }}
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 40px;
            text-align: center;
        }}
        .header h1 {{ font-size: 32px; margin-bottom: 10px; }}
        .meta-info {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
            gap: 20px;
            padding: 25px 40px;
            background: #f9fafb;
            border-bottom: 1px solid #e5e7eb;
        }}
        .meta-label {{ font-size: 12px; color: #6b7280; text-transform: uppercase; }}
        .meta-value {{ font-size: 16px; font-weight: 600; margin-top: 4px; }}
        .content {{ padding: 40px; }}

        .formula-section {{ margin-bottom: 50px; }}
        .formula-header {{ margin-bottom: 25px; padding-bottom: 15px; border-bottom: 2px solid #e5e7eb; }}
        .formula-header h2 {{ color: #1f2937; margin-bottom: 8px; }}
        .formula-header p {{ color: #6b7280; font-size: 14px; }}

        .level-section {{ margin-bottom: 30px; }}
        .level-header {{
            display: flex;
            align-items: center;
            gap: 15px;
            padding: 12px 20px;
            background: #f9fafb;
            border-left: 4px solid;
            margin-bottom: 15px;
        }}
        .level-name {{ font-weight: 700; font-size: 16px; }}
        .level-desc {{ color: #6b7280; font-size: 14px; flex: 1; }}
        .level-count {{ background: #e5e7eb; padding: 4px 12px; border-radius: 12px; font-size: 12px; }}

        .combo-card {{
            background: white;
            border: 1px solid #e5e7eb;
            border-radius: 8px;
            margin-bottom: 15px;
            overflow: hidden;
        }}
        .combo-header {{
            display: flex;
            justify-content: space-between;
            padding: 12px 15px;
            background: #f9fafb;
            border-bottom: 1px solid #e5e7eb;
            font-weight: 600;
        }}
        .combo-body {{
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 15px;
            padding: 15px;
        }}
        .leg {{
            padding: 12px;
            background: #f9fafb;
            border-radius: 6px;
        }}
        .leg.buy {{ border-left: 3px solid #10b981; }}
        .leg.sell {{ border-left: 3px solid #ef4444; }}
        .leg-title {{ font-weight: 600; margin-bottom: 8px; font-size: 12px; color: #6b7280; }}
        .leg .code {{ font-family: monospace; font-weight: 700; margin-bottom: 8px; }}
        .leg .details {{ display: flex; flex-wrap: wrap; gap: 10px; font-size: 13px; }}
        .combo-footer {{
            display: flex;
            justify-content: space-around;
            padding: 12px;
            background: #f9fafb;
            border-top: 1px solid #e5e7eb;
            font-size: 14px;
        }}
        .profit {{ color: #10b981; }}
        .ratio {{ color: #3b82f6; }}

        .llm-section {{
            margin-top: 40px;
            padding: 30px;
            background: #f9fafb;
            border-radius: 12px;
            border: 1px solid #e5e7eb;
        }}
        .llm-section h2 {{ margin-bottom: 20px; }}
        .llm-content {{ line-height: 1.8; color: #374151; white-space: pre-wrap; }}

        .footer {{
            text-align: center;
            padding: 25px;
            color: #6b7280;
            font-size: 14px;
            border-top: 1px solid #e5e7eb;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>📊 {product_name} 期权价差扫描报告</h1>
        </div>
        <div class="meta-info">
            <div><div class="meta-label">交易所</div><div class="meta-value">{exchange}</div></div>
            <div><div class="meta-label">扫描月份</div><div class="meta-value">{months}</div></div>
            <div><div class="meta-label">等级门槛</div><div class="meta-value">Level {max_level}</div></div>
            <div><div class="meta-label">期权总数</div><div class="meta-value">{total_options}</div></div>
            <div><div class="meta-label">扫描时间</div><div class="meta-value">{timestamp}</div></div>
        </div>
        <div class="content">
            {formulas_html}
            {llm_html}
        </div>
        <div class="footer">Generated by Options Spread Scanner (Rust)</div>
    </div>
</body>
</html>"#,
        product_name = product_name,
        exchange = exchange,
        months = months.join(", "),
        max_level = max_level,
        total_options = total_options,
        timestamp = timestamp,
        formulas_html = formulas_html,
        llm_html = llm_html,
    )
}

fn generate_formulas_html(results: &HashMap<String, LevelResults>, max_level: u8) -> String {
    let mut html = String::new();

    // Process in order: cost_width, iv_skew, delta
    let formula_order = ["cost_width", "iv_skew", "delta"];
    for formula_key in &formula_order {
        if let Some(levels) = results.get(*formula_key) {
            let formula = match *formula_key {
                "cost_width" => FormulaType::CostWidth,
                "iv_skew" => FormulaType::IvSkew,
                "delta" => FormulaType::Delta,
                _ => continue,
            };

            let _combo_count: usize = levels
                .iter()
                .filter(|(lvl, _)| **lvl <= max_level)
                .map(|(_, combos)| combos.len())
                .sum();

            html.push_str(&format!(
                r#"
        <div class="formula-section">
            <div class="formula-header">
                <h2>📐 {}</h2>
                <p>{}</p>
            </div>
"#,
                formula.name_cn(),
                formula.desc_cn()
            ));

            for level in 1..=max_level {
                if let Some(combos) = levels.get(&level) {
                    if combos.is_empty() {
                        continue;
                    }

                    let level_color = match level {
                        1 => "#10b981",
                        2 => "#3b82f6",
                        3 => "#f59e0b",
                        4 => "#6b7280",
                        _ => "#6b7280",
                    };

                    html.push_str(&format!(
                        r#"
            <div class="level-section">
                <div class="level-header" style="border-left-color: {}">
                    <span class="level-name">{}</span>
                    <span class="level-desc">{}</span>
                    <span class="level-count">{} 个</span>
                </div>
                <div class="combos">
"#,
                        level_color,
                        level_name(formula, level),
                        level_desc(formula, level),
                        combos.len()
                    ));

                    for combo in combos {
                        html.push_str(&generate_combo_card_html(combo));
                    }

                    html.push_str(
                        r#"
                </div>
            </div>
"#,
                    );
                }
            }

            html.push_str(
                r#"
        </div>
"#,
            );
        }
    }

    html
}

fn generate_combo_card_html(combo: &SpreadCombo) -> String {
    format!(
        r#"
                <div class="combo-card">
                    <div class="combo-header">
                        <span class="direction">{} {}</span>
                        <span class="month">月份: {}</span>
                    </div>
                    <div class="combo-body">
                        <div class="leg buy">
                            <div class="leg-title">买入腿</div>
                            <div class="code">{}</div>
                            <div class="details">
                                <span>行权价: {:.0}</span>
                                <span>价格: {:.2}</span>
                                <span>IV: {:.1}%</span>
                                <span>Delta: {:.3}</span>
                            </div>
                        </div>
                        <div class="leg sell">
                            <div class="leg-title">卖出腿</div>
                            <div class="code">{}</div>
                            <div class="details">
                                <span>行权价: {:.0}</span>
                                <span>价格: {:.2}</span>
                                <span>IV: {:.1}%</span>
                                <span>Delta: {:.3}</span>
                            </div>
                        </div>
                    </div>
                    <div class="combo-footer">
                        <span>净成本: <strong>{:.2}</strong></span>
                        <span>最大利润: <strong class="profit">{:.2}</strong></span>
                        <span>盈亏比: <strong class="ratio">{}</strong></span>
                        <span style="color: #667eea;">📊 {}</span>
                    </div>
                </div>
"#,
        combo.direction.icon(),
        combo.direction.label(),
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
        combo.max_profit,
        combo.risk_reward,
        combo.desc,  // Added formula description
    )
}

fn generate_llm_html(analysis: &str) -> String {
    // Simple markdown-like conversion: **text** → <strong>text</strong>
    let mut html_content = analysis.replace("**", "<strong>");
    // Close all strong tags (simple approach)
    let strong_count = html_content.matches("<strong>").count();
    if strong_count % 2 == 1 {
        html_content.push_str("</strong>");
    }
    // Replace every other <strong> with </strong>
    let mut result = String::new();
    let mut in_strong = false;
    for part in html_content.split("<strong>") {
        if in_strong {
            result.push_str("</strong>");
            result.push_str(part);
        } else {
            result.push_str(part);
            if !part.is_empty() || html_content.starts_with("<strong>") {
                result.push_str("<strong>");
            }
        }
        in_strong = !in_strong;
    }
    if result.ends_with("<strong>") {
        result.truncate(result.len() - 8);
    }

    format!(
        r#"
        <div class="llm-section">
            <h2>🤖 LLM 策略分析</h2>
            <div class="llm-content">{}</div>
        </div>
"#,
        result
    )
}
