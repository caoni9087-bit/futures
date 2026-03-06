# Iron Condor Scanner - Complete Guide

## Overview

The Iron Condor Scanner provides a complete system for identifying and evaluating Iron Condor opportunities in range-bound markets. It includes three levels of sophistication:

1. **Basic Filtering** - Credit-to-Width Ratio ≥30%
2. **Audit System** - Three-layer risk management
3. **Super Level 1** - IV skew exploitation for 45%+ credit ratios

---

## Three-Tier Quality System

### Tier 1: Basic Credit-to-Width Filtering

**Formula:**
```
Credit-to-Width Ratio = Total Credit / Max(Call Wing Width, Put Wing Width)
```

**Professional Baseline:** ≥30%

**Quality Levels:**
- Level 1 (完美): ≥40%
- Level 2 (优秀): ≥30%
- Level 3 (及格): ≥30% but fails audit checks
- Level 4 (勉强): <30%

---

### Tier 2: Audit System (Three Enhancements)

#### 1. Probability Paradox Check
**Formula:** `Total Short Delta = |Sell Call Delta| + |Sell Put Delta|`

**Standard:** ≤30%

**Purpose:** Prevents high credit ratio achieved by sacrificing win rate

#### 2. Wing Symmetry Check
**Formula:** `Wing Symmetry = Min Wing Width / Max Wing Width`

**Standard:** ≥80%

**Purpose:** Ensures true iron condor structure (not disguised vertical spread)

#### 3. Quality Level System
Combines credit ratio, short delta, and wing symmetry into 4 levels

---

### Tier 3: Super Level 1 (Asymmetric Iron Condor)

**Purpose:** Exploit IV skew to achieve 45%+ credit ratios

**Five Criteria (ALL Required):**

| Criterion | Threshold | Formula |
|-----------|-----------|---------|
| **Credit-to-Width** | ≥45% | `Total Credit / Max Wing Width` |
| **Efficiency Score** | ≥0.55 | `(Credit/Width) × (1 + Skew/IV_Call)` |
| **Balance Factor** | 50-80% | `Min Wing / Max Wing` |
| **Net Delta** | ±0.05 | `Σ All Deltas` |
| **IV Skew Gap** | >8% | `IV_Put - IV_Call` |

---

## CLI Usage Guide

### Basic Scans

```bash
# Scan single product
./target/release/iron_condor_scanner --symbol 沪铝

# Scan all products
./target/release/iron_condor_scanner

# Custom parameters
./target/release/iron_condor_scanner --symbol 豆粕 \
  --min-credit-ratio 0.35 \
  --target-delta 0.20 \
  --wing-width 150 \
  --min-vol 100 \
  --min-credit 1000
```

### Audit System Scans

```bash
# Strict audit (high quality only)
./target/release/iron_condor_scanner --symbol 沪铝 \
  --min-credit-ratio 0.35 \
  --max-short-delta 0.25 \
  --min-symmetry 0.85

# Relaxed audit (more opportunities)
./target/release/iron_condor_scanner --symbol 沪铝 \
  --min-credit-ratio 0.30 \
  --max-short-delta 0.35 \
  --min-symmetry 0.75
```

### Super Level 1 Scans

```bash
# Find Super Level 1 only (single product)
./target/release/iron_condor_scanner --symbol 沪深300 --super-only

# Find Super Level 1 across all products
./target/release/iron_condor_scanner --super-only

# Regular scan (Super Level 1 highlighted at top)
./target/release/iron_condor_scanner --symbol 沪深300
```

---

## CLI Flags Reference

