# Usage Guide - Enhanced Formula System

## Quick Start

### Basic Scan (Single Product)
```bash
# Scan 沪铝 with Level 2 filter (balanced)
./target/release/spread-scanner --symbol 沪铝 --level 2

# Scan 燃油 with Level 1 filter (strict, high quality only)
./target/release/spread-scanner --symbol 燃油 --level 1

# Scan all products with Level 2 filter
./target/release/spread-scanner --level 2
```

### Understanding the Output

When you run a scan, you'll see:
```
🚀 Fetching 沪铝 from 上期所 (SHFE) ...
📊 Fetched 458 options total
   364 期权因成交量 < 100 被过滤          # Volume filter
🔍 沪铝 扫描 53 条期权, 月份: 2604, 等级门槛: 2
   14 组合因 |delta| < 0.05 被过滤        # Delta filter (per leg)
   2 组合因流动性不足被过滤               # Liquidity filter
   15 组合因盈亏比 < 3 被过滤             # Risk-reward filter
   4 组合因最大收益 < ¥2000 被过滤        # Profit filter
✅ 沪铝 找到 15 个组合
```

## Formula Enhancements Explained

### Formula 1: Cost-Width Ratio (成本宽度比)

**What it checks:** Is the spread cost-efficient?

**Enhancement:** Added delta filter to avoid "lottery tickets"

**Example in HTML report:**
- ✅ `≤20% (15.0%) Δ0.20` - Perfect! Good cost ratio + reasonable probability
- ⚠️ `≤20% (12.0%) 低Δ0.08` - Downgraded! Cheap but low win probability

**What to look for:**
- Level 1: Cost ≤20% AND net delta ≥0.15 (best trades)
- Level 2: Cost ≤33% OR (≤20% but low delta)
- Avoid: Combos with "低Δ" label unless you want lottery tickets

---

### Formula 2: IV Skew Arbitrage (IV偏度套利)

**What it checks:** Are you selling overpriced options?

**Enhancement:** Vega-weighted calculation + adjusted thresholds

**Example in HTML report:**
- ✅ `>8% (+12.5%) Vega加权` - Perfect! Strong vega-weighted IV advantage
- ✅ `>8% (+9.2%)` - Perfect! Raw IV advantage (no vega data)
- ⚠️ `>4% (+5.1%)` - Good but not perfect

**What to look for:**
- Level 1: Vega-weighted IV advantage >8% (rare but excellent)
- Level 2: Vega-weighted IV advantage >4% (good opportunities)
- "Vega加权" label means vega data was available and used
- No label means raw IV difference (fallback when vega unavailable)

**Important:** This formula is for VERTICAL spreads (same expiry) only!

---

### Formula 3: Delta Combo (Delta胜率搭配)

**What it checks:** Is the win probability reasonable?

**Enhancement:** Buy/sell delta quality filters

**Example in HTML report:**
- ✅ `0.15~0.25 (0.20) 买Δ0.50 卖Δ0.30` - Perfect! Good probability + premium
- ⚠️ `0.15~0.25 (0.20) 深虚Δ0.22` - Downgraded! Deep OTM spread
- ⚠️ `0.15~0.25 (0.20) 卖腿过虚Δ0.10` - Downgraded! Selling too far OTM
- ⚠️ `0.10~0.35 (0.30) 卖腿极虚Δ0.05` - Downgraded! Extremely OTM sell

**What to look for:**
- Level 1: Net delta 0.15-0.25 + buy ≥0.25 + sell ≥0.15 (balanced)
- Level 2: Net delta 0.10-0.35 + sell ≥0.10 (acceptable)
- Avoid: "深虚" (deep OTM), "卖腿过虚" (sell too OTM), "卖腿极虚" (sell extremely OTM)

---

## The "Triple Lock" System

The three formulas work together to filter out bad trades:

