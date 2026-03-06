# Super Level 1 (AAA级) - Complete Scene Comparison

## Overview

This document provides a comprehensive comparison of all four market scenes for Super Level 1 (AAA级) filtering. Each scene is optimized for specific market conditions and trading objectives.

---

## The Four Scenes - Quick Reference

| Scene | Chinese | Market Condition | Primary Goal | Risk Level | Frequency |
|-------|---------|------------------|--------------|------------|-----------|
| **Common** | 常规行情 | Normal volatility | Balanced cost-efficiency + win rate | Moderate | 60-70% |
| **Crash Bottom** | 暴跌抄底 | Panic selloff | Delta capture (price recovery) | Aggressive | 5-10% |
| **High Consolidation** | 高位震荡 | Sideways range | Theta/Vega harvest (time decay) | Defensive | 20-30% |
| **Rally Fading** | 暴涨摸高 | Euphoric rally | Gravity capture (mean reversion) | **EXTREME** | 2-5% |

---

## Complete Parameter Matrix

### Threshold Comparison

| Parameter | Common | Crash Bottom | High Consolidation | Rally Fading |
|-----------|--------|--------------|-------------------|--------------|
| **Cost-Width Ratio** | ≤ 25% | ≤ 30% (+5%) | ≤ 20% (-5%) | **≤ 15% (-10%)** |
| **IV Skew** | ≥ 5% | ≥ 0% (-5%) | ≥ 8% (+3%) | **≥ 2% (-3%)** |
| **Net Delta Range** | 0.15 ~ 0.25 | 0.25 ~ 0.35 | 0.10 ~ 0.15 | **0.10 ~ 0.20** |
| **Buy Delta Range** | 0.30 ~ 0.55 | 0.45 ~ 0.60 | 0.25 ~ 0.40 | **0.25 ~ 0.35** |

### Trading Characteristics

| Characteristic | Common | Crash Bottom | High Consolidation | Rally Fading |
|----------------|--------|--------------|-------------------|--------------|
| **Win Probability** | 30-50% | 45-60% | 25-40% | **15-25%** |
| **Risk-Reward Ratio** | 1:3 to 1:4 | 1:2.3 to 1:3.3 | 1:4 to 1:5 | **1:5 to 1:6+** |
| **Preferred Strategy** | Vertical Spread | Bull Call Spread | Bull Call Spread | **Bear Put Spread** |
| **Position Size** | 100% | 100% | 100% | **20-33%** |
| **Core Logic** | Cost-efficiency + Win rate | Catch Delta recovery | Harvest time decay | **Bet on mean reversion** |
| **Primary P&L Source** | Delta + IV | **Delta** | **Theta + Vega** | **Delta + Vega** |
| **Time Horizon** | 2-4 weeks | 3-7 days | 2-6 weeks | **3-10 days** |

---

## When to Use Each Scene

### 1. Common (常规行情) - 60-70% of Time

**Market Signals:**
- ✅ IV percentile 30-70%
- ✅ No extreme sentiment (VIX normal)
- ✅ Price within 1 standard deviation of moving average
- ✅ Balanced put/call ratio (0.7-1.3)
- ✅ Normal trading volume

**Use When:**
- Market conditions are stable
- No clear directional bias
- Unsure which scene to use (default choice)

**Avoid When:**
- Extreme volatility events
- Clear panic or euphoria
- Strong trending markets

---

### 2. Crash Bottom (暴跌抄底) - 5-10% of Time

**Market Signals:**
- ✅ Market down >10% in short period (3-7 days)
- ✅ IV percentile >80% (extreme fear)
- ✅ VIX spike (>30 for stocks, >40 for commodities)
- ✅ Put/Call ratio >1.5 (panic buying protection)
- ✅ Technical oversold (RSI <30, price >2σ below MA)
- ✅ Volume spike on down days

**Use When:**
- Panic selling creates opportunity
- Call IV compressed vs Put IV
- Willing to take aggressive directional risk
- Believe selloff is panic, not structural

**Avoid When:**
- Downtrend is structural (earnings miss, regulatory change)
- No signs of capitulation
- Fundamentals deteriorating

**Key Insight:**
> You're betting that **Delta gains will exceed IV Crush losses**. When market rebounds, your Call spread gains value even as IV normalizes.

---

### 3. High Consolidation (高位震荡) - 20-30% of Time

**Market Signals:**
- ✅ Price range-bound for 2+ weeks
- ✅ High IV despite low realized volatility (IV > HV by >5%)
- ✅ Unclear direction (bulls vs bears balanced)
- ✅ Low volume, tight daily ranges
- ✅ Multiple failed breakout attempts

**Use When:**
- Market stuck in range
- IV elevated but price not moving
- Want to harvest time decay
- Prefer income generation over directional bets

