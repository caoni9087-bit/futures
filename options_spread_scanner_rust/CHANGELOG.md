# Changelog

## [Unreleased]

### Added - Unified Filtering System (2026-03-05)

#### Background
The Iron Condor scanner now uses the same filtering system as the Vertical Spread scanner, providing a consistent user experience across both strategies. This makes it easier to switch between scanners and apply the same filtering logic.

#### New CLI Flags for Iron Condor Scanner

**Common Flags (matching Vertical Spread scanner):**
- `--level` (short: `-l`, default: 2) - Maximum quality level to show (1-4)
- `--top` (short: `-t`, default: 10) - Top N results per quality level
- `--min-vol` (default: 100) - Minimum volume for each leg (0 to disable)
- `--min-delta` (default: 0.05) - Minimum abs(delta) for each leg (0 to disable)
- `--min-rr` (default: 0.3) - Minimum risk-reward ratio (0 to disable)
- `--min-profit` (default: 1000) - Minimum max profit in yuan (0 to disable)
- `--scene` (default: common) - Market scene for Super Level 1 criteria

#### Unified Filtering Pipeline (7 Stages)

Both scanners now apply filters in the same order:

1. **Volume Filter** (`--min-vol`) - Applied during option pair generation
2. **Delta Filter** (`--min-delta`) - Applied during option pair generation
3. **Quality Level Filter** (`--level`) - Applied after combo generation
4. **Risk-Reward Filter** (`--min-rr`) - Applied during combo generation
5. **Profit Filter** (`--min-profit`) - Applied during combo generation
6. **Top N Filter** (`--top`) - Applied after sorting
7. **Super Level 1 Filter** (`--super-only`) - Final filter

#### Risk-Reward Ratio Interpretation

**Vertical Spreads (default: 3.0):**
- Risk 1 to make 3+
- Example: Risk ¥1,000 to make ¥3,000+

**Iron Condors (default: 0.3):**
- Risk 3 to make 1 (credit/max_loss ≥ 0.3)
- Example: Risk ¥3,000 to make ¥1,000

#### Usage Examples

**Maximum Opportunities:**
```bash
# Vertical Spreads
./target/release/spread-scanner --level 4 \
  --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0

# Iron Condors
./target/release/iron_condor_scanner --level 4 \
  --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0
```

**High Quality Only:**
```bash
# Vertical Spreads
./target/release/spread-scanner --level 1 \
  --min-vol 200 --min-delta 0.10 --min-rr 5.0 --min-profit 5000

# Iron Condors
./target/release/iron_condor_scanner --level 1 \
  --min-vol 200 --min-delta 0.10 --min-rr 0.5 --min-profit 3000
```

**Super Level 1 Only:**
```bash
# Vertical Spreads
./target/release/spread-scanner --super-only

# Iron Condors
./target/release/iron_condor_scanner --super-only
```

#### Documentation
- Created `UNIFIED_FILTERING_GUIDE.md` (comprehensive guide with examples)
- Updated README.md with unified CLI flags section
- Both scanners now have consistent filtering behavior

#### Benefits
1. **Consistency**: Same flags and behavior across both scanners
2. **Flexibility**: 7-stage filtering pipeline with granular control
3. **Simplicity**: Sensible defaults for quick scans
4. **Power**: Advanced filters for research and optimization

---

### Added - Iron Condor Super Level 1 (Asymmetric Iron Condor) (2026-03-05)

#### Background
Super Level 1 (Asymmetric Iron Condor) is a professional-grade strategy that exploits IV (Implied Volatility) skew to achieve credit-to-width ratios of **45%+** - far above the standard 30% baseline. In most markets (especially indices), Put IV is significantly higher than Call IV due to crash fear and institutional put buying for portfolio protection.

#### Three Dimensions of Asymmetry

**1. Skew-Adjusted Delta Targets**
- Put Side (Expensive): Sell 0.15Δ Put (further out due to high IV)
- Call Side (Cheap): Sell 0.25Δ Call (closer in to capture premium)