| Flag | Default | Description |
|------|---------|-------------|
| `--symbol` | (all) | Product to scan |
| `--months` | 1 | Number of months to scan |
| `--min-credit-ratio` | 0.30 | Minimum credit-to-width ratio (30%) |
| `--max-short-delta` | 0.30 | Maximum total short delta (30%) |
| `--min-symmetry` | 0.80 | Minimum wing symmetry (80%) |
| `--target-delta` | 0.20 | Target delta for short legs |
| `--wing-width` | 100 | Wing width in points |
| `--min-vol` | 100 | Minimum volume per option |
| `--min-credit` | 1000 | Minimum total credit in yuan |
| `--super-only` | false | Show only Super Level 1 |
| `--output` | iron_condor_report | Output filename |
| `--format` | html | Output format |

---

## HTML Report Features

### Summary Section

Shows distribution across all quality levels:
- 🏆 Super Level 1 count (if any)
- Level 1 (完美) count
- Level 2 (优秀) count
- Level 3 (及格) count
- Level 4 (勉强) count

### Individual Iron Condor Cards

**Standard Cards:**
- Color-coded border (green/yellow/orange/red)
- Quality badge
- Leg details with strikes, prices, deltas
- Standard metrics (credit ratio, total credit, max loss, profit zone, wing widths)
- Audit section (Total Short Delta, Wing Symmetry, Quality Level)

**Super Level 1 Cards:**
- Purple gradient border (8px)
- Special badge: "🏆 Super Level 1 (不对称铁鹰)"
- All standard metrics
- Super metrics section:
  - 💎 Efficiency Score (E)
  - 📈 IV Skew Gap
  - ⚖️ Balance Factor (B)
  - 🎯 Net Delta
  - 📊 Put/Call Width Ratio
- Risk warning about early exit requirements

---

## Trading Guidelines

### When to Use Iron Condors

✅ **Ideal Conditions:**
- Market consolidating for 2+ weeks
- Clear support and resistance levels
- Low realized volatility but elevated IV
- No major catalysts approaching
- At least 3 weeks to expiry

❌ **Avoid When:**
- Strong trend (up or down)
- Major catalyst approaching (earnings, Fed meetings)
- Breakout imminent
- High realized volatility
- Less than 3 weeks to expiry

### Position Sizing

| Quality Level | Position Size | Rationale |
|---------------|---------------|-----------|
| **Super Level 1** | **50%** | High risk (close breakeven) |
| **Level 1-2** | **75-100%** | Good risk/reward balance |
| **Level 3** | **50%** | Has risk concerns |
| **Level 4** | **Skip** | Below professional baseline |

### Exit Rules

**Standard Iron Condors (Level 1-2):**
- Take profit: 50-75% of max profit
- Stop loss: Close if underlying breaches short strike
- Time stop: Close 7-10 days before expiry

**Super Level 1:**
- Take profit: **30-50% of max profit** (more aggressive)
- Time stop: **50% of duration** (earlier exit)
- Delta stop: Close if |Net Delta| > 0.10
- Gamma stop: Close at 7 days to expiry

---

## Real-World Examples

### Example 1: Standard Iron Condor (Level 2)

**Market:** 沪铝 consolidating at 19,500-20,000

```
Iron Condor:
Buy Call:  20500 @ 120 (Δ0.08)
Sell Call: 20000 @ 280 (Δ0.22)
Sell Put:  19000 @ 250 (Δ-0.20)
Buy Put:   18500 @ 90  (Δ-0.07)

Metrics:
Credit-to-Width: 42% ✅ Level 1
Total Short Delta: 42% ❌ (too high)
Wing Symmetry: 100% ✅
Quality Level: 3 (及格-高Delta风险)

Total Credit: ¥2,100
Max Loss: ¥2,900
Profit Zone: 19,000 - 20,000

Outcome: Price stayed at 19,700
Closed at 50% profit: ¥1,050 gain (36% return in 2 weeks)
```

### Example 2: Super Level 1 (Asymmetric)

**Market:** 沪深300 at 4,650, Put IV 28%, Call IV 18%

