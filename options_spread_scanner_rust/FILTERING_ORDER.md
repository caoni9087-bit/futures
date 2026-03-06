# Filtering Order & Logic

This document explains the exact order in which filters are applied in the scanner.

---

## Complete Filtering Pipeline

The scanner applies filters in a specific order to maximize efficiency and provide clear feedback. Here's the complete pipeline:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         FILTERING PIPELINE                                  │
└─────────────────────────────────────────────────────────────────────────────┘

1. API Fetch
   ↓ Fetch all options from eastmoney.com API
   ↓ Result: ~400-500 raw options per product
   
2. ⚡ PRE-SCAN FILTER: Volume (Individual Options)
   ↓ Filter: option.volume >= min_vol (default: 100)
   ↓ Purpose: Remove illiquid individual options BEFORE pairing
   ↓ Efficiency: Reduces pairing combinations dramatically
   ↓ Example: 500 options → 100 options (80% reduction)
   
3. Month Filter
   ↓ Filter: Keep only first N months (default: 1)
   ↓ Purpose: Focus on near-term expirations
   
4. 🔍 SCANNER: Generate All Possible Pairs
   ↓ For each month:
   ↓   - Bull Call Spreads: All (buy_low, sell_high) call pairs
   ↓   - Bear Put Spreads: All (buy_high, sell_low) put pairs
   ↓ Result: ~100-1000 candidate combos
   
5. 🎯 FORMULA EVALUATION (During Pairing)
   ↓ For each pair, calculate:
   ↓   - Formula 1: Cost-Width Ratio + Delta Filter
   ↓   - Formula 2: IV Skew (vega-weighted)
   ↓   - Formula 3: Delta Combo + Quality Filters
   ↓   - Super Level 1: Check all 4 criteria
   ↓ Filter: level <= max_level (default: 2)
   ↓ Result: ~50-200 combos that pass level filter
   
6. 📊 POST-SCAN FILTERS (Applied in Order)
   ↓
   ├─ 6a. Min Delta Filter (Per Leg)
   │  ↓ Filter: |buy_delta| >= min_delta AND |sell_delta| >= min_delta
   │  ↓ Default: 0.05
   │  ↓ Purpose: Remove combos with extremely low delta legs
   │  ↓ Example: Filters out delta < 0.05 (probability < 5%)
   │
   ├─ 6b. Combo Liquidity Filter
   │  ↓ Filter: min(buy_vol, sell_vol) >= min_vol
   │  ↓         AND max(buy_vol, sell_vol) >= min_vol * 10
   │  ↓ Default: min_vol = 100
   │  ↓ Purpose: Ensure BOTH legs have sufficient liquidity
   │  ↓ Logic: Weaker leg must have 100+, stronger leg must have 1000+
   │  ↓ Example: Buy vol 150, Sell vol 1200 → PASS ✅
   │  ↓          Buy vol 80, Sell vol 1500 → FAIL ❌ (min leg too low)
   │  ↓          Buy vol 150, Sell vol 800 → FAIL ❌ (max leg too low)
   │
   ├─ 6c. Risk-Reward Filter
   │  ↓ Filter: risk_reward >= min_rr
   │  ↓ Default: 3.0
   │  ↓ Purpose: Ensure favorable risk-reward ratio
   │  ↓ Example: Max profit ¥3000, Net cost ¥1000 → RR = 3.0 ✅
   │
   ├─ 6d. Min Profit Filter
   │  ↓ Filter: max_profit_money >= min_profit
   │  ↓ Default: ¥2000
   │  ↓ Purpose: Ensure meaningful profit potential
   │  ↓ Example: Max profit ¥2500 → PASS ✅
   │
   └─ 6e. Super Level 1 Filter (Optional)
      ↓ Filter: is_super_level1 == true
      ↓ Flag: --super-only
      ↓ Purpose: Show only AAA级 combos
      ↓ Applied LAST to show accurate filtering stats
      
7. ✅ FINAL RESULT
   ↓ Result: ~5-50 high-quality combos
   ↓ Display: Console output + HTML report