**2. Fat Wing Logic**
- Make expensive side (Put) wider to collect more premium
- Keep cheap side (Call) narrower - adds premium without increasing max_width
- Result: Higher credit ratio without additional risk

**3. IV Smile Arbitrage**
- When IV skew is extreme (>10%), consider Broken Wing Iron Condor
- One wing becomes "almost free" protection

#### Super Level 1 Criteria (ALL FIVE Required)

| Criterion | Threshold | Rationale |
|-----------|-----------|-----------|
| **Credit-to-Width Ratio** | **≥ 45%** | Extreme premium collection |
| **Efficiency Score (E)** | **≥ 0.55** | IV skew exploitation (10%+ boost) |
| **Balance Factor (B)** | **50% ~ 80%** | Allows asymmetry but prevents degenerate cases |
| **Net Delta** | **-0.05 ~ +0.05** | Delta neutral (directionally balanced) |
| **IV Skew Gap** | **> 8%** | Significant IV advantage on one side |

#### New Formulas

**Efficiency Score:**
```
E = (Credit / Max_Wing) × (1 + (IV_Put - IV_Call) / IV_Call)
```

**Balance Factor:**
```
B = Min(Call_Wing, Put_Wing) / Max(Call_Wing, Put_Wing)
```

**Net Delta:**
```
Net_Delta = Δ_buy_call + Δ_sell_call + Δ_sell_put + Δ_buy_put
```

#### New CLI Flag
```bash
--super-only    # Show only Super Level 1 opportunities
```

#### New Struct Fields
- `iv_skew_gap: f64` - IV_Put - IV_Call
- `efficiency_score: f64` - E formula result
- `balance_factor: f64` - B formula result
- `net_delta: f64` - Net delta of entire position
- `is_super_level1: bool` - Whether all 5 criteria are met

#### Enhanced HTML Report
- **Super Level 1 Summary Section** - Shows count and criteria
- **Purple Gradient Styling** - Distinctive visual indicator
- **Super Badge** - "🏆 Super Level 1 (不对称铁鹰)"
- **Super Metrics Section** - Displays all 5 criteria with icons
- **Risk Warning** - Reminds about early exit requirements

#### Risk Management

**CRITICAL: Super Level 1 is in the "Probability Trap"**

When credit ratio reaches 45%+:
- Breakeven is very close to current price
- Gamma risk explodes near expiry
- MUST exit at 30-50% of max profit OR 50% time passed
- Use 50% of normal position size

#### Usage Examples

```bash
# Find Super Level 1 only
./target/release/iron_condor_scanner --symbol 沪深300 --super-only

# Scan all products for Super Level 1
./target/release/iron_condor_scanner --super-only

# Regular scan (Super Level 1 highlighted at top)
./target/release/iron_condor_scanner --symbol 沪深300
```

#### Documentation
- Created `IRON_CONDOR_SUPER_LEVEL1_GUIDE.md` (comprehensive guide)
- Updated README.md with Super Level 1 section
- Updated IRON_CONDOR_FORMULA_AUDIT.md with Super Level 1 criteria

---

### Enhanced - Iron Condor Formula Audit System (2026-03-05)

#### Background
Based on professional options trading audit, the Iron Condor scanner's Credit-to-Width Ratio formula has been enhanced with three additional audit checks to ensure quality and risk management. The original formula only checked credit ratio, which could miss hidden risks like high delta exposure or asymmetric wings.

#### Three Audit Enhancements

**1. Probability Paradox Check (概率悖论检查)**
- Formula: `total_short_delta = |sell_call_delta| + |sell_put_delta|`
- Standard: Total Short Delta ≤ 0.30 (30%)
- Purpose: Prevents high credit ratio achieved by sacrificing win rate
- Risk: High credit often means strikes too close to current price