```
                    ┌─────────────────┐
                    │  Raw Candidates │
                    │   (thousands)   │
                    └────────┬────────┘
                             │
                    ┌────────▼────────┐
                    │   Formula 1     │
                    │  Cost-Width     │
                    │  + Delta Filter │
                    └────────┬────────┘
                             │ Filters out:
                             │ - Expensive spreads
                             │ - Lottery tickets
                    ┌────────▼────────┐
                    │   Formula 2     │
                    │   IV Skew       │
                    │ + Vega Weight   │
                    └────────┬────────┘
                             │ Filters out:
                             │ - Low IV advantage
                             │ - Vega asymmetry
                    ┌────────▼────────┐
                    │   Formula 3     │
                    │  Delta Combo    │
                    │ + Quality Filter│
                    └────────┬────────┘
                             │ Filters out:
                             │ - Deep OTM spreads
                             │ - Minimal premium
                    ┌────────▼────────┐
                    │  Final Filters  │
                    │ (RR, Profit,    │
                    │  Liquidity)     │
                    └────────┬────────┘
                             │
                    ┌────────▼────────┐
                    │ High Quality    │
                    │    Combos       │
                    │   (10-50)       │
                    └─────────────────┘
```

## Trading Strategies

### Strategy 1: Conservative (High Win Rate)
```bash
./target/release/spread-scanner \
  --symbol 沪铝 \
  --level 1 \
  --min-rr 5.0 \
  --min-profit 5000 \
  --min-delta 0.10
```

**Target:** Level 1 combos with high risk-reward
**Expected:** 0-5 combos per product (rare but excellent)
**Win Rate:** ~30-50% ITM probability
**Use Case:** Conservative traders, retirement accounts

---

### Strategy 2: Balanced (Good Risk-Reward)
```bash
./target/release/spread-scanner \
  --symbol 豆粕 \
  --level 2 \
  --min-rr 3.0 \
  --min-profit 2000 \
  --min-delta 0.05
```

**Target:** Level 1-2 combos with reasonable filters
**Expected:** 5-20 combos per product
**Win Rate:** ~20-40% ITM probability
**Use Case:** Most traders, balanced portfolios

---

### Strategy 3: Aggressive (More Opportunities)
```bash
./target/release/spread-scanner \
  --symbol 铁矿石 \
  --level 3 \
  --min-rr 2.0 \
  --min-profit 1000 \
  --min-delta 0.03
```

**Target:** Level 1-3 combos with lower filters
**Expected:** 20-50 combos per product
**Win Rate:** ~15-35% ITM probability
**Use Case:** Aggressive traders, high-volume strategies

---

### Strategy 4: Multi-Product Scan
```bash
# Scan all 65 products, find the best opportunities
./target/release/spread-scanner \
  --level 2 \
  --min-rr 4.0 \
  --min-profit 3000 \
  --top 5
```

**Target:** Top 5 combos per product across all exchanges
**Expected:** 50-200 total combos
**Use Case:** Portfolio diversification, opportunity scanning

---

## Reading the HTML Report

### Tab 1: 按品种聚合 (By Product)

Organized by product → formula → level:

```
📈 沪铝 (上期所) - 15 组合
  ├─ 📊 成本宽度比 (5)
  │   ├─ 完美 (2 个)
  │   └─ 及格 (3 个)
  ├─ 📊 IV偏度套利 (6)
  │   ├─ 完美 (1 个)
  │   └─ 及格 (5 个)
  └─ 📊 Delta胜率搭配 (4)
      ├─ 完美 (2 个)
      └─ 及格 (2 个)
```

**How to use:**
1. Click on a product to expand
2. Click on a formula to see combos
3. Look for combos that are Level 1 on multiple formulas
4. Check the formula description (e.g., "≤20% (15.0%) Δ0.20")

---

### Tab 2: 全部按盈亏比 (By Risk-Reward)

All combos sorted by risk-reward ratio:

```
🏆 全部组合按盈亏比排序 (共21个)
  1. 豆粕 Bull Call Spread - RR: 8.50 (Level 1)
  2. 沪铝 Bear Put Spread - RR: 7.20 (Level 1)
  3. 铁矿石 Bull Call Spread - RR: 6.80 (Level 2)
  ...
```

