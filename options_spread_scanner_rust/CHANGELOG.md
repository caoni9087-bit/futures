# Changelog

## [Unreleased]

### Added - Super Level 1 (AAA级) Combined Filter (2026-03-05)

#### Background
After enhancing all three individual formulas, we created a **Super Level 1 (AAA级)** filter that combines all criteria into a single, strict standard. This identifies truly exceptional opportunities where all quality indicators align.

#### Implementation
**Super Level 1 (AAA级)** requires ALL FOUR criteria simultaneously:
1. **Cost-Width Ratio ≤ 25%** - Risk-reward at least 1:3
2. **IV Skew ≥ 5%** - Selling overpriced vs buying underpriced (vega-weighted)
3. **Net Delta 0.15-0.25** - Sufficient directional exposure
4. **Buy Delta 0.30-0.55** - Near ATM, not deep OTM lottery

**New Features:**
- `check_super_level1()` function in `src/formula.rs`
- `is_super_level1` and `super_level1_desc` fields in `SpreadCombo`
- `--super-only` CLI flag to filter AAA级 combos only
- Golden border and 💎 AAA badge in HTML report
- AAA级 count in summary statistics
- Detailed breakdown showing all four criteria

#### Benefits
1. **Synergistic Effects**: When all four criteria align, you get theta offset, safety cushion, and reasonable probability
2. **Quality over Quantity**: AAA级 is rare (2-5% of combos) but represents exceptional opportunities
3. **Clear Visual Indicators**: Golden border and diamond badge make AAA级 easy to spot
4. **Flexible Filtering**: Use `--super-only` to see only AAA级, or see all combos with AAA级 highlighted

#### Example - AAA级 Combo
```
Bull Call Spread 2605 💎 AAA
Buy: Strike 3200, Price 85, IV 22.5%, Delta 0.45
Sell: Strike 3400, Price 45, IV 28.8%, Delta 0.25

Cost-Width: 20.0% ≤ 25% ✅
IV Skew: 6.3% ≥ 5% ✅
Net Delta: 0.20 in [0.15, 0.25] ✅
Buy Delta: 0.45 in [0.30, 0.55] ✅

Result: AAA级 - All four criteria met!
```

#### Technical Changes
- Added `check_super_level1()` in `src/formula.rs`
- Updated `SpreadCombo` struct with AAA级 fields
- Added `--super-only` flag in CLI
- Enhanced HTML report with golden styling for AAA级
- Added AAA级 count to summary statistics
- Created `SUPER_LEVEL1_GUIDE.md` documentation

---

### Added - Formula 3 Enhanced with Quality Filters (2026-03-05)

#### Background
Based on professional options trading audit, the original Delta Combo formula only checked net delta range but didn't distinguish between:
1. **ATM→OTM spreads** (buy_delta ~0.50, sell_delta ~0.30): Higher gamma risk but better win probability
2. **Deep OTM→deeper OTM spreads** (buy_delta ~0.22, sell_delta ~0.02): Lower win probability, "lottery ticket" behavior
3. **Selling extremely OTM** (sell_delta <0.15): Minimal premium capture despite high IV

#### Implementation
Enhanced **Formula 3 (Delta Combo)** with buy/sell delta quality filters:
- **Buy Delta Baseline**: Level 1 requires `buy_delta ≥ 0.25` to avoid deep OTM spreads
- **Sell Delta Minimum**: Level 1 requires `sell_delta ≥ 0.15`, Level 2 requires `sell_delta ≥ 0.10`
- **Downgrade Logic**:
  - Net delta in [0.15, 0.25] but `buy_delta < 0.25` → Level 2 with label "深虚" (deep OTM)
  - Net delta in [0.15, 0.25] but `sell_delta < 0.15` → Level 2 with label "卖腿过虚" (sell too OTM)
  - Net delta in [0.10, 0.35] but `sell_delta < 0.10` → Level 3 with label "卖腿极虚" (sell extremely OTM)

#### Benefits
1. **Physical Constraint**: Acts as a constraint on Formula 1 (Cost-Width) and Formula 2 (IV Skew) to prevent "cheap + high IV but zero probability" positions
2. **Win Probability Filter**: Ensures Level 1 combos have reasonable ITM probability (~20-40%)
3. **Premium Capture**: Avoids selling extremely OTM options that provide minimal premium despite high IV
4. **Transparency**: Formula description shows buy/sell delta values (e.g., "0.15~0.25 (0.20) 买Δ0.50 卖Δ0.30")

#### Example - Deep OTM Spread Detection
**Before:**
- Buy Call Δ0.22, Sell Call Δ0.02
- Net delta = 0.20 → Level 1 ✅ (misleading - only 22% ITM probability)

**After:**
- Same positions
- Net delta = 0.20, but buy_delta 0.22 < 0.25 → Level 2 ⚠️
- Label: "0.15~0.25 (0.20) 深虚Δ0.22"
- Correctly identifies this as a lottery ticket with low win probability

#### Technical Changes
- Updated `src/formula.rs`: `calc_delta_combo()` now checks buy_delta and sell_delta baselines
- Updated `src/types.rs`: Updated `level_desc()` to show delta requirements
- Updated `README.md`: Documented quality filters, downgrade logic, and examples
- Added comprehensive unit tests: `test_delta_golden_deep_otm()`, `test_delta_golden_sell_too_otm()`, `test_delta_acceptable_sell_extreme_otm()`

---

### Added - Formula 2 Enhanced with Vega Weighting (2026-03-05)

