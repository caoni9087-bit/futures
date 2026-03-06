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

        /* Super Level 1 Audit Tags */
        .super-level1-badge {{
            display: inline-block;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 6px 14px;
            border-radius: 6px;
            font-size: 13px;
            font-weight: bold;
            margin-left: 10px;
            box-shadow: 0 2px 4px rgba(102, 126, 234, 0.3);
        }}
        .audit-tags-section {{
            margin-top: 15px;
            padding: 15px;
            background: linear-gradient(to right, #f8f5ff 0%, #fff 100%);
            border-radius: 8px;
            border-left: 3px solid #9b59b6;
        }}
        .audit-phase {{
            margin-bottom: 12px;
        }}
        .audit-phase-title {{
            font-size: 13px;
            font-weight: bold;
            color: #666;
            margin-bottom: 6px;
        }}
        .audit-tag {{
            display: inline-block;
            padding: 4px 10px;
            margin: 3px 3px 3px 0;
            border-radius: 4px;
            font-size: 11px;
            font-weight: bold;
            cursor: help;
            position: relative;
        }}
        .audit-tag.pass {{
            background: #e0e0e0;
            color: #666;
        }}
        .audit-tag.fail {{
            background: #ef5350;
            color: white;
        }}
        .audit-tag .tooltip {{
            visibility: hidden;
            width: 320px;
            background-color: #333;
            color: #fff;
            text-align: left;
            border-radius: 6px;
            padding: 12px;
            position: absolute;
            z-index: 1000;
            bottom: 125%;
            left: 50%;
            margin-left: -160px;
            opacity: 0;
            transition: opacity 0.3s;
            font-size: 12px;
            font-weight: normal;
            line-height: 1.5;
            box-shadow: 0 4px 12px rgba(0,0,0,0.3);
        }}
        .audit-tag .tooltip::after {{
            content: "";
            position: absolute;
            top: 100%;
            left: 50%;
            margin-left: -5px;
            border-width: 5px;
            border-style: solid;
            border-color: #333 transparent transparent transparent;
        }}
        .audit-tag:hover .tooltip {{
            visibility: visible;
            opacity: 1;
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
    let mut card_html = format!(
        r#"
                <div class="combo-card">
                    <div class="combo-header">
                        <span class="direction">{} {}</span>
                        <span class="month">月份: {}</span>
                        {}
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
                    </div>"#,
        combo.direction.icon(),
        combo.direction.label(),
        combo.month,
        if combo.is_super_level1 { r#"<span class="super-level1-badge">🏆 Super Level 1 (AAA级)</span>"# } else { "" },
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
        combo.desc,
    );

    // Add audit tags section for Super Level 1 combos
    if combo.is_super_level1 {
        card_html.push_str(&generate_audit_tags_html(combo));
    }

    card_html.push_str(r#"
                </div>
"#);
    card_html
}

fn generate_audit_tags_html(combo: &SpreadCombo) -> String {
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
    let slippage_estimate = (combo.buy_price * 0.01 + combo.sell_price * 0.01); // 1% bid-ask estimate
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
                        <div style="font-size: 12px; font-weight: bold; color: #9b59b6; margin-bottom: 10px;">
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