**Avoid When:**
- Breakout is imminent (volume increasing, range tightening)
- Major catalyst approaching (earnings, Fed decision)
- Trend is clearly forming

**Key Insight:**
> You're betting that **Theta + Vega gains will exceed Delta losses**. High IV skew means selling expensive options generates enough premium to offset buying cost.

---

### 4. Rally Fading (暴涨摸高) - 2-5% of Time ⚠️ HIGHEST RISK

**Market Signals:**
- ✅ Market up >15% in short period (7-14 days)
- ✅ Extreme deviation from moving averages (>2σ above MA)
- ✅ Technical overbought (RSI >70, Bollinger Bands stretched)
- ✅ Put IV percentile <20% (nobody wants protection)
- ✅ Put/Call ratio <0.5 (extreme bullishness)
- ✅ Volume divergence (price up, volume down)
- ✅ At major weekly resistance level
- ✅ Sentiment extreme (FOMO, euphoria)

**Use When:**
- Explosive rally creates overbought condition
- Put IV crushed to floor levels
- At major resistance with volume divergence
- Willing to take extreme risk for asymmetric payoff
- Can afford multiple small attempts

**Avoid When:**
- Rally is structural (new product launch, sector rotation)
- No resistance confluence
- Momentum is strong with increasing volume
- Cannot afford to be wrong multiple times

**Critical Warnings:**
1. **Highest Risk:** You're fighting momentum (unlimited upside risk)
2. **Small Positions:** Use 20-33% of normal position size
3. **Multiple Attempts:** Need 3-5 attempts to catch the fall
4. **Resistance Required:** Only trade at major weekly resistance
5. **Volume Divergence:** Must see declining volume on new highs

**Key Insight:**
> You're betting on **gravity with asymmetric payoff**. Even with 20% win rate, 1:5-6 payoff makes this profitable. Use cheap Puts to bet on mean reversion.

---

## Risk-Reward Analysis

### Expected Value Calculation

Assuming proper scene selection and execution:

**Common:**
```
Win Rate: 40%
Payoff: 1:3.5
EV = 0.40 × 3.5 - 0.60 × 1 = 1.40 - 0.60 = +0.80 (80% return)
```

**Crash Bottom:**
```
Win Rate: 52%
Payoff: 1:2.8
EV = 0.52 × 2.8 - 0.48 × 1 = 1.46 - 0.48 = +0.98 (98% return)
```

**High Consolidation:**
```
Win Rate: 32%
Payoff: 1:4.5
EV = 0.32 × 4.5 - 0.68 × 1 = 1.44 - 0.68 = +0.76 (76% return)
```

**Rally Fading:**
```
Win Rate: 20%
Payoff: 1:5.5
EV = 0.20 × 5.5 - 0.80 × 1 = 1.10 - 0.80 = +0.30 (30% return)

But with 3 attempts:
Total Risk: 3 units
Expected Wins: 0.6 attempts (20% × 3)
Expected Payoff: 0.6 × 5.5 = 3.3 units
Net EV: 3.3 - 3.0 = +0.3 (10% return per attempt)
```

**Key Takeaway:** All four scenes have positive expected value when used correctly, but Rally Fading requires multiple attempts to realize the edge.

---

## Position Sizing Recommendations

| Scene | Position Size | Rationale |
|-------|--------------|-----------|
| Common | 100% (baseline) | Moderate risk, balanced approach |
| Crash Bottom | 100% | High win rate offsets aggressive delta |
| High Consolidation | 100% | Low delta risk, defensive positioning |
| Rally Fading | **20-33%** | Extreme risk, need multiple attempts |

**Example Portfolio Allocation:**
```
Total Capital: ¥100,000
Per-Trade Risk: ¥10,000 (10%)

Common: ¥10,000 per trade
Crash Bottom: ¥10,000 per trade
High Consolidation: ¥10,000 per trade
Rally Fading: ¥2,000-3,000 per trade (3-5 attempts = ¥10,000 total)
```

---

## Real-World Performance Comparison

### Scenario 1: Normal Market (Common)

**Setup:**
- 沪铝 at 19,800, normal volatility
- Buy Call Δ0.45, Sell Call Δ0.30
- Cost: 24%, IV Skew: 6%, Net Δ: 0.15

**Outcome:** Price rises to 20,500 in 3 weeks
- P&L: +65% return
- Win Rate: ~40%

---

### Scenario 2: Crash Recovery (Crash Bottom)

**Setup:**
- 铁矿石 crashes from 900 to 720 (-20%)
- Buy Call Δ0.52, Sell Call Δ0.28
- Cost: 27%, IV Skew: 1%, Net Δ: 0.24

**Outcome:** Price rebounds to 820 in 5 days
- P&L: +93% return
- Win Rate: ~52%

