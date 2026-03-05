# Iron Condor Formula Audit & Enhancement

## Background

Based on professional options trading audit, the Iron Condor scanner's Credit-to-Width Ratio formula has been enhanced with three additional audit checks to ensure quality and risk management.

---

## Original Formula

**Credit-to-Width Ratio:**
```
credit_ratio = total_credit / max_wing_width
```

**Quality Levels:**
- Excellent (优秀): ≥ 40%
- Good (及格): ≥ 30%

**Issue:** This single metric doesn't catch hidden risks like:
1. High delta exposure (sacrificing win rate for premium)
2. Asymmetric wings (not a true iron condor)
3. Probability paradox (high credit but low win rate)

---

## Enhanced Formula System

### Three Audit Enhancements

#### 1. Probability Paradox Check (概率悖论检查)

**Formula:**
```
total_short_delta = |sell_call_delta| + |sell_put_delta|
```

**Risk:** High credit ratio often means tighter wings or strikes closer to current price, resulting in high delta exposure.

**Audit Standard:**
- Total Short Delta ≤ 0.30 (30%)
- If > 0.30: High probability of breach, sacrificing win rate for premium

**Example:**
```
Scenario A (Good):
- Sell Call Δ0.20, Sell Put Δ-0.20
- Total Short Delta = 0.40 > 0.30 ❌
- Credit Ratio = 42% (looks excellent)
- Reality: 40% combined breach probability - TOO RISKY

Scenario B (Better):
- Sell Call Δ0.15, Sell Put Δ-0.15
- Total Short Delta = 0.30 ≤ 0.30 ✅
- Credit Ratio = 35%
- Reality: 30% combined breach probability - ACCEPTABLE
```

---

#### 2. Wing Symmetry Check (翅膀对称性检查)

**Formula:**
```
wing_symmetry = min_wing_width / max_wing_width
```

**Risk:** Extremely asymmetric wings (e.g., Call wing 100 points, Put wing 20 points) means the strategy is really a vertical spread, not a true iron condor.

**Audit Standard:**
- Wing Symmetry ≥ 0.80 (80%)
- If < 0.80: Lopsided structure, biased directional exposure

**Example:**
```
Scenario A (Bad):
- Call Wing: 100 points
- Put Wing: 20 points
- Symmetry = 20/100 = 20% ❌
- Reality: This is a bull call spread with a token put wing

Scenario B (Good):
- Call Wing: 100 points
- Put Wing: 90 points
- Symmetry = 90/100 = 90% ✅
- Reality: True iron condor with balanced risk
```

---

#### 3. Quality Level System (质量等级体系)

**New 4-Level System:**

| Level | Name | Credit Ratio | Short Delta | Symmetry | Description |
|-------|------|--------------|-------------|----------|-------------|
| **1** | 完美 (Perfect) | ≥ 40% | ≤ 0.30 | ≥ 0.80 | Excellent credit with good risk control |
| **2** | 优秀 (Excellent) | ≥ 30% | ≤ 0.30 | ≥ 0.80 | Good credit with good risk control |
| **3** | 及格 (Good) | ≥ 30% | Any | Any | Meets credit baseline but has risk concerns |
| **4** | 勉强 (Marginal) | < 30% | Any | Any | Below professional baseline |

**Level 3 Sub-Categories:**
- "及格(高Delta风险)" - Credit ≥30% but Short Delta >0.30
- "及格(翅膀不对称)" - Credit ≥30% but Symmetry <0.80

---

## Complete Audit Criteria

### Perfect Iron Condor (Level 1 - 完美)

Must satisfy ALL FOUR criteria:
1. **Credit-to-Width Ratio ≥ 40%** - Excellent premium collection
2. **Total Short Delta ≤ 0.30** - Reasonable breach probability
3. **Wing Symmetry ≥ 0.80** - True iron condor structure
4. **Minimum Credit ≥ ¥1,000** - Meaningful profit potential

**Trading Logic:**
- Risk 60 to make 40 (1:0.67 risk-reward)
- ~30% combined breach probability
- Balanced structure
- Professional-grade opportunity

---

### Excellent Iron Condor (Level 2 - 优秀)

Must satisfy ALL FOUR criteria:
1. **Credit-to-Width Ratio ≥ 30%** - Good premium collection
2. **Total Short Delta ≤ 0.30** - Reasonable breach probability
3. **Wing Symmetry ≥ 0.80** - True iron condor structure
4. **Minimum Credit ≥ ¥1,000** - Meaningful profit potential