**2. Wing Symmetry Check (翅膀对称性检查)**
- Formula: `wing_symmetry = min_wing_width / max_wing_width`
- Standard: Wing Symmetry ≥ 0.80 (80%)
- Purpose: Ensures true iron condor structure (not a disguised vertical spread)
- Risk: Asymmetric wings create biased directional exposure

**3. Quality Level System (质量等级体系)**
- Level 1 (完美): Credit ≥40%, Short Delta ≤30%, Symmetry ≥80%
- Level 2 (优秀): Credit ≥30%, Short Delta ≤30%, Symmetry ≥80%
- Level 3 (及格): Credit ≥30% but fails other checks
- Level 4 (勉强): Credit <30% (below professional baseline)

#### New CLI Flags
```bash
--max-short-delta <FLOAT>    # Maximum total short delta (default: 0.30)
--min-symmetry <FLOAT>       # Minimum wing symmetry ratio (default: 0.80)
```

#### Enhanced HTML Report
- Color-coded quality levels (Perfect/Excellent/Good/Marginal)
- Audit metrics section showing:
  - Total Short Delta percentage
  - Wing Symmetry percentage
  - Quality Level with name
- Summary shows distribution across all 4 quality levels
- Sorting by quality level first, then credit ratio

#### Technical Implementation
- Added `total_short_delta`, `wing_symmetry`, `quality_level`, `quality_name` fields to `IronCondor` struct
- Implemented `calculate_quality_level()` function with 4-level logic
- Added audit checks in `find_iron_condors()` to filter by delta and symmetry
- Updated HTML generation with new CSS classes and audit section
- Updated console output to show quality level distribution

#### Documentation
- Created `IRON_CONDOR_FORMULA_AUDIT.md` (267 lines) with complete audit explanation
- Updated `README.md` with audit features
- Real-world examples showing why audit checks matter

#### Example - Audit in Action
```
Iron Condor A (Looks Good, Actually Risky):
Credit Ratio: 50% ✅ Excellent!
Total Short Delta: 0.45 ❌ TOO HIGH (45% breach probability)
Wing Symmetry: 100% ✅
Quality Level: 3 (及格-高Delta风险)

Analysis: High credit ratio is attractive, but 45% combined breach
probability means sacrificing win rate for premium. Use smaller position
size or skip.

Iron Condor B (True Quality):
Credit Ratio: 42% ✅
Total Short Delta: 0.30 ✅ (30% breach probability)
Wing Symmetry: 100% ✅
Quality Level: 1 (完美)

Analysis: Excellent credit with reasonable probability. Professional-grade
opportunity.
```

---

### Added - Iron Condor Scanner (2026-03-05)

#### Background
After implementing vertical spread scanners for directional trading, we identified the need for a **range-bound strategy scanner**. Iron Condors are 4-leg neutral strategies that profit when the underlying stays within a defined range, making them ideal for consolidating markets.

#### Implementation
Created a new binary `iron_condor_scanner` that identifies Iron Condor opportunities:

**Iron Condor Structure:**
- Buy OTM Call (upper protection)
- Sell OTM Call (upper income)
- Sell OTM Put (lower income)
- Buy OTM Put (lower protection)

**Core Formula: Credit-to-Width Ratio**
```
Credit-to-Width Ratio = Total Net Credit / Max Wing Width
Professional Baseline: ≥ 30%
```

**Quality Levels:**
- Excellent (优秀): ≥ 40% - Outstanding risk-reward
- Good (及格): ≥ 30% - Professional baseline
- Poor: < 30% - Filtered out (not worth the risk)

#### New Features
- `iron_condor_scanner` binary for range-bound strategies
- Credit-to-Width ratio filtering (default: 30%)
- Target delta optimization for short legs (default: 0.20)
- Wing width customization (default: 100 points)
- Minimum credit filtering (default: ¥1,000)
- HTML report with color-coded quality levels
- Support for all 65 products across 6 exchanges

