# Vertical Spread Super Level 1 Audit Tags Guide

## Overview

Vertical Spread Super Level 1 (AAA级) combos now display 14 audit tags organized into 4 phases in the HTML report. Each tag has a hover tooltip with detailed information.

---

## The 14 Audit Rules

### Phase 1: 趋势确认 (Trend Context) - 3 Rules (All Grey)

These are display-only items that require manual verification:

| # | Tag Name | Color | Tooltip |
|---|----------|-------|---------|
| 1 | 均线排列审计 | Grey | 需手动确认：标的价格是否站上（看涨）或跌破（看跌）20日及60日均线。 |
| 2 | 动能放量审计 | Grey | 需手动确认：最近3个交易日的成交量是否配合趋势方向放大。 |
| 3 | 波动率环境审计 | Grey | 需手动确认：IV Rank < 50% 为低波环境，适合做多波动率（买入价差）。 |

---

### Phase 2: 组合构建 (Math Metrics) - 4 Rules (Red if Pass)

These rules check mathematical criteria for Super Level 1:

| # | Tag Name | Pass Criteria | Color Logic |
|---|----------|---------------|-------------|
| 4 | 性价比审计 | Bull: ≤25%, Bear: ≤30% | Red if pass, Grey if fail |
| 5 | 胜率平衡审计 | Net Delta: 0.15 ~ 0.25 | Red if pass, Grey if fail |
| 6 | 质量门槛审计 | Buy Delta: 0.35 ~ 0.50 | Red if pass, Grey if fail |
| 7 | 偏度套利审计 | IV Skew > 3% | Red if pass, Grey if fail |

**Calculation Details:**

```rust
// 4. Cost-Width Ratio
let cost_width_ratio = net_cost / width;
let pass = if is_bull { ratio <= 0.25 } else { ratio <= 0.30 };

// 5. Net Delta
let net_delta = |buy_delta| - |sell_delta|;
let pass = net_delta >= 0.15 && net_delta <= 0.25;

// 6. Buy Leg Delta
let pass = |buy_delta| >= 0.35 && |buy_delta| <= 0.50;

// 7. IV Skew
let iv_skew = sell_iv - buy_iv;
let pass = iv_skew > 0.03;
```

---

### Phase 3: 执行质量 (Execution Quality) - 3 Rules (Red if Pass)

These rules check execution and liquidity quality:

| # | Tag Name | Pass Criteria | Color Logic |
|---|----------|---------------|-------------|
| 8 | 流动性磨损审计 | Slippage < 10% of cost | Red if pass, Grey if fail |
| 9 | 持仓深度审计 | Both legs volume > 500 | Red if pass, Grey if fail |
| 10 | 时间衰减审计 | DTE: 20 ~ 45 days | Grey (manual check) |

**Calculation Details:**

```rust
// 8. Slippage Estimate
let slippage = buy_price * 0.01 + sell_price * 0.01; // 1% bid-ask
let slippage_ratio = slippage / net_cost;
let pass = slippage_ratio < 0.10;

// 9. Open Interest / Volume
let pass = buy_vol > 500.0 && sell_vol > 500.0;

// 10. DTE - always grey (no data available)
```

---

### Phase 4: 管理与特别通行证 (Management & Insights) - 4 Rules (All Grey)

These are reminder/insight items, always displayed in grey:

| # | Tag Name | Purpose | Tooltip |
|---|----------|---------|---------|
| 11 | 止盈止损设定 | Exit rules | 收益 50%-75% 止盈；价格破买入行权价或亏损 50% 成本时止损。 |
| 12 | 时间止损预警 | Time-based exit | 持仓 10 个交易日无突破强制离场，防止 Theta 吞噬。 |
| 13 | 牛市偏度提示 | Bull market insight | 寻找"隐性右偏"：市场大涨时虚值 Call 的 IV 常被推高。若 Sell Leg IV 显著高于 Buy Leg，即为"白嫖"情绪溢价，可适当放宽其他要求。 |
| 14 | 熊市膨胀提示 | Bear market insight | 警惕"IV 膨胀"：大跌时 Put 极贵，Cost-Width Ratio 允许放宽至 30%。不要死守 25% 门槛，因为 Delta 端的快速收益将覆盖额外成本。 |