**How to use:**
1. Scan from top to bottom for best risk-reward
2. Check product tag to see which product
3. Look for Level 1 combos at the top
4. Diversify across products and directions

---

## Common Patterns

### Pattern 1: Perfect Triple Lock
```
Formula 1: ≤20% (15.0%) Δ0.20 - Level 1 ✅
Formula 2: >8% (+10.5%) Vega加权 - Level 1 ✅
Formula 3: 0.15~0.25 (0.20) 买Δ0.50 卖Δ0.30 - Level 1 ✅
Risk-Reward: 5.67
```
**Interpretation:** Rare but excellent opportunity. All three formulas agree this is high quality.

---

### Pattern 2: Good Cost, Weak IV
```
Formula 1: ≤20% (18.0%) Δ0.22 - Level 1 ✅
Formula 2: >0% (+2.1%) - Level 3 ⚠️
Formula 3: 0.15~0.25 (0.18) 买Δ0.40 卖Δ0.22 - Level 1 ✅
Risk-Reward: 4.56
```
**Interpretation:** Good cost and probability, but not capturing much IV premium. Still tradeable.

---

### Pattern 3: High IV, Deep OTM
```
Formula 1: ≤20% (12.0%) 低Δ0.08 - Level 2 ⚠️
Formula 2: >8% (+11.2%) - Level 1 ✅
Formula 3: 0.15~0.25 (0.18) 深虚Δ0.20 - Level 2 ⚠️
Risk-Reward: 7.33
```
**Interpretation:** High IV advantage but low win probability. Lottery ticket behavior. Avoid unless you want high-risk trades.

---

### Pattern 4: Selling Too Far OTM
```
Formula 1: ≤20% (19.0%) Δ0.25 - Level 1 ✅
Formula 2: >4% (+5.8%) - Level 2 ✅
Formula 3: 0.15~0.25 (0.20) 卖腿过虚Δ0.12 - Level 2 ⚠️
Risk-Reward: 4.11
```
**Interpretation:** Good cost and IV, but selling too far OTM captures minimal premium. Consider tighter spread.

---

## Advanced Filtering

### Filter by Formula
```bash
# Only show Cost-Width combos
./target/release/spread-scanner --symbol 沪铝 --formula cost_width --level 2

# Only show IV Skew combos
./target/release/spread-scanner --symbol 豆粕 --formula iv_skew --level 2

# Only show Delta Combo combos
./target/release/spread-scanner --symbol 铁矿石 --formula delta --level 2
```

---

### Adjust Filters for Different Markets

**High Volatility Markets (e.g., 原油, 铁矿石):**
```bash
./target/release/spread-scanner \
  --symbol 原油 \
  --level 2 \
  --min-rr 4.0 \
  --min-profit 5000 \
  --min-vol 200  # Higher volume requirement
```

**Low Volatility Markets (e.g., 白糖, 玉米):**
```bash
./target/release/spread-scanner \
  --symbol 白糖 \
  --level 2 \
  --min-rr 2.5 \
  --min-profit 1500 \
  --min-vol 50   # Lower volume requirement
```

---

## LLM Analysis (Optional)

Enable AI analysis for deeper insights:

```bash
# Setup .env file first
echo "VOLCENGINE_API_KEY=your-key-here" > .env
echo "VOLCENGINE_MODEL_SEED=ep-xxxxx" >> .env
echo "LLM_TIMEOUT=300" >> .env

# Run with LLM analysis
./target/release/spread-scanner \
  --symbol 沪铝 \
  --level 2 \
  --llm \
  --batch 100
```

**LLM Output Example:**
```
🤖 AI分析
该组合为牛市看涨价差，买入平值期权卖出虚值期权，成本适中（15%），
适合温和看涨行情。主要风险是标的价格横盘或下跌导致全部损失净成本。
建议在技术面支撑位附近建仓。
```