```

---

## Why This Order?

### 1. Volume Filter FIRST (Pre-Scan)
**Applied to:** Individual options BEFORE pairing

**Why first:**
- **Efficiency**: Reduces pairing combinations exponentially
- **Example**: 500 options → 100 options = 250,000 pairs → 10,000 pairs (96% reduction)
- **Speed**: Scanning 10,000 pairs is 25x faster than 250,000 pairs

**Logic:**
```rust
// Line 103-115 in scanner.rs
if cli.min_vol > 0.0 {
    filtered = all_options.filter(|o| o.volume >= cli.min_vol)
}
```

---

### 2. Formula Evaluation DURING Pairing
**Applied to:** Each pair as it's generated

**Why during:**
- **Efficiency**: Reject bad combos immediately, don't store them
- **Memory**: Only store combos that pass level filter
- **Logic**: If level > max_level, return None (don't create combo)

**What's evaluated:**
- Formula 1: Cost-Width Ratio + Net Delta ≥ 0.15
- Formula 2: IV Skew (vega-weighted if available)
- Formula 3: Delta Combo + Buy/Sell Delta quality filters
- Super Level 1: All 4 criteria checked and stored in combo

**Code:**
```rust
// In scanner.rs check_pair()
let (value, level, desc) = calc_formula(...);
if level > max_level {
    return None;  // Reject immediately
}

// Check Super Level 1
let (is_super_level1, super_level1_desc) = check_super_level1(...);

// Create combo with all info
Some(SpreadCombo { ... })
```

---

### 3. Post-Scan Filters AFTER Pairing
**Applied to:** Completed combos in specific order

**Why after:**
- **Flexibility**: User can adjust filters without re-scanning
- **Transparency**: Show how many combos filtered at each step
- **Efficiency**: These are cheap filters (simple comparisons)

**Order matters:**
1. **Min Delta** - Cheapest check (simple comparison)
2. **Combo Liquidity** - Slightly more complex (min/max calculation)
3. **Risk-Reward** - Requires enum matching
4. **Min Profit** - Simple comparison
5. **Super Level 1** - Last because it's most selective

---

## Filter Interaction Examples

### Example 1: Conservative Scan
```bash
./target/release/spread-scanner --symbol 沪铝 --level 1 \
  --min-vol 200 --min-delta 0.10 --min-rr 5.0 --min-profit 5000
```

**Pipeline:**
```
1. Fetch: 458 options
2. Volume filter (≥200): 458 → 120 options (338 filtered)
3. Month filter: 120 → 120 options (same month)
4. Generate pairs: ~1,000 candidate combos
5. Formula eval (level ≤1): 1,000 → 25 combos (975 filtered)
6a. Min delta (≥0.10): 25 → 20 combos (5 filtered)
6b. Liquidity (min≥200, max≥2000): 20 → 18 combos (2 filtered)
6c. Risk-reward (≥5.0): 18 → 8 combos (10 filtered)
6d. Min profit (≥¥5000): 8 → 5 combos (3 filtered)
✅ Final: 5 combos
```

---

### Example 2: AAA级 Hunt
```bash
./target/release/spread-scanner --symbol 豆粕 --level 2 --super-only
```

**Pipeline:**
```
1. Fetch: 170 options
2. Volume filter (≥100): 170 → 42 options (128 filtered)
3. Month filter: 42 → 23 options (keep 1 month)
4. Generate pairs: ~200 candidate combos
5. Formula eval (level ≤2): 200 → 50 combos (150 filtered)
   - Super Level 1 checked for ALL combos
   - is_super_level1 field set to true/false
