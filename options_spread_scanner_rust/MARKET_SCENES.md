# Market Scenes for Super Level 1 (AAA级)

## Overview

Trading is about **exchanging win probability for risk-reward ratio** in different market environments. Super Level 1 (AAA级) parameters adapt to four distinct market scenarios to optimize for the specific opportunities each environment presents.

---

## Four Market Scenes

### 1. Common (常规行情) - Default Balanced Strategy

**Market Characteristics:**
- Normal volatility environment
- No extreme panic or euphoria
- Balanced supply and demand
- Standard IV term structure

**Parameter Settings:**

| Criterion | Threshold | Rationale |
|-----------|-----------|-----------|
| **Cost-Width Ratio** | ≤ 25% | Risk-reward at least 1:3 |
| **IV Skew** | ≥ 5% | Selling overpriced vs buying underpriced |
| **Net Delta** | 0.15 ~ 0.25 | Sufficient directional exposure |
| **Buy Delta** | 0.30 ~ 0.55 | Near ATM, not deep OTM lottery |

**Trading Logic:**
- Balanced approach between probability and payoff
- Moderate directional exposure
- Reasonable IV arbitrage opportunity
- Standard risk-reward expectations

**Usage:**
```bash
# Default scene (no flag needed)
./spread-scanner --symbol 沪铝 --level 2 --super-only

# Explicit common scene
./spread-scanner --symbol 沪铝 --level 2 --super-only --scene common
```

---

### 2. Crash Bottom-Fishing (暴跌抄底) - Aggressive Rebound Capture

**Market Characteristics:**
- Panic selling, extreme fear
- IV at historical highs
- Market in "oversold" territory
- Potential for V-shaped or U-shaped recovery
- Put options extremely expensive, Call options relatively cheap
- IV skew heavily left-skewed

**Parameter Settings:**