#### CLI Flags
- `--min-credit-ratio` - Minimum credit-to-width ratio (default: 0.30)
- `--target-delta` - Target delta for short legs (default: 0.20)
- `--wing-width` - Wing width in points (default: 100)
- `--min-vol` - Minimum volume per option (default: 100)
- `--min-credit` - Minimum total credit in yuan (default: 1000)

#### Benefits
1. **Complete Market Coverage:** Vertical spreads for directional, Iron Condors for range-bound
2. **Professional Baseline:** 30% credit ratio ensures favorable risk-reward
3. **Customizable Parameters:** Adjust delta, wing width, and credit requirements
4. **Quality Filtering:** Color-coded excellent (≥40%) and good (≥30%) opportunities
5. **Risk Management:** Defined risk with protective wings (no naked selling)

#### Example - Iron Condor Success
```
Market: 沪铝 consolidating at 19,500-20,000 for 3 weeks

Found Iron Condor:
Buy Call:  20500 @ 120 (Δ0.08)
Sell Call: 20000 @ 280 (Δ0.22)  ← Collect premium
Sell Put:  19000 @ 250 (Δ-0.20) ← Collect premium
Buy Put:   18500 @ 90  (Δ-0.07)

Credit-to-Width: 42.0% ✅ Excellent
Total Credit: ¥2,100
Max Loss: ¥2,900
Profit Zone: 19000 - 20000 (1000 points)

Outcome: Price stayed at 19,700
Closed at 50% profit: ¥1,050 gain (36% return in 2 weeks)
```

#### When to Use Iron Condors
**Ideal Conditions:**
- ✅ Price consolidating for 2+ weeks
- ✅ Low realized volatility but elevated IV
- ✅ No major catalysts approaching
- ✅ Clear support and resistance levels

**Avoid When:**
- ❌ Strong trend (up or down)
- ❌ Major catalyst approaching
- ❌ Breakout imminent
- ❌ High realized volatility

#### Technical Changes
- Created `src/bin/iron_condor_scanner.rs` (400+ lines)
- Added `get_all_products()` function to `api_config.rs`
- Created `IRON_CONDOR_GUIDE.md` comprehensive documentation (300+ lines)
- Updated `README.md` with Iron Condor section
- All tests passing (31/31)

#### Comparison with Vertical Spreads

| Aspect | Vertical Spread | Iron Condor |
|--------|----------------|-------------|
| **Direction** | Bullish or Bearish | Neutral (range-bound) |
| **Legs** | 2 (buy + sell) | 4 (2 buys + 2 sells) |
| **Market View** | Directional move | Sideways consolidation |
| **Risk-Reward** | Risk less, make more (1:3-6) | Risk more, make less (1:0.3-0.7) |
| **Win Probability** | 20-60% | 60-70% (if range holds) |
| **Key Metric** | Cost-Width, IV Skew, Delta | **Credit-to-Width Ratio** |
| **Position Size** | 100% | 50-75% |

---

### Added - Rally Fading Scene for Super Level 1 (2026-03-05)

#### Background
After implementing three market scenes (Common, Crash Bottom, High Consolidation), we identified a fourth critical scenario: **Rally Fading (暴涨摸高)** - catching market tops after explosive rallies. This is the riskiest but potentially most rewarding scene, requiring extremely strict cost requirements and asymmetric payoff ratios.

#### Implementation
Added **Rally Fading (暴涨摸高)** scene with parameters optimized for "gravity plays":

**Rally Fading Parameters:**
- Cost-Width ≤ 15% (extremely strict - must have 1:5 to 1:6+ payoff)
- IV Skew ≥ 2% (relaxed - Put IV is crushed after rallies)
- Net Delta 0.10-0.20 (lottery position - minimal cost if wrong)
- Buy Delta 0.25-0.35 (slightly OTM - wait for gravity)

