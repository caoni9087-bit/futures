# Iron Condor Scanner (铁鹰式价差扫描器)

## Overview

The Iron Condor Scanner is a specialized tool for finding range-bound trading opportunities in options markets. Unlike the vertical spread scanner which targets directional moves, this scanner identifies **Iron Condor** strategies optimized for sideways, consolidating markets.

## What is an Iron Condor?

An Iron Condor is a **4-leg options strategy** that profits when the underlying stays within a defined range:

```
Structure:
  Buy OTM Call (upper protection)
  Sell OTM Call (upper income)
  Sell OTM Put (lower income)
  Buy OTM Put (lower protection)

Visual:
         Buy Call
           |
      Sell Call (收租)
           |
    [Profit Zone]
           |
      Sell Put (收租)
           |
         Buy Put
```

**Key Concept:** You're the "casino operator" - collecting premium from both sides while limiting your risk with protective wings.

---

## Core Formula: Credit-to-Width Ratio

The scanner uses a single, critical metric to evaluate Iron Condors:

```
Credit-to-Width Ratio = Total Net Credit / Max Wing Width
```

**Professional Baseline:** ≥ 30%

**Why This Matters:**
- Iron Condor is a "risk more to make less" strategy
- If you're not collecting at least 30% of the max loss as premium, the risk-reward is unfavorable
- Higher ratio = better "rent collection" relative to risk

**Quality Levels:**
- **Excellent (优秀):** ≥ 40% - Outstanding risk-reward
- **Good (及格):** ≥ 30% - Professional baseline
- **Poor:** < 30% - Not worth the risk (filtered out)

---

## Usage

### Build

```bash
cargo build --release --bin iron_condor_scanner
```

The binary will be at `target/release/iron_condor_scanner`.

### Basic Commands

```bash
# Scan a single product
./target/release/iron_condor_scanner --symbol 沪铝

# Scan all products
./target/release/iron_condor_scanner

# Custom parameters
./target/release/iron_condor_scanner --symbol 豆粕 \
  --min-credit-ratio 0.35 \
  --target-delta 0.25 \
  --wing-width 150
```

### CLI Flags

| Flag | Default | Description |
|------|---------|-------------|
| `--symbol` / `-s` | (all) | Product name or symbol |
| `--months` / `-m` | 1 | Number of months to scan |
| `--min-credit-ratio` | 0.30 | Minimum credit-to-width ratio (30%) |
| `--target-delta` | 0.20 | Target delta for short legs |
| `--wing-width` | 100 | Wing width in points |
| `--min-vol` | 100 | Minimum volume per option |
| `--min-credit` | 1000 | Minimum total credit in yuan |
| `--output` / `-o` | iron_condor_report | Output file name |
| `--format` / `-F` | html | Output format (html only for now) |

---

## Parameter Guide

### 1. Credit-to-Width Ratio (收租比)

**Default:** 0.30 (30%)

**Interpretation:**
- **≥ 40%:** Excellent - High premium relative to risk
- **≥ 30%:** Good - Professional baseline
- **< 30%:** Poor - Risk-reward unfavorable

**When to Adjust:**
- **Increase to 0.35-0.40:** When you want only the best opportunities
- **Decrease to 0.25:** When market is very quiet and premiums are low (use with caution)

**Example:**
```
Wing Width: 100 points
Total Credit: 35 points
Ratio: 35 / 100 = 35% ✅ Good

Max Loss: 100 - 35 = 65 points
Risk-Reward: Risk 65 to make 35 (1:0.54)
```

---

### 2. Target Delta (目标Delta)

**Default:** 0.20

**Interpretation:**
- Delta represents the probability of the option expiring ITM
- 0.20 delta ≈ 20% probability of being breached
- Short legs at 0.20 delta create a balanced profit zone

**When to Adjust:**
- **Increase to 0.25-0.30:** Narrower profit zone, higher premium (more aggressive)
- **Decrease to 0.15:** Wider profit zone, lower premium (more conservative)

**Example:**
```
Target Delta: 0.20
Short Call Delta: 0.20 (20% chance of breach)
Short Put Delta: -0.20 (20% chance of breach)
Combined: ~36% chance of loss (1 - 0.8 × 0.8)
```

---

### 3. Wing Width (翅膀宽度)

**Default:** 100 points

**Interpretation:**
- Distance between short and long legs
- Defines your maximum loss per wing
- Wider wings = more risk but potentially higher credit

**When to Adjust:**
- **Increase to 150-200:** For higher-priced products or when you want more credit
- **Decrease to 50-75:** For lower-priced products or tighter risk control

**Example:**
```
Wing Width: 100 points
Sell Call: 3500
Buy Call: 3600 (100 points above)

Sell Put: 3200
Buy Put: 3100 (100 points below)

Max Loss per Wing: 100 points
```

---

## Strategy Logic

### When to Use Iron Condors

**Ideal Market Conditions:**
- ✅ Price consolidating in a range for 2+ weeks
- ✅ Low realized volatility but elevated IV (IV > HV)
- ✅ No major catalysts approaching
- ✅ Clear support and resistance levels
- ✅ Declining volume (market losing momentum)

**Avoid When:**
- ❌ Strong trend (up or down)
- ❌ Major catalyst approaching (earnings, Fed decision)
- ❌ Breakout imminent (volume increasing, range tightening)
- ❌ High realized volatility (whipsaw risk)

---

### Risk Management

**Position Sizing:**
- Use smaller positions than directional spreads (50-75% of normal size)
- Iron Condors have defined risk but can lose quickly on breakouts