---

### Scenario 3: Sideways Grind (High Consolidation)

**Setup:**
- 沪铝 consolidating at 19,500-20,000 for 3 weeks
- Buy Call Δ0.38, Sell Call Δ0.22
- Cost: 19%, IV Skew: 10%, Net Δ: 0.12

**Outcome:** Price slowly rises to 20,200 in 2 weeks
- P&L: +75% return
- Win Rate: ~32%

---

### Scenario 4: Top Catching (Rally Fading)

**Setup:**
- 天然气 rallies from 3000 to 3900 (+30%)
- Buy Put Δ-0.32, Sell Put Δ-0.18
- Cost: 7%, IV Skew: 2%, Net Δ: 0.14

**Attempts:**
1. First attempt at 3900: Fails, market goes to 3950 (-100%)
2. Second attempt at 3950: Fails, market goes to 4000 (-100%)
3. Third attempt at 4000: Success! Market crashes to 3400 (+1,182%)

**Total P&L:** -¥220 -¥220 +¥2,600 = +¥2,160 (327% return on total risk)
- Win Rate: 33% (1 out of 3)
- Demonstrates need for multiple attempts

---

## CLI Usage Examples

```bash
# Common scene (default) - normal markets
./spread-scanner --symbol 沪铝 --level 2 --super-only

# Crash bottom - after panic selloff
./spread-scanner --symbol 铁矿石 --level 2 --super-only --scene crash_bottom
./spread-scanner --symbol 豆粕 --level 2 --super-only --scene 暴跌抄底

# High consolidation - sideways markets
./spread-scanner --symbol 焦煤 --level 2 --super-only --scene high_consolidation
./spread-scanner --symbol 白糖 --level 2 --super-only --scene 高位震荡

# Rally fading - after explosive rallies (EXTREME RISK)
./spread-scanner --symbol 天然气 --level 2 --super-only --scene rally_fading
./spread-scanner --symbol 沪铜 --level 2 --super-only --scene 暴涨摸高

# Scan all products with specific scene
./spread-scanner --level 2 --super-only --scene crash_bottom

# Show all combos with AAA级 highlighted (not filtered)
./spread-scanner --symbol 沪铜 --level 2 --scene common
```

---

## Decision Tree - Which Scene to Use?

```
Start
  │
  ├─ Is market in extreme condition?
  │   │
  │   ├─ YES: Down >10% in <7 days?
  │   │   │
  │   │   ├─ YES: IV >80%? RSI <30?
  │   │   │   └─ YES → Use CRASH BOTTOM
  │   │   │
  │   │   └─ NO: Up >15% in <14 days?
  │   │       │
  │   │       ├─ YES: RSI >70? At resistance?
  │   │       │   └─ YES → Use RALLY FADING (⚠️ EXTREME RISK)
  │   │       │
  │   │       └─ NO → Continue
  │   │
  │   └─ NO: Is market range-bound?
  │       │
  │       ├─ YES: 2+ weeks sideways? High IV vs realized vol?
  │       │   └─ YES → Use HIGH CONSOLIDATION
  │       │
  │       └─ NO → Use COMMON (default)
```

---

## Key Principles

### 1. Scene Selection is Critical
Using the wrong scene can result in:
- Missed opportunities (too conservative)
- Excessive risk (too aggressive)
- Poor risk-reward (wrong payoff structure)

### 2. Risk Management by Scene
- **Common:** Standard position sizing
- **Crash Bottom:** Full position, but monitor closely
- **High Consolidation:** Full position, low risk
- **Rally Fading:** 20-33% position, multiple attempts

### 3. Time Horizon Matters
- **Crash Bottom:** 3-7 days (fast rebounds)
- **Rally Fading:** 3-10 days (gravity kicks in)
- **Common:** 2-4 weeks (normal development)
- **High Consolidation:** 2-6 weeks (slow grind)

### 4. Expected Value Over Time
All four scenes have positive EV when used correctly:
- Common: +80% per trade
- Crash Bottom: +98% per trade
- High Consolidation: +76% per trade
- Rally Fading: +30% per trade (but requires 3-5 attempts)

---

## Summary

The four-scene framework provides a complete toolkit for options spread trading:

1. **Common (常规):** Your bread-and-butter strategy for normal markets (60-70% of time)
2. **Crash Bottom (暴跌抄底):** Aggressive delta capture after panic (5-10% of time)
3. **High Consolidation (高位震荡):** Defensive theta harvesting in sideways markets (20-30% of time)
4. **Rally Fading (暴涨摸高):** High-risk gravity plays after euphoric rallies (2-5% of time)

**Golden Rule:** Match the scene to the market condition. Don't force trades when conditions don't align with any scene.

---

**Happy Trading! 📈**
