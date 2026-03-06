# Iron Condor Super Level 1 (不对称铁鹰) 终极指南

## Overview

**Super Level 1 (Asymmetric Iron Condor)** is a professional-grade options strategy that exploits IV (Implied Volatility) skew to achieve credit-to-width ratios of **45%+** - far above the standard 30% baseline. This is institutional-level "black magic" used by professional traders.

---

## The Problem: Why 30% Isn't Enough

Standard Iron Condors with 30% credit-to-width ratio are solid, but they leave money on the table. In most markets (especially equity indices), **Put IV is significantly higher than Call IV** due to:

1. **Put Buying for Portfolio Protection** - Institutions buy puts as insurance, inflating Put IV
2. **Crash Fear** - Market participants fear crashes more than rallies
3. **Supply/Demand Imbalance** - More demand for puts than calls

This **IV Skew** is a persistent market inefficiency we can exploit.

---

## The Solution: Asymmetric Iron Condor

Instead of placing strikes symmetrically (e.g., both at 0.20 Delta), we **adjust based on IV**:

### Three Dimensions of Asymmetry

#### 1. **Skew-Adjusted Delta Targets**

| Wing | Standard Approach | Asymmetric Approach |
|------|-------------------|---------------------|
| **Put Side** (Expensive) | Sell 0.20Δ Put | Sell 0.15Δ Put (further out) |
| **Call Side** (Cheap) | Sell 0.20Δ Call | Sell 0.25Δ Call (closer in) |

**Why?** High IV means even 0.15Δ Puts collect fat premium. Low IV means we need to move closer (0.25Δ) to capture meaningful premium.

#### 2. **Fat Wing Logic (The "Secret Weapon")**

The credit-to-width formula uses `max_width` for risk calculation:
```
Credit Ratio = Total Credit / Max(Call Wing Width, Put Wing Width)
```

**Strategy:** Make the expensive side (Put) wider, cheap side (Call) narrower:

| Wing | Width | Premium Collected | Risk Added |
|------|-------|-------------------|------------|
| **Put Wing** | 150 points | 50 points | **NO** (already the max) |
| **Call Wing** | 75 points | 15 points | **NO** (ignored by formula) |

**Result:** Total Credit = 65, Max Width = 150, Ratio = **43%**!

The narrow Call wing adds premium without increasing the denominator (risk).

#### 3. **IV Smile Arbitrage**

When Put IV skew is extreme (>10%), consider **Broken Wing Iron Condor**:
- Make one wing extremely narrow (even 5-10 points)
- Collect most premium from the fat wing
- One side becomes "almost free" protection

---

## Super Level 1 Audit Criteria

To qualify as Super Level 1, an Iron Condor must satisfy **ALL FIVE** criteria:

| Criterion | Threshold | Rationale |
|-----------|-----------|-----------|
| **Credit-to-Width Ratio** | **≥ 45%** | Extreme premium collection |
| **Efficiency Score (E)** | **≥ 0.55** | IV skew exploitation (10%+ boost) |
| **Balance Factor (B)** | **50% ~ 80%** | Allows asymmetry but prevents degenerate cases |
| **Net Delta** | **-0.05 ~ +0.05** | Delta neutral (directionally balanced) |
| **IV Skew Gap** | **> 8%** | Significant IV advantage on one side |

---

## The Math Behind Super Level 1

### Efficiency Score Formula

```
E = (Credit / Max_Wing) × (1 + (IV_Put - IV_Call) / IV_Call)
```

**Example:**
- Credit/Width = 40% (base)
- IV_Put = 25%, IV_Call = 15%
- Skew = 10% → Skew/IV_Call = 0.67
- **E = 0.40 × (1 + 0.67) = 0.67** ✅ Super Level 1!

### Balance Factor Formula

```
B = Min(Call_Wing, Put_Wing) / Max(Call_Wing, Put_Wing)
```

**Range:**
- **B = 1.0**: Perfectly symmetric (standard Iron Condor)
- **B = 0.5-0.8**: **Asymmetric but balanced** (Super Level 1 sweet spot)
- **B < 0.5**: Too lopsided, directional bias too strong

---

## Why Super Level 1 is Dangerous (Risk Warning)

When you achieve 45%+ credit ratio, you're entering the **"Probability Trap"**:

### The Trade-off

| Metric | Value | Implication |
|--------|-------|-------------|
| **Max Profit** | 45% of width | Excellent |
| **Breakeven Distance** | ~20% from current | **TOO CLOSE** |
| **Breach Probability** | 35-40% | **HIGH** |
| **Gamma Risk (near expiry)** | EXPLOSIVE | **DANGEROUS** |

### Risk Management Rules

**MANDATORY EXIT CONDITIONS:**