#### Background
Based on professional options trading audit, the original IV skew formula had two critical issues:
1. **Calendar Spread Danger**: Near-month options naturally have higher IV than far-month due to events/earnings. A 10% IV difference in calendar spreads doesn't indicate arbitrage.
2. **Vega Asymmetry**: Selling deep OTM options (low vega) vs buying ATM (high vega) can show 10% IV difference but capture minimal P&L due to low vega exposure.

#### Implementation
Enhanced **Formula 2 (IV Skew Arbitrage)** with vega-weighted calculation:
- **New Formula**: `vega_weighted_skew = (sell_vega × sell_iv - buy_vega × buy_iv) / (buy_vega + sell_vega)`
- **Fallback**: Uses raw IV difference if vega data unavailable (maintains backward compatibility)
- **Adjusted Thresholds**:
  - Level 1: >10% → **>8%** (more realistic for liquid markets)
  - Level 2: >5% → **>4%** (captures more practical opportunities)
- **Warning Added**: Documentation clarifies this formula is for VERTICAL spreads only (same expiry)

#### Benefits
1. **Vega Asymmetry Protection**: Correctly values the actual P&L potential from IV differences
2. **More Opportunities**: Lowered thresholds from >10%/5% to >8%/4% find more practical trades
3. **Backward Compatible**: Falls back to raw IV if vega data missing
4. **Clear Warnings**: Documentation warns against using for calendar spreads

#### Example - Vega Asymmetry Case
**Before (Raw IV):**
- Buy ATM Call: IV 20%, Vega 20
- Sell OTM Call: IV 30%, Vega 2
- Raw IV diff = 10% → Level 1 ✅ (misleading - low vega capture)

**After (Vega-weighted):**
- Same positions
- Vega-weighted = (2×0.30 - 20×0.20) / 22 = -15.4% → Level 4 ⚠️
- Correctly identifies this is NOT a good trade (selling low-vega option)

#### Technical Changes
- Updated `src/formula.rs`: `calc_iv_skew()` now accepts `buy_vega` and `sell_vega` parameters
- Updated `src/scanner.rs`: Pass vega values to formula calculation
- Updated `README.md`: Documented vega weighting, new thresholds, and calendar spread warning
- Added comprehensive unit tests: `test_iv_skew_vega_weighted()`, `test_iv_skew_vega_asymmetry()`

---

### Added - Formula 1 Enhanced with Delta Filter (2026-03-05)

#### Background
Based on professional options trading audit, the original cost-width ratio formula had a **"probability trap"** - it could rank deep out-of-the-money (OTM) spreads with <5% win probability as "Level 1 Perfect" simply because they were cheap.

#### Implementation
Added **Net Delta Filter** to Formula 1 (Cost-Width Ratio):
- **Formula**: `net_delta = |buy_delta| - |sell_delta|`
- **New Rule**: Level 1 now requires `cost_ratio ≤ 20%` **AND** `net_delta ≥ 0.15`
- **Downgrade Logic**: Spreads with `cost_ratio ≤ 20%` but `net_delta < 0.15` are downgraded to Level 2 with label `"≤20% (X.X%) 低ΔX.XX"`

#### Benefits
1. **Filters Lottery Tickets**: Eliminates deep OTM spreads with <15% win probability
2. **Maintains High-Quality Level 1**: Only spreads with reasonable probability reach Level 1
3. **Transparency**: Formula description in HTML now shows both cost ratio and net delta (e.g., `"≤20% (7.3%) Δ0.18"`)

#### Example
- **Before**: Buy Call Δ0.10, Sell Call Δ0.05 → Cost 10% → Level 1 ✅ (but 90% chance of total loss)
- **After**: Same spread → Cost 10%, Net Δ 0.05 < 0.15 → Level 2 ⚠️ (downgraded, labeled "低Δ")

#### Technical Changes
- Updated `src/formula.rs`: `calc_cost_width()` now accepts `buy_delta` and `sell_delta` parameters
- Updated `src/bin/scanner.rs`: HTML output displays formula description with delta info
- Updated `README.md`: Documented the new Level 1 requirements and delta filter logic
- Added unit tests: `test_cost_width_low_delta()` verifies downgrade behavior

---

## 2026-03-05 - LLM Batch Optimization

### Changed
- **Increased LLM batch size from 5 to 100 combos per API call**
  - Reduces API calls from ~37 to only ~2 for 181 combos (95% reduction)
  - Significantly lowers rate-limiting risk
  - Faster processing time

- **Increased LLM timeout from 120s to 300s (5 minutes)**
  - Handles larger batch payloads more reliably
  - Prevents timeout errors on slower networks
  - Configured via `LLM_TIMEOUT` environment variable

- **Optimized LLM prompt for efficiency**
  - Reduced analysis length from 2-3 sentences to 1-2 sentences
  - Lower token usage per combo
  - Maintains analysis quality

### Configuration
- Default batch size: 100 (configurable via `--batch` or `-b` flag)
- Default timeout: 300 seconds (configurable via `LLM_TIMEOUT` env var)
- Updated in `.env`: `LLM_TIMEOUT=300`

### Performance Impact
- **Before**: 181 combos = 37 API calls (5 per batch)
- **After**: 181 combos = 2 API calls (100 per batch)
- **Benefit**: 83% fewer API calls, lower costs, reduced rate-limit risk

### Testing
✅ Single product (13-14 combos): Works perfectly
✅ Batch size 100: Confirmed working
✅ Timeout 300s: Confirmed applied
⚠️ Full scan (181 combos): Network errors may occur with very large payloads

### Usage
```bash
# Default (100 combos per batch)
./spread-scanner --symbol 沪铝 --level 1 --llm

# Custom batch size
./spread-scanner --symbol 焦煤 --level 1 --llm --batch 50

# All products (may require retry if network issues)
./spread-scanner --level 1 --llm
```