---

## Troubleshooting

### No Results Found
```
燃油 无匹配组合
```

**Possible reasons:**
1. Level 1 filter too strict → Try `--level 2`
2. Min profit too high → Try `--min-profit 1000`
3. Min risk-reward too high → Try `--min-rr 2.0`
4. Low liquidity → Try `--min-vol 50`

---

### Too Many Results
```
✅ 豆粕 找到 150 个组合
```

**Solutions:**
1. Use stricter level → `--level 1`
2. Increase min profit → `--min-profit 5000`
3. Increase min risk-reward → `--min-rr 5.0`
4. Reduce top N → `--top 5`

---

### Understanding Downgrade Labels

| Label | Meaning | Action |
|-------|---------|--------|
| `低Δ0.08` | Low net delta (Formula 1) | Avoid unless you want lottery tickets |
| `深虚Δ0.22` | Deep OTM buy leg (Formula 3) | Low win probability, high risk |
| `卖腿过虚Δ0.12` | Sell leg too OTM (Formula 3) | Minimal premium capture |
| `卖腿极虚Δ0.05` | Sell leg extremely OTM (Formula 3) | Almost no premium, avoid |
| `Vega加权` | Vega-weighted calculation (Formula 2) | More accurate than raw IV |

---

## Best Practices

### 1. Start with Level 2
Level 1 is very strict and may return no results. Start with Level 2 to see what's available.

### 2. Check Multiple Formulas
A combo that's Level 1 on multiple formulas is higher quality than Level 1 on just one.

### 3. Watch for Downgrade Labels
Labels like "深虚", "低Δ", "卖腿过虚" indicate quality issues. Understand the trade-off before trading.

### 4. Diversify Across Products
Don't put all capital in one product. Scan multiple products and diversify.

### 5. Use the Risk-Reward Tab
Tab 2 (全部按盈亏比) shows all combos sorted by RR. Great for finding the best opportunities across all products.

### 6. Adjust Filters for Your Risk Tolerance
- Conservative: `--level 1 --min-rr 5.0`
- Balanced: `--level 2 --min-rr 3.0`
- Aggressive: `--level 3 --min-rr 2.0`

---

## Example Workflow

### Daily Scanning Routine

```bash
# 1. Morning scan - find today's opportunities
./target/release/spread-scanner --level 2 --min-rr 4.0 --min-profit 3000

# 2. Open result/scan_report.html in browser

# 3. Check Tab 2 (全部按盈亏比) for best risk-reward combos

# 4. For interesting products, do detailed scan
./target/release/spread-scanner --symbol 沪铝 --level 2 --top 20

# 5. Check formula descriptions for quality indicators
#    - Look for Level 1 on multiple formulas
#    - Avoid downgrade labels ("深虚", "低Δ", etc.)

# 6. Verify liquidity and spreads in your trading platform

# 7. Execute trades with proper position sizing
```

---

## Performance Tips

### Faster Scans
```bash
# Scan single product (fastest)
./target/release/spread-scanner --symbol 沪铝 --level 2

# Scan specific exchange products only
# (manually specify products from same exchange)
```

### Reduce API Load
```bash
# Use --months 1 to scan only nearest expiry
./target/release/spread-scanner --symbol 豆粕 --months 1 --level 2

# Increase --min-vol to filter more options early
./target/release/spread-scanner --symbol 铁矿石 --min-vol 200 --level 2
```

---

## Summary

The enhanced formula system provides a robust "triple lock" mechanism to filter out:
- ❌ Lottery tickets (cheap but <5% win rate)
- ❌ Vega asymmetry (high IV diff but low capture)
- ❌ Deep OTM spreads (minimal probability)
- ❌ Minimal premium (selling too far OTM)

**Result:** Higher quality trade recommendations with better risk-adjusted returns.

**Remember:** Level 1 on all three formulas is RARE. Most good trades will be Level 1-2 on one or two formulas. Use your judgment and understand the trade-offs.

Happy trading! 📈