6a. Min delta (≥0.05): 50 → 33 combos (17 filtered)
6b. Liquidity: 33 → 31 combos (2 filtered)
6c. Risk-reward (≥3.0): 31 → 11 combos (20 filtered)
6d. Min profit (≥¥2000): 11 → 7 combos (4 filtered)
6e. Super Level 1 only: 7 → 3 combos (4 filtered, "未达AAA级")
✅ Final: 3 AAA级 combos
```

**Note:** Super Level 1 is checked during pairing (step 5) but filtered at the end (step 6e). This allows showing "X combos因未达AAA级被过滤" message.

---

### Example 3: Aggressive Scan
```bash
./target/release/spread-scanner --symbol 铁矿石 --level 3 \
  --min-vol 50 --min-delta 0.03 --min-rr 2.0 --min-profit 1000
```

**Pipeline:**
```
1. Fetch: 380 options
2. Volume filter (≥50): 380 → 180 options (200 filtered)
3. Month filter: 180 → 180 options (same month)
4. Generate pairs: ~5,000 candidate combos
5. Formula eval (level ≤3): 5,000 → 300 combos (4,700 filtered)
6a. Min delta (≥0.03): 300 → 280 combos (20 filtered)
6b. Liquidity (min≥50, max≥500): 280 → 250 combos (30 filtered)
6c. Risk-reward (≥2.0): 250 → 180 combos (70 filtered)
6d. Min profit (≥¥1000): 180 → 150 combos (30 filtered)
✅ Final: 150 combos (including ~5-10 AAA级)
```

---

## Key Insights

### 1. Two-Stage Volume Filtering

**Stage 1: Individual Options (Pre-Scan)**
- Filter: `option.volume >= min_vol`
- Purpose: Remove illiquid options before pairing
- Impact: Reduces pairing combinations exponentially

**Stage 2: Combo Liquidity (Post-Scan)**
- Filter: `min_leg >= min_vol AND max_leg >= min_vol * 10`
- Purpose: Ensure BOTH legs have sufficient liquidity
- Impact: Removes combos where one leg is illiquid

**Why both?**
- Stage 1 is for efficiency (reduce pairing)
- Stage 2 is for quality (ensure balanced liquidity)

**Example:**
```
Option A: volume = 150
Option B: volume = 80
Option C: volume = 1500

Stage 1 (min_vol=100):
  A: 150 ≥ 100 ✅ KEEP
  B: 80 < 100 ❌ REMOVE
  C: 1500 ≥ 100 ✅ KEEP

Stage 2 (combo A+C):
  min(150, 1500) = 150 ≥ 100 ✅
  max(150, 1500) = 1500 ≥ 1000 ✅
  PASS ✅

If we paired A+B (but B was already removed):
  min(150, 80) = 80 < 100 ❌
  FAIL ❌
```

---

### 2. Super Level 1 Timing

**Checked:** During pairing (step 5)
**Filtered:** After all other filters (step 6e)

**Why this design?**
1. **Efficiency**: Check once during pairing, store result
2. **Transparency**: Show "X combos因未达AAA级被过滤" message
3. **Flexibility**: Can show all combos with AAA级 highlighted, or filter to AAA级 only

**Without --super-only:**
- All combos shown
- AAA级 combos have golden border and 💎 badge
- Summary shows: "找到 15 个组合 (其中 2 个AAA级)"

**With --super-only:**
- Only AAA级 combos shown
- Message: "4 组合因未达AAA级被过滤"
- Summary shows: "找到 3 个组合 (其中 3 个AAA级)"

---

### 3. Filter Order Optimization

**Principle:** Apply cheapest filters first

**Cost ranking (cheapest to most expensive):**
1. **Min Delta** - Simple comparison: `delta >= threshold`
2. **Combo Liquidity** - Min/max calculation: `min(a,b)`, `max(a,b)`
3. **Risk-Reward** - Enum matching: `match risk_reward { ... }`
4. **Min Profit** - Simple comparison: `profit >= threshold`
5. **Super Level 1** - Boolean check: `is_super_level1 == true`

**Why this order?**
- If 100 combos fail min_delta, we avoid 100 liquidity checks
- If 50 combos fail liquidity, we avoid 50 risk-reward checks
- Cascading efficiency gains

---

## Console Output Interpretation

### Example Output:
```
🚀 Fetching 沪铝 from 上期所 (SHFE) ...
📊 Fetched 458 options total
   364 期权因成交量 < 100 被过滤          ← Stage 1: Volume (pre-scan)