**Exit Rules:**
1. **Take Profit:** Close at 50-75% of max profit
2. **Stop Loss:** Close if underlying breaches short strike
3. **Time Decay:** Hold until 7-10 days before expiration, then close

**Adjustment Strategies:**
- If price moves toward one wing, consider closing that side
- Can roll the threatened wing further out for more credit
- Don't let winners turn into losers - take profits early

---

## Output

### HTML Report

The scanner generates `result/iron_condor_report.html` with:

**Summary Section:**
- Total condors found
- Excellent count (≥40%)
- Good count (≥30%)
- Scan parameters

**Individual Condors:**
- 4-leg structure with strikes, prices, and deltas
- Credit-to-width ratio (color-coded)
- Total credit and max loss in yuan
- Profit zone (between short strikes)
- Wing widths

**Color Coding:**
- 🟢 Green border: Excellent (≥40%)
- 🟡 Orange border: Good (≥30%)

---

## Examples

### Example 1: Conservative Scan

```bash
./target/release/iron_condor_scanner --symbol 沪铝 \
  --min-credit-ratio 0.35 \
  --target-delta 0.15 \
  --wing-width 150
```

**Result:**
- Wider profit zone (delta 0.15)
- Higher quality requirement (35%)
- Larger wings (150 points)
- Fewer but safer opportunities

---

### Example 2: Aggressive Scan

```bash
./target/release/iron_condor_scanner --symbol 豆粕 \
  --min-credit-ratio 0.30 \
  --target-delta 0.25 \
  --wing-width 100
```

**Result:**
- Narrower profit zone (delta 0.25)
- Standard quality (30%)
- Standard wings (100 points)
- More opportunities, higher premium

---

### Example 3: All Products

```bash
./target/release/iron_condor_scanner \
  --min-credit-ratio 0.35 \
  --min-vol 200
```

**Result:**
- Scans all 65 products
- Only excellent opportunities (≥35%)
- High liquidity requirement (200 volume)
- Best opportunities across all markets

---

## Comparison with Vertical Spreads

| Aspect | Vertical Spread | Iron Condor |
|--------|----------------|-------------|
| **Direction** | Bullish or Bearish | Neutral (range-bound) |
| **Legs** | 2 (buy + sell) | 4 (2 buys + 2 sells) |
| **Market View** | Directional move expected | Sideways consolidation expected |
| **Risk-Reward** | Risk less, make more (1:3-6) | Risk more, make less (1:0.3-0.7) |
| **Win Probability** | 20-60% (scene-dependent) | 60-70% (if range holds) |
| **Key Metric** | Cost-Width, IV Skew, Delta | **Credit-to-Width Ratio** |
| **Best For** | Trending markets | Consolidating markets |
| **Position Size** | 100% | 50-75% |

---

## Real-World Example

**Scenario:** 沪铝 consolidating at 19,500-20,000 for 3 weeks

```bash
./target/release/iron_condor_scanner --symbol 沪铝
```

**Found Iron Condor:**
```
沪铝 - 2604 优秀

Buy Call:  20500 @ 120 (Δ0.08)
Sell Call: 20000 @ 280 (Δ0.22)  ← Collect premium
Sell Put:  19000 @ 250 (Δ-0.20) ← Collect premium
Buy Put:   18500 @ 90  (Δ-0.07)

Credit-to-Width: 42.0% ✅ Excellent
Total Credit: ¥2,100 (420 points × 5 multiplier)
Max Loss: ¥2,900 (580 points × 5)
Profit Zone: 19000 - 20000 (1000 points)
```

**Analysis:**
- Collecting ¥2,100 premium
- Risk ¥2,900 if price breaks out
- Profit if price stays between 19,000-20,000
- 42% credit ratio = excellent risk-reward
- Breakeven: 19,000 - 420 = 18,580 (lower) and 20,000 + 420 = 20,420 (upper)

**Outcome (2 weeks later):**
- Price stayed at 19,700 (within profit zone)
- Closed at 50% profit: ¥1,050 gain
- Return: 36% on risk capital in 2 weeks

---

## Tips for Success

1. **Wait for Consolidation:** Don't force Iron Condors in trending markets
2. **Check Support/Resistance:** Place short strikes near key levels
3. **Monitor Closely:** Iron Condors can lose quickly on breakouts
4. **Take Profits Early:** Close at 50-75% of max profit
5. **Use Smaller Positions:** 50-75% of normal size due to defined risk
6. **Avoid Earnings:** Don't hold through major catalysts
7. **Quality Over Quantity:** Focus on ≥35% credit ratio

---

## Troubleshooting

**No condors found:**
- Try lowering `--min-credit-ratio` to 0.25
- Increase `--wing-width` to 150-200
- Lower `--min-vol` to 50
- Check if market is trending (Iron Condors need consolidation)

**Too many low-quality condors:**
- Increase `--min-credit-ratio` to 0.35-0.40
- Increase `--min-vol` to 200
- Adjust `--target-delta` to 0.15 (wider profit zone)

**Credit too low:**
- Increase `--wing-width` (more risk = more credit)
- Adjust `--target-delta` to 0.25 (narrower profit zone = more credit)
- Check if IV is too low (Iron Condors need elevated IV)

---

## Summary

The Iron Condor Scanner is your tool for **range-bound markets**:

- ✅ Identifies 4-leg neutral strategies
- ✅ Filters by credit-to-width ratio (≥30%)
- ✅ Optimizes for "casino operator" premium collection
- ✅ Complements the vertical spread scanner
- ✅ Professional-grade HTML reports

**Use When:** Market is consolidating, IV is elevated, no major catalysts

**Avoid When:** Strong trends, breakouts imminent, major catalysts approaching

---

**Happy Trading! 🦅**