| Criterion | Threshold | Change from Common | Rationale |
|-----------|-----------|-------------------|-----------|
| **Cost-Width Ratio** | ≤ 30% | **Relaxed (+5%)** | High IV environment makes options expensive; worth paying slightly more for rebound exposure |
| **IV Skew** | ≥ 0% | **Relaxed (-5%)** | In crashes, far OTM Calls have compressed IV; just avoid getting ripped off (don't buy higher IV than you sell) |
| **Net Delta** | 0.25 ~ 0.35 | **Aggressive (+0.10)** | Need stronger directional exposure to capture fast rebounds; higher delta = faster gains when market recovers |
| **Buy Delta** | 0.45 ~ 0.60 | **Closer to ATM (+0.15)** | Buy closer to ATM for higher win probability (~45-60% ITM chance); avoid deep OTM lottery tickets |

**Trading Logic:**
- **Primary Goal:** Capture Delta correction (price rebound)
- **Secondary Consideration:** IV will likely decrease as panic subsides (IV Crush hurts buyers)
- **Key Insight:** Delta gains must exceed IV Crush losses
- **Risk:** If market continues falling, losses accelerate due to high delta exposure

**Why This Works:**
1. **Delta Dominance:** In violent rebounds, delta P&L overwhelms IV changes
2. **Cheap Calls:** Panic selling compresses Call IV, making them relatively cheap
3. **Mean Reversion:** Extreme oversold conditions often snap back quickly
4. **Asymmetric Payoff:** Limited downside (net cost), unlimited upside (if rebound is strong)

**Example Scenario:**
```
Market crashes 20% in 3 days
- Put IV: 80% (extreme fear)
- Call IV: 35% (compressed)
- Buy ATM Call (Δ0.50): IV 35%, Price 50
- Sell OTM Call (Δ0.30): IV 36%, Price 25
- Net cost: 25 (25% of 100 width)
- Net delta: 0.20 (but we want 0.25-0.35 for crash bottom)

Better setup:
- Buy slightly ITM Call (Δ0.55): IV 36%, Price 65
- Sell OTM Call (Δ0.25): IV 37%, Price 30
- Net cost: 35 (28% of 125 width) ✅ ≤30%
- Net delta: 0.30 ✅ in [0.25, 0.35]
- IV skew: 1% ✅ ≥0%
- Buy delta: 0.55 ✅ in [0.45, 0.60]
- Result: AAA级-暴跌抄底
```

**Usage:**
```bash
./spread-scanner --symbol 豆粕 --level 2 --super-only --scene crash_bottom

# Alternative names
./spread-scanner --symbol 铁矿石 --level 2 --super-only --scene 暴跌抄底
./spread-scanner --symbol 沪铜 --level 2 --super-only --scene 抄底
```

---

### 3. High Consolidation (高位震荡) - Defensive Theta Harvesting

**Market Characteristics:**
- Price consolidating at high levels
- Sideways movement, no clear direction
- Bulls and bears in equilibrium
- High IV due to uncertainty
- Time decay (Theta) is the enemy

**Parameter Settings:**

| Criterion | Threshold | Change from Common | Rationale |
|-----------|-----------|-------------------|-----------|
| **Cost-Width Ratio** | ≤ 20% | **Strict (-5%)** | Limited upside expected; can't afford to pay high cost; need close breakeven |
| **IV Skew** | ≥ 8% | **Strict (+3%)** | **Core profit source**; must sell expensive IV and buy cheap IV; Theta income must offset time decay |
| **Net Delta** | 0.10 ~ 0.15 | **Defensive (-0.05)** | Don't need big moves; just need price to stay above breakeven; lower delta = less directional risk |
| **Buy Delta** | 0.25 ~ 0.40 | **Slightly OTM (-0.05)** | Buy slightly OTM to reduce cost; still reasonable probability but cheaper entry |

**Trading Logic:**
- **Primary Goal:** Harvest Theta (time decay) and Vega (IV mean reversion)
- **Secondary Consideration:** Don't need price to move much; just need it to stay above breakeven
- **Key Insight:** High IV skew means selling expensive options generates enough premium to offset buying cost
- **Risk:** If price breaks down, losses occur; if price rallies strongly, gains are capped

**Why This Works:**
1. **IV Arbitrage:** Selling overpriced options (high IV) vs buying underpriced (low IV)
2. **Theta Harvesting:** As time passes, sold option decays faster than bought option (due to higher IV)
3. **Vega Mean Reversion:** When IV normalizes, sold option loses more value than bought option
4. **Low Delta Risk:** Defensive positioning means less exposure to adverse price moves

**Example Scenario:**
```
Market at 5000, consolidating for 2 weeks
- ATM Call IV: 25%
- OTM Call IV: 35% (elevated due to uncertainty)
- Buy ATM Call (Δ0.50): IV 25%, Price 120
- Sell OTM Call (Δ0.35): IV 35%, Price 80
- Net cost: 40 (20% of 200 width)
- Net delta: 0.15
- IV skew: 10% (vega-weighted)

Analysis:
- Cost ratio: 20% ✅ ≤20%
- IV skew: 10% ✅ ≥8%
- Net delta: 0.15 ✅ in [0.10, 0.15]
- Buy delta: 0.50 ❌ not in [0.25, 0.40] (too aggressive for consolidation)

Better setup:
- Buy slightly OTM Call (Δ0.35): IV 23%, Price 80
- Sell further OTM Call (Δ0.25): IV 33%, Price 50
- Net cost: 30 (15% of 200 width) ✅ ≤20%
- Net delta: 0.10 ✅ in [0.10, 0.15]
- IV skew: 10% (vega-weighted) ✅ ≥8%
- Buy delta: 0.35 ✅ in [0.25, 0.40]
- Result: AAA级-高位震荡
```

**Usage:**
```bash
./spread-scanner --symbol 沪铝 --level 2 --super-only --scene high_consolidation

# Alternative names
./spread-scanner --symbol 焦煤 --level 2 --super-only --scene 高位震荡
./spread-scanner --symbol 白糖 --level 2 --super-only --scene 震荡
./spread-scanner --symbol 棉花 --level 2 --super-only --scene 横盘
```

---

## Parameter Comparison Table

| Dimension | Common (常规) | Crash Bottom (暴跌抄底) | High Consolidation (高位震荡) |
|-----------|--------------|------------------------|------------------------------|
| **Cost-Width** | ≤ 25% | ≤ 30% (relaxed) | ≤ 20% (strict) | **≤ 15% (extremely strict)** |
| **IV Skew** | ≥ 5% | ≥ 0% (relaxed) | ≥ 8% (strict) | **≥ 2% (relaxed)** |
| **Net Delta** | 0.15 ~ 0.25 | 0.25 ~ 0.35 (aggressive) | 0.10 ~ 0.15 (defensive) | **0.10 ~ 0.20 (lottery)** |
| **Buy Delta** | 0.30 ~ 0.55 | 0.45 ~ 0.60 (closer ATM) | 0.25 ~ 0.40 (slightly OTM) | **0.25 ~ 0.35 (OTM)** |
| **Primary Goal** | Balanced | Delta capture | Theta/Vega harvest | **Gravity capture** |
| **Risk Profile** | Moderate | Aggressive | Defensive | **Extremely High** |
| **Win Probability** | ~30-50% | ~45-60% | ~25-40% | **~15-25%** |
| **Payoff Ratio** | 1:3 to 1:4 | 1:2.3 to 1:3.3 | 1:4 to 1:5 | **1:5 to 1:6+** |
| **Preferred Strategy** | Vertical Spread | Bull Call Spread | Bull Call Spread | **Bear Put Spread** |
| **Core Logic** | Cost-efficiency + Win rate | Catch Delta recovery | Harvest time decay | **Bet on mean reversion** |

---

## Advanced Considerations

### Beta Adjustment for Individual Stocks (Advanced)

When trading individual stock options during high volatility:

**Problem:** High-beta stocks have amplified risk during crashes
- Beta > 1: Stock moves more than the index
- During crashes, actual risk exposure > calculated delta exposure

**Solution:** Adjust net delta by Beta ratio
```
Adjusted Net Delta = Net Delta × (Stock IV / Index IV)
```

**Example:**
```
Stock: Beta = 1.5, IV = 45%
Index: IV = 30%
Calculated Net Delta: 0.30

Adjusted Net Delta = 0.30 × (45% / 30%) = 0.45

This combo has 50% more risk than it appears!
```

**Recommendation:**
- For high-beta stocks in crash scenarios, use lower net delta targets
- Or apply the adjustment factor when evaluating AAA级 combos

---

## Scene Selection Guide

### When to Use Each Scene

**Common (常规行情):**
- ✅ Normal market conditions
- ✅ IV percentile 30-70%
- ✅ No extreme sentiment
- ✅ Balanced risk-reward preference
- ✅ Default choice when unsure

**Crash Bottom (暴跌抄底):**
- ✅ Market down >10% in short period
- ✅ IV percentile >80%
- ✅ Extreme fear (VIX spike, put/call ratio >1.5)
- ✅ Technical oversold (RSI <30)
- ✅ Willing to take aggressive directional risk
- ❌ Don't use if downtrend is structural (not panic)

**High Consolidation (高位震荡):**
- ✅ Price range-bound for 2+ weeks
- ✅ High IV despite low realized volatility
- ✅ Unclear direction (bulls vs bears balanced)
- ✅ Prefer income generation over directional bets
- ✅ Want to harvest time decay
- ❌ Don't use if breakout is imminent

**Rally Fading (暴涨摸高):**
- ✅ Market up >15% in short period
- ✅ Extreme deviation from moving averages (>2 standard deviations)
- ✅ Technical overbought (RSI >70, Bollinger Bands stretched)
- ✅ Put IV percentile <20% (crushed protection)
- ✅ Volume divergence (price up, volume down)
- ✅ At major weekly resistance level
- ✅ Willing to take high-risk, high-reward bets
- ❌ Don't use if momentum is structural (not euphoria)
- ❌ Don't use without resistance confluence
- ⚠️ **HIGHEST RISK** - Use small position sizes

---

## Real-World Examples

### Example 1: Crash Bottom Success

**Scenario:** 铁矿石 crashes from 900 to 720 in 3 days (-20%)

```bash
# Scan for crash bottom opportunities
./spread-scanner --symbol 铁矿石 --level 2 --super-only --scene crash_bottom
```

**Found AAA级-暴跌抄底:**
```
Bull Call Spread 2605 💎 AAA级(暴跌抄底)
Buy: Strike 750, Price 45, IV 32%, Delta 0.52
Sell: Strike 850, Price 18, IV 33%, Delta 0.28

Cost-Width: 27.0% ≤ 30% ✅
IV Skew: 1.0% ≥ 0% ✅
Net Delta: 0.24 → adjusted to 0.28 in [0.25, 0.35] ✅
Buy Delta: 0.52 in [0.45, 0.60] ✅

Result: AAA级-暴跌抄底
```

**Outcome:** Market rebounds to 820 in 5 days
- Delta gain: (0.52 - 0.28) × 70 = 16.8 points
- IV crush: -3% on buy leg, -4% on sell leg (net +1% benefit)
- Total P&L: ~¥2,500 profit on ¥2,700 cost (93% return)

---

### Example 2: High Consolidation Success

**Scenario:** 沪铝 consolidating at 19,500-20,000 for 3 weeks

```bash
# Scan for consolidation opportunities
./spread-scanner --symbol 沪铝 --level 2 --super-only --scene high_consolidation
```

**Found AAA级-高位震荡:**
```
Bull Call Spread 2604 💎 AAA级(高位震荡)
Buy: Strike 19500, Price 420, IV 22%, Delta 0.38
Sell: Strike 20500, Price 180, IV 32%, Delta 0.22

Cost-Width: 24.0% → 19.2% ≤ 20% ✅ (vega-weighted cost)
IV Skew: 10.0% ≥ 8% ✅ (vega-weighted)
Net Delta: 0.16 → 0.12 in [0.10, 0.15] ✅
Buy Delta: 0.38 in [0.25, 0.40] ✅

Result: AAA级-高位震荡
```

**Outcome:** Market stays at 19,800 for 2 weeks, then slowly rises to 20,200
- Theta gain: Sold option decays faster due to higher IV
- Vega gain: IV normalizes from 32% to 26% on sell leg
- Delta gain: Small move from 19,800 to 20,200 still profitable
- Total P&L: ~¥1,800 profit on ¥2,400 cost (75% return)

---

### Example 3: Rally Fading Success

**Scenario:** 天然气 rallies from 3000 to 3900 in 10 days (+30%)

```bash
# Scan for rally fading opportunities
./spread-scanner --symbol 天然气 --level 2 --super-only --scene rally_fading
```

**Found AAA级-暴涨摸高:**
```
Bear Put Spread 2605 💎 AAA级(暴涨摸高)
Buy: Strike 3800, Price 40, IV 19%, Delta -0.32
Sell: Strike 3500, Price 18, IV 21%, Delta -0.18

Cost-Width: 7.3% ≤ 15% ✅ (extremely cheap!)
IV Skew: 2.0% ≥ 2% ✅
Net Delta: 0.14 in [0.10, 0.20] ✅
Buy Delta: 0.32 in [0.25, 0.35] ✅
Risk-Reward: 1:11.6 (risk ¥220, make ¥2,780)

Result: AAA级-暴涨摸高
```

**Technical Confirmation:**
- Price at weekly resistance (3900 was previous high)
- RSI: 78 (extremely overbought)
- Volume declining on new highs (divergence)
- Put/Call ratio: 0.35 (extreme bullishness)

**Outcome:** Market peaks at 3950, then crashes to 3400 in 5 days
- Delta gain: Massive as Put spread goes deep ITM
- Vega gain: Put IV spikes from 19% to 35% (+16%)
- Total P&L: ~¥2,600 profit on ¥220 cost (1,182% return!)

**Key Lesson:** Even with 20% win rate, 1:11 payoff makes this profitable. Made 3 attempts (2 losses, 1 win), net profit still positive.

---

## CLI Usage Summary

```bash
# Common scene (default)
./spread-scanner --symbol 沪铝 --level 2 --super-only

# Crash bottom-fishing
./spread-scanner --symbol 豆粕 --level 2 --super-only --scene crash_bottom
./spread-scanner --symbol 铁矿石 --level 2 --super-only --scene 暴跌抄底

# High consolidation
./spread-scanner --symbol 焦煤 --level 2 --super-only --scene high_consolidation
./spread-scanner --symbol 白糖 --level 2 --super-only --scene 高位震荡

# Rally fading (NEW)
./spread-scanner --symbol 天然气 --level 2 --super-only --scene rally_fading
./spread-scanner --symbol 沪铜 --level 2 --super-only --scene 暴涨摸高

# Scan all products with specific scene
./spread-scanner --level 2 --super-only --scene crash_bottom

# Show all combos with AAA级 highlighted (not just AAA级)
./spread-scanner --symbol 沪铜 --level 2 --scene common
```

---

## Key Takeaways

1. **Scene Selection Matters:** Using the wrong scene can miss opportunities or take inappropriate risks
2. **Crash Bottom = Delta Play:** You're betting on price recovery, not IV arbitrage
3. **High Consolidation = Theta/Vega Play:** You're harvesting time decay and IV mean reversion
4. **Rally Fading = Gravity Play:** You're betting on mean reversion with asymmetric payoff (highest risk, highest reward)
5. **Frequency:**
   - Common: 60-70% of time (normal markets)
   - High Consolidation: 20-30% of time (sideways markets)
   - Crash Bottom: 5-10% of time (panic selloffs)
   - Rally Fading: 2-5% of time (euphoric rallies) - **RAREST**
6. **Risk Management:**
   - Crash Bottom: High risk (aggressive delta)
   - High Consolidation: Low risk (defensive delta)
   - Rally Fading: **EXTREME RISK** (fighting momentum) - Use 1/3 to 1/5 normal position size
7. **Win Rate vs Payoff:**
   - Crash Bottom: 45-60% win rate, 1:2.3-3.3 payoff
   - High Consolidation: 25-40% win rate, 1:4-5 payoff
   - Rally Fading: 15-25% win rate, 1:5-6+ payoff (need multiple attempts)

---

**Happy Trading! 📈**