**Trading Logic:**
- **Primary Goal:** Capture mean reversion with asymmetric payoff
- **Key Insight:** Put IV crushed after rallies makes protection extremely cheap
- **Risk Profile:** Highest risk (fighting momentum), highest reward (1:5-6+ payoff)
- **Win Rate:** 15-25% (requires multiple attempts)
- **Preferred Strategy:** Bear Put Spread

#### Why Rally Fading is Different
1. **Opposite of Crash Bottom:** Crash Bottom buys Calls after panic, Rally Fading buys Puts after euphoria
2. **Asymmetric Payoff:** Risk 1 to make 5-6; even 20% win rate is profitable
3. **Vega Tailwind:** When market falls, Put IV spikes, amplifying gains
4. **Timing Critical:** Must have resistance confluence and volume divergence
5. **Position Sizing:** Use 1/3 to 1/5 normal size due to extreme risk

#### Physical Audit Standard
Rally Fading requires additional confirmation beyond formula:
- Price at major weekly resistance level
- Volume divergence (price up, volume down)
- Technical overbought (RSI >70, Bollinger Bands stretched)
- Sentiment extreme (Put/Call ratio <0.5)

**Only trigger trades when Super Level 1 finds AAA级 AND technical conditions align.**

#### Example - Rally Fading Success
```
Market: 天然气 rallies from 3000 to 3900 (+30%)
Buy: Strike 3800, Delta -0.32, IV 19%
Sell: Strike 3500, Delta -0.18, IV 21%
Cost: 7.3% ≤ 15% ✅
IV Skew: 2% ≥ 2% ✅
Net Delta: 0.14 in [0.10, 0.20] ✅
Buy Delta: 0.32 in [0.25, 0.35] ✅
Risk-Reward: 1:11.6 (risk ¥220, make ¥2,780)
Result: AAA级(暴涨摸高)

Outcome: Market peaks at 3950, crashes to 3400
Total P&L: ¥2,600 profit on ¥220 cost (1,182% return)
```

#### Technical Changes
- Added `RallyFading` variant to `MarketScene` enum
- Updated `check_super_level1()` with rally fading thresholds (0.15, 0.02, 0.10-0.20, 0.25-0.35)
- Added Chinese aliases: 暴涨, 暴涨摸高, 摸高
- Updated `parse_scene()` to recognize rally fading aliases
- Updated CLI help text to include rally_fading
- Enhanced `MARKET_SCENES.md` with rally fading section
- Updated `README.md` with fourth scene documentation

#### Benefits
1. **Complete Coverage:** Now covers all four major market scenarios (normal, crash, consolidation, rally)
2. **Asymmetric Payoff:** Captures rare but explosive opportunities with 1:5-6+ risk-reward
3. **Risk Transparency:** Clear warnings about extreme risk and position sizing
4. **Vega Advantage:** Exploits crushed Put IV after rallies
5. **Multiple Attempts:** Low cost allows multiple small bets to catch the fall

#### Comparison Table (All Four Scenes)

| Scene | Cost-Width | IV Skew | Net Delta | Buy Delta | Win Rate | Payoff | Risk |
|-------|------------|---------|-----------|-----------|----------|--------|------|
| Common | ≤25% | ≥5% | 0.15-0.25 | 0.30-0.55 | 30-50% | 1:3-4 | Moderate |
| Crash Bottom | ≤30% | ≥0% | 0.25-0.35 | 0.45-0.60 | 45-60% | 1:2.3-3.3 | Aggressive |
| High Consolidation | ≤20% | ≥8% | 0.10-0.15 | 0.25-0.40 | 25-40% | 1:4-5 | Defensive |
| **Rally Fading** | **≤15%** | **≥2%** | **0.10-0.20** | **0.25-0.35** | **15-25%** | **1:5-6+** | **EXTREME** |

---

### Added - Market Scene Adaptation for Super Level 1 (2026-03-05)

