# Formula Reference Card

Quick reference for understanding formula outputs in the HTML report.

---

## Formula 1: Cost-Width Ratio (成本宽度比)

### What It Measures
Cost efficiency of the spread: `net_cost / width`

### Level Requirements

| Level | Cost Ratio | Net Delta | Label Example |
|-------|------------|-----------|---------------|
| 1 | ≤20% | ≥0.15 | `≤20% (15.0%) Δ0.20` ✅ |
| 2 | ≤33% | - | `≤33% (28.0%)` |
| 2* | ≤20% | <0.15 | `≤20% (12.0%) 低Δ0.08` ⚠️ |
| 3 | ≤40% | - | `≤40% (35.0%)` |
| 4 | >40% | - | `>40% (55.0%)` |

*Downgraded from Level 1 due to low probability

### How to Read
```
≤20% (15.0%) Δ0.20
  │      │      └─ Net delta (directional exposure)
  │      └─ Actual cost ratio
  └─ Level threshold
```

### Red Flags
- ⚠️ `低Δ` = Lottery ticket (low win probability)
- ❌ Cost ratio >33% = Too expensive

---

## Formula 2: IV Skew Arbitrage (IV偏度套利)

### What It Measures
Vega-weighted IV advantage: `(sell_vega × sell_iv - buy_vega × buy_iv) / total_vega`

### Level Requirements

| Level | IV Advantage | Label Example |
|-------|--------------|---------------|
| 1 | >8% | `>8% (+10.5%) Vega加权` ✅ |
| 1 | >8% | `>8% (+9.2%)` ✅ (no vega data) |
| 2 | >4% | `>4% (+5.8%) Vega加权` |
| 3 | >0% | `>0% (+2.1%)` |
| 4 | ≤0% | `≤0% (-3.5%)` ❌ |

### How to Read
```
>8% (+10.5%) Vega加权
 │     │        └─ Vega-weighted calculation used
 │     └─ Actual IV advantage
 └─ Level threshold
```

### Red Flags
- ⚠️ No "Vega加权" label = Raw IV (less accurate)
- ❌ Negative value = Buying more expensive than selling

### Important Note
⚠️ **This formula is for VERTICAL spreads only (same expiry date)**
Calendar spreads have natural IV term structure and should not use this formula.

---

## Formula 3: Delta Combo (Delta胜率搭配)

### What It Measures
Net directional exposure: `|buy_delta| - |sell_delta|`

### Level Requirements

| Level | Net Delta | Buy Delta | Sell Delta | Label Example |
|-------|-----------|-----------|------------|---------------|
| 1 | 0.15~0.25 | ≥0.25 | ≥0.15 | `0.15~0.25 (0.20) 买Δ0.50 卖Δ0.30` ✅ |
| 2* | 0.15~0.25 | <0.25 | - | `0.15~0.25 (0.20) 深虚Δ0.22` ⚠️ |
| 2* | 0.15~0.25 | - | <0.15 | `0.15~0.25 (0.20) 卖腿过虚Δ0.10` ⚠️ |
| 2 | 0.10~0.35 | - | ≥0.10 | `0.10~0.35 (0.30) 买Δ0.45 卖Δ0.15` |
| 3* | 0.10~0.35 | - | <0.10 | `0.10~0.35 (0.30) 卖腿极虚Δ0.05` ⚠️ |
| 3 | >0 | - | - | `>0 (0.50) 买Δ0.80 卖Δ0.30` |
| 4 | ≤0 | - | - | `≤0 (-0.10) 买Δ0.20 卖Δ0.30` ❌ |

*Downgraded due to quality issues

### How to Read
```
0.15~0.25 (0.20) 买Δ0.50 卖Δ0.30
    │       │       │       └─ Sell leg delta
    │       │       └─ Buy leg delta
    │       └─ Actual net delta
    └─ Level threshold range
```

### Red Flags
- ⚠️ `深虚` = Deep OTM buy leg (low win probability)
- ⚠️ `卖腿过虚` = Sell leg too OTM (minimal premium)
- ⚠️ `卖腿极虚` = Sell leg extremely OTM (almost no premium)
- ❌ Negative net delta = Wrong direction

---

## Combo Quality Patterns

### 🌟 Perfect Triple Lock (Rare!)
```
Formula 1: ≤20% (15.0%) Δ0.20 - Level 1 ✅
Formula 2: >8% (+10.5%) Vega加权 - Level 1 ✅
Formula 3: 0.15~0.25 (0.20) 买Δ0.50 卖Δ0.30 - Level 1 ✅
Risk-Reward: 5.67
```
**Interpretation:** Exceptional opportunity. All three formulas agree.

---

### ✅ Good Cost, Weak IV
```
Formula 1: ≤20% (18.0%) Δ0.22 - Level 1 ✅
Formula 2: >0% (+2.1%) - Level 3 ⚠️
Formula 3: 0.15~0.25 (0.18) 买Δ0.40 卖Δ0.22 - Level 1 ✅
Risk-Reward: 4.56
```
**Interpretation:** Good cost and probability, but not capturing much IV premium. Still tradeable.

---

### ⚠️ High IV, Deep OTM (Lottery Ticket)
```
Formula 1: ≤20% (12.0%) 低Δ0.08 - Level 2 ⚠️
Formula 2: >8% (+11.2%) - Level 1 ✅
Formula 3: 0.15~0.25 (0.18) 深虚Δ0.20 - Level 2 ⚠️
Risk-Reward: 7.33
```
**Interpretation:** High IV advantage but low win probability. Avoid unless you want high-risk trades.