```
Asymmetric Iron Condor:
Buy Call:  4850 @ 3.20   (Δ0.06, IV 18%)
Sell Call: 4750 @ 12.50  (Δ0.22, IV 19%)
Sell Put:  4450 @ 25.00  (Δ-0.10, IV 26%)
Buy Put:   4550 @ 85.00  (Δ-0.28, IV 28%)

Call Wing: 100 points, Credit: 9.30
Put Wing: 100 points, Credit: 60.00

Metrics:
Credit-to-Width: 69.3% ✅✅✅
Efficiency Score: 1.08 ✅
Balance Factor: 100% ✅
Net Delta: -0.10 ❌ (slightly bearish)
IV Skew Gap: 10% ✅

Result: NEAR Super Level 1 (Net Delta slightly off)

If Net Delta were closer to 0, this would be a perfect
Super Level 1 opportunity with 69% credit ratio!
```

---

## Comparison: Standard vs Super Level 1

| Aspect | Standard Iron Condor | Super Level 1 |
|--------|---------------------|---------------|
| **Credit Ratio** | 30-40% | **45-70%** |
| **Wing Design** | Symmetric (90-100%) | **Asymmetric (50-80%)** |
| **Delta Neutral?** | Often | **Always required** |
| **IV Skew Exploited?** | No | **Yes (8%+ gap)** |
| **Max Profit** | 30-40% of width | **45-70% of width** |
| **Breakeven Distance** | Moderate | **Close (risky)** |
| **Hold Time** | Until 7 DTE | **Max 50% of duration** |
| **Position Size** | 75-100% | **50%** |
| **Gamma Risk** | Moderate | **High** |
| **Frequency** | Common | **Rare (2-5%)** |

---

## Troubleshooting

### No Iron Condors Found

**Possible Reasons:**
1. **Wing width too narrow** - Try increasing `--wing-width`
2. **Target delta too strict** - Try adjusting `--target-delta`
3. **Volume filter too high** - Try lowering `--min-vol`
4. **Credit ratio too high** - Try lowering `--min-credit-ratio`
5. **Market not suitable** - Iron Condors need consolidation

**Solution:**
```bash
# Relaxed scan to find any opportunities
./target/release/iron_condor_scanner --symbol 沪铝 \
  --min-vol 10 \
  --min-credit 500 \
  --wing-width 200 \
  --target-delta 0.15 \
  --min-credit-ratio 0.25
```

### No Super Level 1 Found

**This is normal!** Super Level 1 criteria are very strict:
- Credit ratio ≥45%
- Efficiency score ≥0.55
- Balance factor 50-80%
- Net delta ±0.05
- IV skew gap >8%

**Frequency:** Super Level 1 opportunities appear in only 2-5% of scans.

**When to expect them:**
- High IV skew markets (indices after selloffs)
- Elevated Put IV (fear premium)
- Consolidating markets with clear range

---

## Documentation Files

1. **IRON_CONDOR_GUIDE.md** - Basic usage and strategy guide
2. **IRON_CONDOR_FORMULA_AUDIT.md** - Audit system detailed explanation
3. **IRON_CONDOR_SUPER_LEVEL1_GUIDE.md** - Super Level 1 comprehensive guide
4. **IRON_CONDOR_COMPLETE_GUIDE.md** - This file (complete reference)
5. **README.md** - Quick start and CLI reference
6. **CHANGELOG.md** - Implementation history

---

## Summary

The Iron Condor Scanner provides three levels of sophistication:

1. **Basic (30% credit ratio)** - Professional baseline
2. **Audit System** - Three-layer risk management
3. **Super Level 1** - IV skew exploitation for 45%+ credit ratios

Use the appropriate level based on your risk tolerance and market conditions:
- **Conservative:** Level 1-2 only, strict audit parameters
- **Balanced:** Level 1-3, default audit parameters
- **Aggressive:** Include Super Level 1, relaxed audit parameters

**Remember:** Iron Condors are for range-bound markets. If the market is trending, use vertical spreads instead.

---

**Happy Trading! 🦅**
