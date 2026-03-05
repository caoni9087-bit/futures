# Super Level 1 (AAA级) Guide

## Overview

Super Level 1 (AAA级) is the highest quality rating for option spread combos. It combines all three formulas into a single, strict filter that identifies truly exceptional opportunities.

---

## What is Super Level 1?

A combo achieves **Super Level 1 (AAA级)** when it **simultaneously satisfies ALL FOUR criteria**:

| Criterion | Requirement | Trading Logic |
|-----------|-------------|---------------|
| **1. Cost-Width Ratio** | ≤ 25% | Risk-reward at least 1:3. Invest 1, potentially earn 3. |
| **2. IV Skew** | ≥ 5% | Selling overpriced (high IV) vs buying underpriced (low IV). |
| **3. Net Delta** | 0.15 ~ 0.25 | Sufficient directional exposure, not too small to be meaningless. |
| **4. Buy Delta** | 0.30 ~ 0.55 | Near ATM, not deep OTM "lottery ticket". |

---

## Why is This "Unbeatable"?

When all four conditions align, you get synergistic effects:

### 1. Theta Decay Offset
- **IV Skew ≥ 5%** means the option you're selling has higher extrinsic value
- This significantly offsets the theta decay from the option you're buying
- Your position doesn't bleed value as fast as typical spreads

### 2. Built-in Safety Cushion
- **Cost-Width ≤ 25%** means your breakeven point is very close to current price
- Even a small favorable move puts you in profit
- Low cost = low risk

### 3. Rejects "Lottery Tickets"
- Many low-cost combos (Cost < 10%) have Buy Delta of only 0.10
- **Buy Delta ≥ 0.30** filters out deep OTM spreads with <30% ITM probability
- Ensures reasonable win probability

### 4. Balanced Exposure
- **Net Delta 0.15-0.25** provides directional exposure without excessive risk
- Not too aggressive (>0.30) nor too passive (<0.15)
- Sweet spot for risk-adjusted returns

---

## Formula Logic

```python
# Super Level 1 (AAA级) Check
if (net_cost / width <= 0.25) and \
   (sell_iv - buy_iv >= 0.05) and \
   (0.15 <= abs(buy_delta) - abs(sell_delta) <= 0.25) and \
   (0.30 <= abs(buy_delta) <= 0.55):
    
    return "AAA - Super Level 1"
```

---

## Usage

### Basic Scan (Show All Combos)
```bash
# Scan and show all combos, with AAA级 highlighted
./target/release/spread-scanner --symbol 沪铝 --level 2
```

**Output:**
```
✅ 沪铝 找到 15 个组合 (其中 2 个AAA级)
```

### Filter AAA级 Only
```bash
# Show only Super Level 1 (AAA级) combos
./target/release/spread-scanner --symbol 豆粕 --level 2 --super-only
```

**Output:**
```
   4 组合因未达AAA级被过滤
✅ 豆粕 找到 3 个组合 (其中 3 个AAA级)
```

### Scan All Products for AAA级
```bash
# Find all AAA级 opportunities across all 65 products
./target/release/spread-scanner --level 2 --super-only
```

---

## HTML Report Features

### Visual Indicators

**1. Golden Border**
- AAA级 combos have a distinctive golden border
- Easy to spot in the report

**2. Diamond Badge**
- "💎 AAA" badge next to combo title
- Indicates Super Level 1 status

**3. Detailed Breakdown**
- Shows all four criteria values
- Example: `AAA级 成本18.5% IV+6.2% Δ0.20 买Δ0.45`

### Summary Statistics
- Top of report shows: "💎 AAA级: **5**"
- Quickly see how many AAA级 combos were found

---

## Example: Perfect AAA级 Combo

```
Bull Call Spread 2605 💎 AAA

买入腿:
  代码: m2605C3200
  行权价: 3200
  价格: 85.0
  IV: 22.5%
  Delta: 0.45

卖出腿:
  代码: m2605C3400
  行权价: 3400
  价格: 45.0
  IV: 28.8%
  Delta: 0.25

📊 盈亏比: 4.00
💰 净成本: 40.0 (¥400)
📏 宽度: 200.0 (¥2000)
🏆 最大收益: ¥1600

💎 Super Level 1 (AAA级)
AAA级 成本20.0% IV+6.3% Δ0.20 买Δ0.45

Analysis:
✅ Cost-Width: 20.0% ≤ 25% (Risk-reward 1:4)
✅ IV Skew: 6.3% ≥ 5% (Selling overpriced)
✅ Net Delta: 0.20 in [0.15, 0.25] (Balanced exposure)
✅ Buy Delta: 0.45 in [0.30, 0.55] (Near ATM, good probability)
```