---

### ⚠️ Selling Too Far OTM
```
Formula 1: ≤20% (19.0%) Δ0.25 - Level 1 ✅
Formula 2: >4% (+5.8%) - Level 2 ✅
Formula 3: 0.15~0.25 (0.20) 卖腿过虚Δ0.12 - Level 2 ⚠️
Risk-Reward: 4.11
```
**Interpretation:** Good cost and IV, but selling too far OTM captures minimal premium. Consider tighter spread.

---

## Decision Matrix

### When to Trade

| Pattern | Formula 1 | Formula 2 | Formula 3 | Action |
|---------|-----------|-----------|-----------|--------|
| Perfect | Level 1 ✅ | Level 1 ✅ | Level 1 ✅ | **Strong Buy** |
| Excellent | Level 1 ✅ | Level 1-2 | Level 1-2 | **Buy** |
| Good | Level 1-2 | Level 2-3 | Level 1-2 | **Consider** |
| Marginal | Level 2-3 | Level 3-4 | Level 2-3 | **Caution** |
| Poor | Level 3-4 | Level 4 | Level 3-4 | **Avoid** |

### When to Avoid

❌ **Avoid if ANY of these:**
- Formula 1 has "低Δ" label (lottery ticket)
- Formula 2 is negative (buying more expensive than selling)
- Formula 3 has "深虚" or "卖腿极虚" label (minimal probability/premium)
- Risk-reward ratio < 2.0
- Max profit < ¥1000

---

## Quick Checklist

Before trading a combo, verify:

- [ ] At least one formula is Level 1
- [ ] No "低Δ", "深虚", or "卖腿极虚" labels
- [ ] Risk-reward ratio ≥ 3.0
- [ ] Max profit ≥ ¥2000
- [ ] Both legs have reasonable volume (check in trading platform)
- [ ] Bid-ask spread is acceptable (check in trading platform)
- [ ] Understand the directional bias (Bull Call or Bear Put)
- [ ] Have a plan for exit (profit target and stop loss)

---

## Glossary

| Term | Meaning |
|------|---------|
| **Net Delta** | `|buy_delta| - |sell_delta|` - Directional exposure of the spread |
| **Cost Ratio** | `net_cost / width` - Cost efficiency (lower is better) |
| **IV Skew** | `sell_iv - buy_iv` - IV advantage (higher is better) |
| **Vega加权** | Vega-weighted calculation (more accurate than raw IV) |
| **低Δ** | Low net delta - lottery ticket with low win probability |
| **深虚** | Deep OTM buy leg - low win probability |
| **卖腿过虚** | Sell leg too OTM - minimal premium capture |
| **卖腿极虚** | Sell leg extremely OTM - almost no premium |
| **ATM** | At-the-money - strike near current price |
| **OTM** | Out-of-the-money - strike away from current price |
| **ITM** | In-the-money - strike favorable to current price |

---

## Win Probability Estimates

Based on delta values:

| Buy Delta | Approximate ITM Probability |
|-----------|----------------------------|
| 0.80 | ~80% (deep ITM) |
| 0.60 | ~60% (ATM) |
| 0.50 | ~50% (ATM) |
| 0.40 | ~40% (slightly OTM) |
| 0.30 | ~30% (OTM) |
| 0.25 | ~25% (OTM) |
| 0.20 | ~20% (deep OTM) |
| 0.15 | ~15% (deep OTM) |
| 0.10 | ~10% (very deep OTM) |
| 0.05 | ~5% (extremely OTM) |

**Note:** These are rough estimates. Actual probability depends on volatility, time to expiry, and other factors.

---

## Common Questions

### Q: Why is Level 1 so rare?
**A:** By design. Level 1 represents exceptional quality where all filters are met. Most good trades are Level 1-2 on one or two formulas.

### Q: What if a combo is Level 1 on Formula 1 but Level 3 on Formula 2?
**A:** This means the spread is cost-efficient but not capturing much IV premium. It's still tradeable if you believe in the directional move.

### Q: Should I avoid all combos with downgrade labels?
**A:** Not necessarily. Understand what the label means:
- "低Δ" = Lottery ticket (avoid unless you want high risk)
- "深虚" = Low probability (avoid unless you want high risk)
- "卖腿过虚" = Minimal premium (consider tighter spread)

### Q: What's the difference between "Vega加权" and no label?
**A:** "Vega加权" means vega-weighted calculation was used (more accurate). No label means raw IV difference (fallback when vega unavailable).

### Q: Can I use Formula 2 for calendar spreads?
**A:** No! Formula 2 is for VERTICAL spreads only (same expiry). Calendar spreads have natural IV term structure.

---

## Tips for Success

1. **Start with Level 2** - Level 1 is very strict
2. **Check Multiple Formulas** - Level 1 on 2+ formulas = highest quality
3. **Watch Downgrade Labels** - Understand the trade-offs
4. **Verify Liquidity** - Check bid-ask spreads in your platform
5. **Diversify** - Don't put all capital in one product
6. **Use Risk-Reward Tab** - Tab 2 shows best opportunities across all products
7. **Adjust Filters** - Match filters to your risk tolerance
8. **Have a Plan** - Know your profit target and stop loss before entering

---

**Remember:** The scanner finds opportunities, but YOU make the trading decisions. Always verify in your trading platform and understand the risks.

Happy Trading! 📈