---

## Color Logic Summary

| Color | Meaning | When to Use |
|-------|---------|-------------|
| **Red** | Rule is met / Criteria passed | Phase 2 & 3: When the combo meets Super Level 1 criteria |
| **Grey** | Rule not met / Manual check | Phase 1 & 4: Display only, or when criteria not met |

**Important:** Red means "good" in this context - it indicates the combo meets the strict Super Level 1 criteria.

---

## HTML Implementation

### CSS Classes

```css
.audit-tags-section {
    margin-top: 12px;
    padding: 12px;
    background: linear-gradient(to right, #f8f5ff 0%, #fff 100%);
    border-radius: 8px;
    border-left: 3px solid #9b59b6;
}

.audit-phase {
    margin-bottom: 10px;
}

.audit-phase-title {
    font-size: 12px;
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

.audit-tag .tooltip {
    visibility: hidden;
    width: 300px;
    background-color: #333;
    color: #fff;
    text-align: left;
    border-radius: 6px;
    padding: 10px;
    position: absolute;
    z-index: 1000;
    bottom: 125%;
    left: 50%;
    margin-left: -150px;
    opacity: 0;
    transition: opacity 0.3s;
    font-size: 11px;
    font-weight: normal;
    line-height: 1.4;
    box-shadow: 0 4px 12px rgba(0,0,0,0.3);
}

.audit-tag:hover .tooltip {
    visibility: visible;
    opacity: 1;
}
```

### HTML Structure

```html
<div class="audit-tags-section">
    <div style="font-size: 11px; font-weight: bold; color: #9b59b6; margin-bottom: 8px;">
        🔍 Super Level 1 审计标签
    </div>

    <!-- Phase 1: Trend Context -->
    <div class="audit-phase">
        <div class="audit-phase-title">Phase 1: 趋势确认 (展示项)</div>
        <span class="audit-tag pass">
            均线排列审计
            <span class="tooltip">需手动确认：标的价格是否站上（看涨）或跌破（看跌）20日及60日均线。</span>
        </span>
        <!-- ... more tags ... -->
    </div>

    <!-- Phase 2: Math Metrics -->
    <div class="audit-phase">
        <div class="audit-phase-title">Phase 2: 组合构建 (数学指标)</div>
        <span class="audit-tag fail">
            性价比审计
            <span class="tooltip">性价比审计: 成本宽度比 22.5%。看涨 要求 ≤25%。✓ 符合 Super Level 1 标准</span>
        </span>
        <!-- ... more tags ... -->
    </div>

    <!-- Phase 3: Execution Quality -->
    <div class="audit-phase">
        <div class="audit-phase-title">Phase 3: 执行质量</div>
        <!-- ... tags ... -->
    </div>

    <!-- Phase 4: Management & Insights -->
    <div class="audit-phase">
        <div class="audit-phase-title">Phase 4: 管理与特别通行证 (提示项)</div>
        <!-- ... tags ... -->
    </div>
</div>
```

---

## Usage Example

### Finding Super Level 1 Combos

```bash
# Scan for Super Level 1 only
./target/release/spread-scanner --symbol 沪深300 --super-only

# Scan with relaxed filters to find more Super Level 1
./target/release/spread-scanner --symbol 沪深300 --super-only \
  --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0 \
  --level 4 --top 0

# Scan all products for Super Level 1
./target/release/spread-scanner --super-only \
  --min-vol 50 --min-delta 0.03 --min-rr 2.0 --min-profit 1000
```

### Viewing Audit Tags