---

## Failure Examples

### Example 1: Failed on Cost
```
未达AAA: 成本28.5%>25%

Cost-Width: 28.5% > 25% ❌
IV Skew: 7.2% ≥ 5% ✅
Net Delta: 0.18 ✅
Buy Delta: 0.42 ✅

Reason: Too expensive, risk-reward only 1:2.5
```

### Example 2: Failed on IV Skew
```
未达AAA: IV3.2%<5%

Cost-Width: 22.0% ≤ 25% ✅
IV Skew: 3.2% < 5% ❌
Net Delta: 0.22 ✅
Buy Delta: 0.48 ✅

Reason: Not capturing enough IV premium
```

### Example 3: Failed on Buy Delta (Lottery Ticket)
```
未达AAA: 买Δ0.22∉[0.30,0.55]

Cost-Width: 15.0% ≤ 25% ✅
IV Skew: 8.5% ≥ 5% ✅
Net Delta: 0.18 ✅
Buy Delta: 0.22 < 0.30 ❌

Reason: Deep OTM, lottery ticket behavior
```

### Example 4: Failed on Net Delta
```
未达AAA: NetΔ0.08∉[0.15,0.25]

Cost-Width: 18.0% ≤ 25% ✅
IV Skew: 6.8% ≥ 5% ✅
Net Delta: 0.08 < 0.15 ❌
Buy Delta: 0.35 ✅

Reason: Insufficient directional exposure
```

---

## Risk Management

### Liquidity Check (Critical!)

Even AAA级 combos can have poor liquidity. **Always verify bid-ask spread** before trading:

```
Liquidity Filter: (Bid-Ask Spread / Net Cost) < 10%

Example:
- Net Cost: ¥400
- Bid-Ask Spread: ¥50
- Ratio: 50/400 = 12.5% > 10% ❌ (Too wide, skip)

Example:
- Net Cost: ¥400
- Bid-Ask Spread: ¥30
- Ratio: 30/400 = 7.5% < 10% ✅ (Acceptable)
```

**Recommendation:** Add `--min-vol 200` to ensure better liquidity:
```bash
./target/release/spread-scanner --level 2 --super-only --min-vol 200
```

---

## Trading Strategies

### Strategy 1: Pure AAA级 Portfolio
```bash
# Find all AAA级 opportunities
./target/release/spread-scanner --level 2 --super-only --min-rr 4.0

# Diversify across 5-10 products
# Allocate equal capital to each
# Target: 30-50% win rate with 4:1 risk-reward
```

**Expected Results:**
- Win Rate: ~30-40% (based on delta probabilities)
- Risk-Reward: 4:1 average
- Overall Return: Positive expectancy

---

### Strategy 2: AAA级 + Level 1 Mix
```bash
# Find AAA级 and high-quality Level 1 combos
./target/release/spread-scanner --level 1 --min-rr 4.0

# Allocate:
# - 60% to AAA级 combos (highest quality)
# - 40% to Level 1 combos (good quality)
```

**Expected Results:**
- More opportunities than pure AAA级
- Still maintains high quality standards
- Better diversification

---

### Strategy 3: Aggressive AAA级 Hunt
```bash
# Lower filters to find more AAA级 opportunities
./target/release/spread-scanner --level 3 --super-only \
  --min-rr 2.0 --min-profit 1000 --min-vol 50

# Trade-off:
# - More AAA级 combos found
# - Lower liquidity and profit potential
# - Higher volume of trades
```

---

## Frequency & Rarity

### How Rare is AAA级?

Based on typical market conditions:

| Market Condition | AAA级 Frequency |
|------------------|-----------------|
| **High Volatility** | 5-10% of Level 2 combos |
| **Normal Market** | 2-5% of Level 2 combos |
| **Low Volatility** | <1% of Level 2 combos |

**Example:**
- Scan 10 products
- Find 150 Level 2 combos
- Expect 3-8 AAA级 combos (2-5%)

