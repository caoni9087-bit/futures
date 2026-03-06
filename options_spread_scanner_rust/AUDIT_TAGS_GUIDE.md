# Super Level 1 Audit Tags Guide

## Overview

Super Level 1 Iron Condors now display three audit tags in the HTML report to help identify potential risks. Each tag has a hover tooltip with detailed information.

---

## The Three Audit Tags

### 1. Delta 负相关审计 (Delta Correlation Audit)

**Purpose:** Verify that the Iron Condor maintains delta neutrality.

**Pass Criteria:** `|Net Delta| ≤ 0.05`

**Color:**
- **Grey** (pass): Net Delta is within acceptable range (≤0.05)
- **Red** (fail): Net Delta is too far from 0 (>0.05), indicating directional bias

**Tooltip Content:**
```
净Delta应接近0以保持中性，当前净Delta为{value}。
✓ 通过 (if pass)
✗ 未通过：净Delta偏离0过多，存在方向性风险 (if fail)
```

**Why It Matters:**
Iron Condors are designed to be delta-neutral strategies. If net delta is too far from 0, the position has directional exposure and may not perform as expected in a range-bound market.

---

### 2. 流动性磨损审计 (Liquidity Erosion Audit)

**Purpose:** Identify positions with poor liquidity that may suffer from slippage.

**Pass Criteria:** All legs have volume ≥ 50

**Color:**
- **Grey** (pass): All legs have sufficient volume (≥50)
- **Red** (fail): At least one leg has low volume (<50)

**Tooltip Content:**
```
最小成交量: {min_volume}。流动性不足会导致滑点损失。
✓ 通过 (if pass)
✗ 未通过：存在流动性不足的腿，实际成交可能有较大滑点 (if fail)
```

**Why It Matters:**
Low volume options can have wide bid-ask spreads and poor execution prices. Even if the theoretical profit looks good, actual execution may result in significant slippage, reducing or eliminating the edge.

---

### 3. 事件审计 (Event Audit)

**Purpose:** Remind traders to manually check for upcoming events that could impact the position.

**Pass Criteria:** N/A (always grey, no computation)

**Color:**
- **Grey** (always): This is a manual checklist item

**Tooltip Content:**
```
需手动检查近期重大事件（财报、政策、交割日等）。
重大事件可能导致IV和价格剧烈波动，影响策略表现。
```

**Why It Matters:**
Iron Condors are sensitive to volatility spikes and large price moves. Major events like:
- Earnings announcements
- Policy changes
- Contract expiration/rollover dates
- Economic data releases

...can cause IV expansion and price gaps that violate the profit zone, leading to losses.

---

## HTML Implementation

### CSS Classes

```css
.audit-tag {
    display: inline-block;
    padding: 4px 10px;
    margin: 5px 5px 5px 0;
    border-radius: 4px;
    font-size: 12px;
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
    width: 280px;
    background-color: #333;
    color: #fff;
    text-align: left;
    border-radius: 6px;
    padding: 10px;
    position: absolute;
    z-index: 1;
    bottom: 125%;
    left: 50%;
    margin-left: -140px;
    opacity: 0;
    transition: opacity 0.3s;
    font-size: 12px;
    font-weight: normal;
    line-height: 1.4;
}

.audit-tag:hover .tooltip {
    visibility: visible;
    opacity: 1;
}
```

### HTML Structure

```html
<div style="margin-top: 15px; padding-top: 10px; border-top: 1px solid #e0e0e0;">
    <h5 style="margin: 0 0 8px 0; color: #666; font-size: 13px;">审计标签</h5>

    <span class="audit-tag pass">
        Delta 负相关审计
        <span class="tooltip">净Delta应接近0以保持中性，当前净Delta为0.023。✓ 通过</span>
    </span>

    <span class="audit-tag fail">
        流动性磨损审计
        <span class="tooltip">最小成交量: 35。流动性不足会导致滑点损失。✗ 未通过：存在流动性不足的腿，实际成交可能有较大滑点</span>
    </span>

    <span class="audit-tag pass">
        事件审计
        <span class="tooltip">需手动检查近期重大事件（财报、政策、交割日等）。重大事件可能导致IV和价格剧烈波动，影响策略表现。</span>
    </span>
</div>
```

---

## Usage Example

When scanning for Super Level 1 Iron Condors:

```bash
./target/release/iron_condor_scanner --super-only \
  --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0 \
  --level 4 --top 0
```

Open the generated HTML report (`result/iron_condor_report.html`) and:

1. Look for purple-bordered cards (Super Level 1)
2. Scroll to the "审计标签" section
3. Hover over each tag to see detailed information
4. **Red tags** indicate potential issues that need attention
5. **Grey tags** are either passing or require manual verification

---

## Risk Management Workflow

### Before Entering a Super Level 1 Position:

1. **Check Delta Audit**
   - If red: Position has directional bias, may not be suitable for range-bound strategy
   - Consider adjusting wing sizes to achieve better delta neutrality

2. **Check Liquidity Audit**
   - If red: Expect slippage on entry and exit
   - Consider using limit orders and being patient
   - Factor in 1-2% slippage when calculating expected profit

3. **Check Event Audit** (always manual)
   - Review economic calendar for the underlying
   - Check for upcoming earnings, policy meetings, or contract rollovers
   - Avoid entering positions 1-2 weeks before major events

### During Position Management:

- Monitor net delta daily (should stay near 0)
- Watch for volume changes (liquidity can dry up near expiration)
- Exit immediately if a major event is announced

---

## Technical Details

### Delta Audit Calculation

```rust
let delta_audit_pass = condor.net_delta.abs() <= 0.05;
let delta_audit_class = if delta_audit_pass { "pass" } else { "fail" };
```

### Liquidity Audit Calculation

```rust
let min_vol = condor.buy_call_vol.min(condor.sell_call_vol)
    .min(condor.sell_put_vol)
    .min(condor.buy_put_vol);
let liquidity_audit_pass = min_vol >= 50.0;
let liquidity_audit_class = if liquidity_audit_pass { "pass" } else { "fail" };
```

### Event Audit

```rust
let event_audit_class = "pass"; // Always grey
```

---

## Summary

The three audit tags provide a quick visual check for:
1. **Delta neutrality** - Is the position truly neutral?
2. **Liquidity risk** - Will I get filled at good prices?
3. **Event risk** - Are there upcoming catalysts I should avoid?

**Remember:** Super Level 1 strategies have 45%+ credit ratios but require strict risk management. The audit tags help identify potential issues before they become losses.

---

**Implementation Complete! 🎉**

All three audit tags are now displayed in the HTML report for Super Level 1 Iron Condors, with color-coded pass/fail indicators and detailed hover tooltips.