1. Open the generated HTML report: `result/scan_report.html`
2. Look for combos with the "💎 AAA" badge
3. Scroll to the "🔍 Super Level 1 审计标签" section
4. Hover over each tag to see detailed information
5. **Red tags** indicate the combo meets that specific criterion
6. **Grey tags** are either display-only or the criterion is not met

---

## Risk Management Workflow

### Before Entering a Super Level 1 Position:

**Phase 1 - Trend Confirmation:**
1. Check if price is above/below key moving averages
2. Verify volume is increasing in the trend direction
3. Check IV Rank (low IV favors buying spreads)

**Phase 2 - Math Metrics:**
1. **Red性价比审计**: Good cost-width ratio (≤25% bull, ≤30% bear)
2. **Red胜率平衡审计**: Balanced win probability (net delta 0.15-0.25)
3. **Red质量门槛审计**: Near-ATM buy leg (delta 0.35-0.50)
4. **Red偏度套利审计**: Selling expensive IV (skew >3%)

**Phase 3 - Execution Quality:**
1. **Red流动性磨损审计**: Low slippage expected (<10% of cost)
2. **Red持仓深度审计**: Good liquidity (volume >500 both legs)
3. **Grey时间衰减审计**: Check DTE manually (20-45 days ideal)

**Phase 4 - Management:**
1. Set profit target: 50-75% of max profit
2. Set stop loss: Price breaks buy strike OR -50% of cost
3. Set time stop: Exit after 10 days if no progress
4. Consider market-specific insights (bull skew / bear IV expansion)

---

## Technical Details

### Code Location

- **scanner.rs**: `generate_audit_tags_html_scanner()` function (lines ~300-480)
- **output.rs**: `generate_audit_tags_html()` function (for single-product reports)

### Audit Tag Generation Logic

```rust
fn generate_audit_tags_html_scanner(combo: &SpreadCombo) -> String {
    let is_bull = matches!(combo.direction, SpreadDirection::BullCall);

    // Calculate metrics
    let cost_width_ratio = combo.net_cost / combo.width;
    let net_delta = combo.buy_delta.abs() - combo.sell_delta.abs();
    let iv_skew = combo.sell_iv - combo.buy_iv;

    // Determine pass/fail for each rule
    let cost_width_pass = if is_bull {
        cost_width_ratio <= 0.25
    } else {
        cost_width_ratio <= 0.30
    };

    // Red if pass (rule met), grey if fail
    let cost_width_class = if cost_width_pass { "fail" } else { "pass" };

    // Generate HTML with all 14 tags...
}
```

---

## Comparison: Iron Condor vs Vertical Spread Audit Tags

| Aspect | Iron Condor | Vertical Spread |
|--------|-------------|-----------------|
| **Total Tags** | 3 tags | 14 tags |
| **Phases** | 1 phase | 4 phases |
| **Focus** | Risk management | Complete workflow |
| **Red Tags** | Fail = bad | Pass = good |
| **Grey Tags** | Pass or manual | Display or fail |

**Key Difference:**
- Iron Condor tags focus on risk (red = problem)
- Vertical Spread tags focus on quality (red = meets criteria)

---

## Summary

The 14 audit tags provide a comprehensive checklist for evaluating Super Level 1 vertical spreads:

- **Phase 1 (3 tags)**: Manual trend confirmation
- **Phase 2 (4 tags)**: Mathematical quality checks
- **Phase 3 (3 tags)**: Execution quality checks
- **Phase 4 (4 tags)**: Management reminders and market insights

**Remember:** Red tags in Phase 2 & 3 are GOOD - they indicate the combo meets Super Level 1 criteria. Grey tags are either display-only (Phase 1 & 4) or indicate the criterion is not met.

---

**Implementation Complete! 🎉**

All 14 audit tags are now displayed in the HTML report for Super Level 1 Vertical Spreads, with color-coded pass/fail indicators and detailed hover tooltips organized into 4 phases.