🔍 沪铝 扫描 53 条期权, 月份: 2604, 等级门槛: 2
   14 组合因 |delta| < 0.05 被过滤        ← Stage 6a: Min delta
   2 组合因流动性不足被过滤               ← Stage 6b: Combo liquidity
   15 组合因盈亏比 < 3 被过滤             ← Stage 6c: Risk-reward
   4 组合因最大收益 < ¥2000 被过滤        ← Stage 6d: Min profit
✅ 沪铝 找到 15 个组合 (其中 2 个AAA级)
```

**With --super-only:**
```
🚀 Fetching 豆粕 from 大商所 (DCE) ...
📊 Fetched 170 options total
   128 期权因成交量 < 100 被过滤          ← Stage 1: Volume (pre-scan)
🔍 豆粕 扫描 23 条期权, 月份: 2605, 等级门槛: 2
   17 组合因 |delta| < 0.05 被过滤        ← Stage 6a: Min delta
   20 组合因盈亏比 < 3 被过滤             ← Stage 6c: Risk-reward
   12 组合因最大收益 < ¥2000 被过滤       ← Stage 6d: Min profit
   4 组合因未达AAA级被过滤                ← Stage 6e: Super Level 1
   豆粕 无匹配组合
```

---

## Performance Implications

### Scenario 1: High min_vol (e.g., 300)
```
Fetch: 500 options
Volume filter: 500 → 50 options (90% reduction)
Pairs: 50 options → ~500 pairs (vs 50,000 pairs without filter)
Scan time: ~0.1 seconds (vs ~2 seconds)
```

**Impact:** 20x faster due to pre-scan volume filter

---

### Scenario 2: Low min_vol (e.g., 10)
```
Fetch: 500 options
Volume filter: 500 → 450 options (10% reduction)
Pairs: 450 options → ~40,000 pairs
Scan time: ~1.5 seconds
Post-filters: Remove 90% of combos
```

**Impact:** Slower scan, but post-filters still efficient

---

### Scenario 3: --super-only with strict filters
```
Fetch: 500 options
Volume filter: 500 → 100 options
Pairs: 100 options → ~2,000 pairs
Formula eval: 2,000 → 200 combos (level ≤2)
  - Super Level 1 checked: ~10 combos are AAA级
Post-filters: 200 → 50 combos
Super Level 1 filter: 50 → 10 AAA级 combos
```

**Impact:** Very selective, but efficient due to early filtering

---

## Recommendations

### For Speed:
- Use higher `--min-vol` (200-300) to reduce pairing
- Use lower `--level` (1-2) to filter during pairing
- Use `--months 1` to focus on near-term

### For Quality:
- Use `--level 1` for highest quality
- Use `--min-rr 4.0` for better risk-reward
- Use `--min-profit 3000` for meaningful profits
- Use `--super-only` for AAA级 only

### For Opportunities:
- Use lower `--min-vol` (50-100) to include more options
- Use higher `--level` (2-3) to see more combos
- Use lower `--min-rr` (2.0-2.5) for more flexibility

---

## Summary

**Filtering Order:**
1. ⚡ Volume (pre-scan) - Individual options
2. 📅 Month filter
3. 🔍 Generate pairs
4. 🎯 Formula evaluation (during pairing)
5. 📊 Post-scan filters (in order):
   - Min delta (per leg)
   - Combo liquidity
   - Risk-reward
   - Min profit
   - Super Level 1 (optional)

**Key Principles:**
- Filter early for efficiency (volume pre-scan)
- Filter during pairing for memory (formula eval)
- Filter after for flexibility (post-scan filters)
- Apply cheapest filters first (optimization)
- Super Level 1 checked early, filtered late (transparency)

**Result:** Fast, efficient, transparent filtering pipeline that produces high-quality trading opportunities.

---

**Happy Trading! 📈**