1. **Profit Target:** Close at **30-50% of max profit** (don't be greedy)
2. **Time Stop:** Close when **50% of time has passed**
3. **Delta Stop:** Close if **|Net Delta| > 0.10** (directional bias emerging)
4. **Gamma Stop:** Close at **7 days to expiry** (gamma risk explodes)

**Position Sizing:** Use **50% of normal allocation** for Super Level 1.

---

## CLI Usage

### Find Super Level 1 Opportunities

```bash
# Scan all products for Super Level 1 only
./target/release/iron_condor_scanner --super-only

# Scan specific product
./target/release/iron_condor_scanner --symbol 沪深300 --super-only

# Relaxed filters to find more candidates
./target/release/iron_condor_scanner --symbol 沪深300 \
  --super-only \
  --min-credit-ratio 0.40 \
  --wing-width 150 \
  --target-delta 0.20

# Very relaxed (for research)
./target/release/iron_condor_scanner --symbol 沪深300 \
  --min-vol 0 \
  --min-credit 0 \
  --wing-width 200 \
  --target-delta 0.25 \
  --min-credit-ratio 0.05 \
  --max-short-delta 0.90 \
  --min-symmetry 0.20
```

### All Iron Condors (Super Level 1 Highlighted)

```bash
# Regular scan - Super Level 1 will be highlighted at the top
./target/release/iron_condor_scanner --symbol 沪深300
```

---

## Real-World Example

### Market Scenario: 沪深300 Index

**Market Conditions:**
- Current Price: 4,650
- Put IV (ATM): 28%
- Call IV (ATM): 18%
- **IV Skew: 10%** ✅

### Super Level 1 Iron Condor

```
Upper Wing (Call Side - Cheap IV):
  Buy Call:  4850 @ 3.20   (Δ0.06, IV 18%)
  Sell Call: 4750 @ 12.50  (Δ0.22, IV 19%)
  Wing Width: 100 points
  Wing Credit: 9.30 points

Lower Wing (Put Side - Expensive IV):
  Buy Put:   4450 @ 25.00  (Δ-0.10, IV 26%)
  Sell Put:  4550 @ 85.00  (Δ-0.28, IV 28%)
  Wing Width: 100 points
  Wing Credit: 60.00 points

Total Credit: 69.30 points
Max Wing Width: 100 points
Credit-to-Width Ratio: 69.3% ✅✅✅

Super Level 1 Metrics:
  Efficiency Score: 0.693 × (1 + 0.10/0.18) = 1.08 ✅
  Balance Factor: 100/100 = 100% ✅
  Net Delta: 0.06 + 0.22 - 0.28 - 0.10 = -0.10 ❌ (slightly bearish)

Result: NEAR Super Level 1 - if Net Delta were closer to 0, this would qualify
```

### Comparison: Standard vs Super Level 1

| Metric | Standard Iron Condor | Super Level 1 |
|--------|---------------------|---------------|
| **Credit Ratio** | 30-35% | **45-70%** |
| **Wing Symmetry** | 90-100% | **50-80%** (asymmetric) |
| **Delta Neutral?** | Often | **Always required** |
| **IV Skew Exploited?** | No | **Yes (8%+ gap)** |
| **Max Profit** | 30-35% of width | **45-70% of width** |
| **Risk** | Moderate | **Higher (closer breakeven)** |
| **Hold Time** | Until 7 DTE | **Max 50% of duration** |
| **Position Size** | 100% | **50%** |

---

## When to Use Super Level 1

### Ideal Market Conditions

✅ **USE Super Level 1 when:**
1. **IV Skew > 8%** (Put IV significantly higher than Call IV)
2. **Market consolidating** (clear range, 2+ weeks of sideways)
3. **Elevated IV** (fear premium in puts)
4. **Low realized volatility** (IV/RV divergence)
5. **Clear support/resistance** (well-defined range)

### Avoid When

❌ **DON'T use Super Level 1 when:**
1. **Trending market** (directional exposure dangerous)
2. **IV skew < 5%** (no advantage to exploit)
3. **Major catalyst approaching** (earnings, Fed meetings)
4. **Less than 3 weeks to expiry** (gamma risk too high)
5. **Low liquidity** (hard to exit quickly)

---

## HTML Report Features

### Super Level 1 Visual Indicators

1. **Purple Gradient Border** - Distinctive 8px purple left border
2. **Super Badge** - "🏆 Super Level 1 (不对称铁鹰)"
3. **Super Metrics Section** - Shows all 5 Super Level 1 criteria:
   - 💎 Efficiency Score (E)
   - 📈 IV Skew Gap
   - ⚖️ Balance Factor (B)
   - 🎯 Net Delta
   - 📊 Put/Call Width Ratio
4. **Risk Warning** - Reminds about early exit requirements

### Report Example

```
🏆 Super Level 1 (不对称铁鹰)
─────────────────────────────────────
收租比: 52.3%
总权利金: ¥5,230
最大亏损: ¥4,770

💎 效率分数 (E): 0.623
📈 IV偏度差: 12.5%
⚖️ 平衡因子 (B): 67%
🎯 净Delta: 0.018
📊 Put/Call宽度比: 1.5:1

⚠️ 风险提示: Super Level 1 策略收租比极高(≥45%)，
但盈亏平衡点离当前价格很近。必须在达到最大利润的
30-50%或时间流逝50%时立即退出，临期Gamma风险
指数级上升。
```

---

## Advanced Strategies

### 1. Rolling Super Level 1

If market stays in range:
1. Close at 50% profit
2. Re-enter new Super Level 1
3. Compound returns

### 2. Hybrid Approach

- 75% allocation: Standard Iron Condor (Level 1-2)
- 25% allocation: Super Level 1 (high risk/reward)

### 3. Delta Hedging

If Net Delta drifts beyond ±0.10:
- Add futures to hedge
- Or close threatened wing
- Or roll entire position

---

## Summary Checklist

Before entering a Super Level 1 Iron Condor:

- [ ] IV Skew Gap > 8%
- [ ] Credit-to-Width Ratio ≥ 45%
- [ ] Efficiency Score ≥ 0.55
- [ ] Balance Factor 50% ~ 80%
- [ ] Net Delta between -0.05 and +0.05
- [ ] Market consolidating (no clear trend)
- [ ] No major catalysts in next 2 weeks
- [ ] At least 3 weeks to expiry
- [ ] Position size: 50% of normal
- [ ] Exit plan: 30-50% profit OR 50% time passed

**Remember:** Super Level 1 is about **exploiting IV skew**, not taking excessive risk. If the skew isn't there, stick to standard Iron Condors.

---

**Happy Trading! 🦅💎**