**Trading Logic:**
- Risk 70 to make 30 (1:0.43 risk-reward)
- ~30% combined breach probability
- Balanced structure
- Solid opportunity

---

### Good Iron Condor (Level 3 - 及格)

Must satisfy:
1. **Credit-to-Width Ratio ≥ 30%** - Meets baseline
2. **BUT** fails one or more risk checks:
   - Short Delta > 0.30 (high breach risk)
   - Symmetry < 0.80 (lopsided structure)

**Trading Logic:**
- Meets credit requirement
- Has identifiable risk concerns
- Requires careful monitoring
- Use smaller position size

---

### Marginal Iron Condor (Level 4 - 勉强)

- **Credit-to-Width Ratio < 30%** - Below professional baseline
- Not recommended for trading
- "Earning cabbage money while taking cocaine risk"

---

## CLI Parameters

### New Flags

```bash
--max-short-delta <FLOAT>    # Maximum total short delta (default: 0.30)
--min-symmetry <FLOAT>       # Minimum wing symmetry ratio (default: 0.80)
```

### Usage Examples

**Conservative (Strict Quality):**
```bash
./iron_condor_scanner --symbol 沪铝 \
  --min-credit-ratio 0.35 \
  --max-short-delta 0.25 \
  --min-symmetry 0.85
```

**Balanced (Default):**
```bash
./iron_condor_scanner --symbol 豆粕 \
  --min-credit-ratio 0.30 \
  --max-short-delta 0.30 \
  --min-symmetry 0.80
```

**Aggressive (More Opportunities):**
```bash
./iron_condor_scanner --symbol 焦煤 \
  --min-credit-ratio 0.28 \
  --max-short-delta 0.35 \
  --min-symmetry 0.75
```

---

## Real-World Example

### Scenario: 沪铝 Consolidating at 19,500-20,000

**Iron Condor A (Perfect - Level 1):**
```
Buy Call:  20500 @ 120 (Δ0.08, IV 24%)
Sell Call: 20000 @ 280 (Δ0.18, IV 28%)  ← Collect ¥1,400
Sell Put:  19000 @ 250 (Δ-0.12, IV 26%) ← Collect ¥1,250
Buy Put:   18500 @ 90  (Δ-0.05, IV 22%)

Audit Results:
✅ Credit Ratio: 42.0% (420/1000)
✅ Total Short Delta: 0.30 (0.18 + 0.12)
✅ Wing Symmetry: 100% (500/500)
✅ Quality Level: 1 (完美)

Total Credit: ¥2,100
Max Loss: ¥2,900
Risk-Reward: 1:0.72
```

**Iron Condor B (Good but Risky - Level 3):**
```
Buy Call:  20300 @ 180 (Δ0.12, IV 26%)
Sell Call: 20000 @ 320 (Δ0.25, IV 30%)  ← Collect ¥1,600
Sell Put:  19000 @ 280 (Δ-0.20, IV 28%) ← Collect ¥1,400
Buy Put:   18700 @ 120 (Δ-0.08, IV 24%)

Audit Results:
✅ Credit Ratio: 50.0% (500/1000) - Excellent!
❌ Total Short Delta: 0.45 (0.25 + 0.20) - TOO HIGH
✅ Wing Symmetry: 100% (300/300)
⚠️ Quality Level: 3 (及格-高Delta风险)

Total Credit: ¥3,000
Max Loss: ¥3,000
Risk-Reward: 1:1.0

Analysis: High credit ratio looks attractive, but 45% combined
breach probability means this is sacrificing win rate for premium.
Use smaller position size or skip.
```

---

## Summary

The enhanced Iron Condor formula system provides:

1. **Credit-to-Width Ratio** - Core profitability metric
2. **Total Short Delta** - Probability paradox protection
3. **Wing Symmetry** - Structure validation
4. **Quality Levels** - Clear risk categorization

**Result:** Professional-grade iron condor selection that balances premium collection with risk management.

---

**Key Principle:**
> "In iron condors, you're the casino operator. The 30% credit ratio ensures you're collecting enough 'house edge' to justify the risk. The delta and symmetry checks ensure you're not secretly running a lottery instead of a casino."

---

**Happy Trading! 🦅**