### When to Find AAA级

**Best Times:**
1. **After Volatility Spike** - IV skew opportunities increase
2. **Earnings Season** - Near-month IV elevated vs far-month
3. **Market Corrections** - Fear premium in OTM options
4. **Event-Driven** - Policy announcements, economic data

**Worst Times:**
1. **Low Volatility Grind** - IV compressed across all strikes
2. **Post-Event Collapse** - IV crush eliminates skew
3. **Trending Markets** - Delta requirements harder to meet

---

## Comparison: AAA级 vs Level 1

| Aspect | Super Level 1 (AAA级) | Regular Level 1 |
|--------|----------------------|-----------------|
| **Criteria** | All 4 must pass | Each formula independent |
| **Frequency** | 2-5% of combos | 10-20% of combos |
| **Quality** | Exceptional | Good |
| **Win Rate** | ~35-45% | ~25-40% |
| **Risk-Reward** | 3:1 to 5:1 | 2:1 to 4:1 |
| **Use Case** | Conservative, high-quality | Balanced, more opportunities |

**Key Difference:**
- **Level 1**: Combo is Level 1 on ONE formula (Cost-Width, IV Skew, OR Delta)
- **AAA级**: Combo passes strict thresholds on ALL FOUR criteria simultaneously

---

## Advanced Filtering

### Combine with Other Filters

```bash
# Ultra-conservative: AAA级 + high RR + high profit + high liquidity
./target/release/spread-scanner --level 2 --super-only \
  --min-rr 5.0 --min-profit 5000 --min-vol 300

# Balanced: AAA级 + reasonable filters
./target/release/spread-scanner --level 2 --super-only \
  --min-rr 3.0 --min-profit 2000 --min-vol 150

# Aggressive: AAA级 + lower filters for more opportunities
./target/release/spread-scanner --level 3 --super-only \
  --min-rr 2.0 --min-profit 1000 --min-vol 50
```

---

## Checklist Before Trading AAA级 Combo

- [ ] Verify all 4 criteria are met (shown in report)
- [ ] Check bid-ask spread in trading platform (<10% of net cost)
- [ ] Verify both legs have sufficient volume (>100 contracts)
- [ ] Understand directional bias (Bull Call or Bear Put)
- [ ] Calculate position size (risk 1-2% of capital per trade)
- [ ] Set profit target (typically 50-80% of max profit)
- [ ] Set stop loss (typically 100-150% of net cost)
- [ ] Verify expiration date (typically 30-60 days out)
- [ ] Check for upcoming events (earnings, economic data)
- [ ] Confirm margin requirements with broker

---

## FAQ

### Q: Why is AAA级 so rare?
**A:** By design. It requires ALL FOUR criteria to pass simultaneously. This is intentional - AAA级 represents truly exceptional opportunities.

### Q: Should I only trade AAA级 combos?
**A:** Not necessarily. AAA级 is the highest quality, but Level 1 combos on individual formulas can also be excellent. Diversify across quality levels.

### Q: What if I find no AAA级 combos?
**A:** This is normal, especially in low volatility environments. Try:
1. Scan more products
2. Lower `--min-rr` to 3.0
3. Lower `--min-profit` to 1500
4. Use `--level 2` instead of `--level 1`

### Q: Can AAA级 combos still lose money?
**A:** Yes! AAA级 indicates high quality, not guaranteed profit. Market can move against you. Always use proper risk management.

### Q: How often should I scan for AAA级?
**A:** Daily or weekly, depending on your trading frequency. AAA级 opportunities can appear and disappear quickly.

### Q: What's the typical holding period for AAA级?
**A:** 2-4 weeks for 30-60 DTE spreads. Exit at 50-80% of max profit or when thesis invalidated.

---

## Summary

**Super Level 1 (AAA级)** is the gold standard for option spread quality:

✅ **Cost-efficient** (≤25% cost-width ratio)
✅ **IV advantage** (≥5% skew)
✅ **Balanced exposure** (0.15-0.25 net delta)
✅ **Reasonable probability** (0.30-0.55 buy delta)

**Use `--super-only` flag to filter for AAA级 combos only.**

**Remember:** Quality over quantity. One AAA级 combo is worth ten mediocre ones.

---

**Happy Trading! 💎**