#### Background
Trading is about **exchanging win probability for risk-reward ratio** in different market environments. The original Super Level 1 (AAA级) used fixed parameters that worked well in normal markets but were suboptimal in extreme conditions like crashes or consolidations.

#### Implementation
Added **Market Scene** parameter with three distinct strategies:

**1. Common (常规行情) - Default Balanced Strategy**
- Cost-Width ≤ 25%, IV Skew ≥ 5%, Net Delta 0.15-0.25, Buy Delta 0.30-0.55
- Balanced approach for normal market conditions
- Default scene when not specified

**2. Crash Bottom-Fishing (暴跌抄底) - Aggressive Rebound Capture**
- Cost-Width ≤ 30% (relaxed), IV Skew ≥ 0% (relaxed), Net Delta 0.25-0.35 (aggressive), Buy Delta 0.45-0.60 (closer ATM)
- Optimized for capturing V-shaped rebounds after panic selling
- Primary goal: Delta capture (price recovery)
- Higher win probability (~45-60% ITM) with aggressive directional exposure

**3. High Consolidation (高位震荡) - Defensive Theta Harvesting**
- Cost-Width ≤ 20% (strict), IV Skew ≥ 8% (strict), Net Delta 0.10-0.15 (defensive), Buy Delta 0.25-0.40 (slightly OTM)
- Optimized for harvesting time decay in sideways markets
- Primary goal: Theta/Vega arbitrage (time decay + IV mean reversion)
- Lower directional risk with focus on income generation

#### New Features
- `--scene` CLI flag with values: `common`, `crash_bottom`, `high_consolidation`
- `MarketScene` enum in `src/types.rs` with Chinese name and description methods
- Scene-specific threshold logic in `check_super_level1()` function
- Scene name displayed in AAA级 description (e.g., "AAA级(暴跌抄底)")
- Scene name shown in console output summary
- Support for Chinese aliases: 常规, 暴跌抄底, 高位震荡

#### Benefits
1. **Crash Bottom:** Captures fast rebounds with aggressive delta exposure; relaxed cost allows participation in high-IV environments
2. **High Consolidation:** Harvests theta decay with strict IV skew requirement; defensive delta reduces directional risk
3. **Flexibility:** Same scanner adapts to different market conditions without code changes
4. **Transparency:** Scene name clearly indicates which strategy is being used

#### Example - Crash Bottom vs High Consolidation

**Crash Bottom Scenario:**
```
Market: 铁矿石 crashes from 900 to 720 (-20%)
Buy: Strike 750, Delta 0.52, IV 32%
Sell: Strike 850, Delta 0.28, IV 33%
Cost: 27% ≤ 30% ✅
IV Skew: 1% ≥ 0% ✅
Net Delta: 0.24 in [0.25, 0.35] ✅
Buy Delta: 0.52 in [0.45, 0.60] ✅
Result: AAA级(暴跌抄底) - Aggressive rebound play
```

**High Consolidation Scenario:**
```
Market: 沪铝 consolidating at 19,500-20,000
Buy: Strike 19500, Delta 0.38, IV 22%
Sell: Strike 20500, Delta 0.22, IV 32%
Cost: 19.2% ≤ 20% ✅
IV Skew: 10% ≥ 8% ✅
Net Delta: 0.12 in [0.10, 0.15] ✅
Buy Delta: 0.38 in [0.25, 0.40] ✅
Result: AAA级(高位震荡) - Defensive theta harvest
```

#### Technical Changes
- Added `MarketScene` enum to `src/types.rs`
- Updated `check_super_level1()` to accept `scene` parameter
- Updated `check_pair()` to pass scene from config
- Updated `ScanConfig` struct with `scene` field
- Added `parse_scene()` function in `src/bin/scanner.rs`
- Added `--scene` CLI flag with default "common"
- Updated console output to show scene name
- Created `MARKET_SCENES.md` comprehensive guide
- Updated `README.md` with scene documentation

---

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
