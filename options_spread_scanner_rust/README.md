# Options Spread Scanner (Rust)

A high-performance options spread scanner written in Rust. Scans option chains for optimal trading strategies:
- **Vertical Spreads** (Bull Call / Bear Put) - Directional trading
- **Iron Condors** - Range-bound trading

## Features

### Vertical Spread Scanner

- **Direct API fetching** from eastmoney.com (65 products across 6 exchanges)
- **Three formulas** for evaluating spread combinations:
  1. **Cost-Width Ratio** (成本宽度比): Net cost / spread width
  2. **IV Skew Arbitrage** (IV偏度套利): Sell leg IV - Buy leg IV
  3. **Delta Combo** (Delta胜率搭配): |Buy Delta| - |Sell Delta|

- **Four quality levels** for each formula:
  - Level 1: 完美 (Perfect)
  - Level 2: 及格 (Passing)
  - Level 3: 勉强 (Marginal)
  - Level 4: 全部 (All)

- **Four market scenes** for Super Level 1 (AAA级):
  - Common (常规行情): Balanced strategy
  - Crash Bottom (暴跌抄底): Aggressive rebound capture
  - High Consolidation (高位震荡): Defensive theta harvesting
  - Rally Fading (暴涨摸高): High risk-reward gravity plays

- **Smart filtering** by volume, delta, risk-reward, and profit
- **HTML report generation** with modern styling

### Iron Condor Scanner (NEW)

- **4-leg neutral strategy** for range-bound markets
- **Credit-to-Width Ratio** filtering (≥30% professional baseline)
- **Three audit enhancements** for risk management:
  1. **Probability Paradox Check**: Total Short Delta ≤ 0.30
  2. **Wing Symmetry Check**: min_width/max_width ≥ 0.80
  3. **Quality Level System**: 4 levels (Perfect, Excellent, Good, Marginal)
- **Super Level 1 (Asymmetric Iron Condor)** - IV skew exploitation for 45%+ credit ratios:
  - Efficiency Score ≥ 0.55
  - Balance Factor 50% ~ 80%
  - Net Delta -0.05 ~ +0.05
  - IV Skew Gap > 8%
- **Target delta** optimization for short legs (default: 0.20)
- **Wing width** customization (default: 100 points)
- **HTML report** with color-coded quality levels and audit metrics
- **Complements vertical spreads** for complete market coverage

---

## Build

```bash
cd options_spread_scanner_rust
cargo build --release
```

Binaries will be at:
- `target/release/spread-scanner` (vertical spreads)
- `target/release/iron_condor_scanner` (iron condors)
- `target/release/combined-scanner` (unified AAA scanner)
- `target/release/calendar-scanner` (calendar spreads)
- `target/release/manual-spread` (manual combo analyzer)

## Quick Start

### Vertical Spreads (Directional Trading)

```bash
# Scan a single product
./target/release/spread-scanner --symbol 燃油 --level 2

# Scan with custom filters
./target/release/spread-scanner --symbol 沪铜 --min-profit 5000 --min-rr 5.0

# Maximum vertical spread combinations (all filters relaxed)
./target/release/spread-scanner --symbol 沪深300 --level 4 \
  --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0

# Scan all products
./target/release/spread-scanner
# Output: result/scan_report.html
```

### Iron Condors (Range-Bound Trading)

```bash
# Scan for iron condors (neutral strategy)
./target/release/iron_condor_scanner --symbol 沪铝

# Scan all products for iron condors
./target/release/iron_condor_scanner
# Output: result/iron_condor_report.html

# Custom parameters
./target/release/iron_condor_scanner --symbol 豆粕 \
  --min-credit-ratio 0.35 \
  --target-delta 0.25 \
  --wing-width 150

# Maximum iron condor combinations (all filters relaxed)
./target/release/iron_condor_scanner --symbol 沪深300 --level 4 \
  --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0 \
  --min-credit-ratio 0.05 --max-short-delta 0.90 --min-symmetry 0.20

# Find Super Level 1 (Asymmetric Iron Condor) only
./target/release/iron_condor_scanner --symbol 沪深300 --super-only

# Maximum Super Level 1 combinations (all optional filters disabled)
./target/release/iron_condor_scanner --super-only \
  --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0 \
  --level 4 --top 0

# Scan all products for Super Level 1
./target/release/iron_condor_scanner --super-only
```

### Manual Spread Analyzer (NEW) - Interactive Combo Analysis

Analyze any two option contracts manually with automatic formula evaluation and LLM recommendations.

```bash
# Build
cargo build --release

# Analyze a custom spread combo
./target/release/manual-spread \
  --buy fu2509C3000 \
  --sell fu2509C3100

# With specific scene
./target/release/manual-spread \
  --buy cu2509P70000 \
  --sell cu2509P68000 \
  --scene crash_bottom

# Disable LLM analysis
./target/release/manual-spread \
  --buy if2509C4800 \
  --sell if2509C4900 \
  --llm false
```

**Features:**
- 📡 **Auto-fetch** real-time option data from API
- 📐 **Three formulas** applied automatically (Cost-Width, IV Skew, Delta)
- 🏆 **Super Level 1** detection with scene adaptation
- 🤖 **LLM analysis** with professional insights and trading advice
- 📊 **Beautiful HTML report** with all metrics and recommendations

**Output:** `result/manual_spread_report.html`

**See:** `MANUAL_SPREAD_USAGE.md` for complete documentation

---

### Combined Scanner - One Report for Both Strategies

The combined scanner runs both vertical spread and iron condor scanners, outputting only **Super Level 1 (AAA级)** combos in a single unified HTML report.

```bash
# Build
cargo build --release

# Run combined scanner (default: standard filters, Super Level 1 only)
./target/release/combined-scanner

# Scan a single product
./target/release/combined-scanner --symbol 沪铝

# Maximum mode: relax ALL filters to get MAXIMUM Super Level 1 combos
./target/release/combined-scanner --maximum

# Maximum mode for a specific product
./target/release/combined-scanner --symbol 沪深300 --maximum

# Custom scene with maximum mode
./target/release/combined-scanner --maximum --scene crash_bottom

# Custom filters (without maximum mode)
./target/release/combined-scanner --min-vol 50 --min-delta 0.03 --min-rr 2.0 --min-profit 1000
```

**Combined Scanner Flags:**

| Flag | Default | Description |
|------|---------|-------------|
| `--maximum` | false | Relax ALL filters to get maximum Super Level 1 combos |
| `--scene` | common | Market scene for Super Level 1 criteria |
| `--min-vol` | 100 | Minimum volume (ignored with --maximum) |
| `--min-delta` | 0.05 | Minimum |delta| (ignored with --maximum) |
| `--min-rr` | 3.0 | Minimum risk-reward (ignored with --maximum) |
| `--min-profit` | 2000 | Minimum max profit ¥ (ignored with --maximum) |

**Output:** `result/combined_report.html` with two sections:
1. **Vertical Spreads** - Bull Call / Bear Put AAA级 combos
2. **Iron Condors** - Asymmetric Iron Condor AAA级 combos

### Super Level 1 (AAA级) - Finding the Best Opportunities

```bash
# Find AAA级 combos for a single product (default filters)
./target/release/spread-scanner --symbol 沪铝 --level 2 --super-only

# Find ALL AAA级 combos across all products (maximum opportunities)
./target/release/spread-scanner --level 2 --super-only \
  --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0

# Find AAA级 with relaxed but reasonable filters (recommended)
./target/release/spread-scanner --level 2 --super-only \
  --min-vol 50 --min-delta 0.03 --min-rr 2.0 --min-profit 1000

# Find AAA级 for specific market scene
./target/release/spread-scanner --level 2 --super-only --scene crash_bottom \
  --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0
```

**Scene Options:**
- `common` - Normal markets (default)
- `crash_bottom` - After panic selloffs (aggressive)
- `high_consolidation` - Sideways markets (defensive)
- `rally_fading` - After explosive rallies (extreme risk)

**Filter Strategy:**
- **Maximum combos:** Set all filters to 0 (only AAA级 criteria applied)
- **Quality combos:** Use default filters (min-vol 100, min-delta 0.05, min-rr 3.0, min-profit 2000)
- **Balanced:** Use relaxed filters (min-vol 50, min-delta 0.03, min-rr 2.0, min-profit 1000)

### CLI Flags

| Flag | Short | Default | Description |
|------|-------|---------|-------------|
| `--symbol` | `-s` | (all) | Product name or symbol (e.g. 燃油, fu, 沪铜, cu) |
| `--months` | `-m` | 1 | Number of months to scan |
| `--formula` | `-f` | all | Formula filter: all, cost_width, iv_skew, delta |
| `--level` | `-l` | 2 | Max quality level 1-4 |
| `--top` | `-t` | 10 | Top N combos per level |
| `--min-vol` | | 100 | Minimum volume per option (0 to disable) |
| `--min-delta` | | 0.05 | Minimum |delta| for each leg |
| `--min-rr` | | 3.0 | Minimum risk-reward ratio |
| `--min-profit` | | 2000 | Minimum max profit in yuan |
| `--format` | `-F` | html | Output format: html or json |
| `--output` | `-o` | scan_report | Output file name (saved to result/) |
| `--llm` | | false | Enable LLM analysis |
| `--batch` | `-b` | 100 | LLM batch size (combos per API call) |
| `--scene` | | common | Market scene: common, crash_bottom, high_consolidation, rally_fading |

---

## Formula Logic

### 1. Cost-Width Ratio (成本宽度比)

**Formula:**
```
value = net_cost / width = (buy_price - sell_price) / |sell_strike - buy_strike|
```

**Interpretation:** Lower is better. Represents the cost efficiency of the spread.

**Audit Improvements (2026-03-05):**
- Added **Delta Filter** to avoid "probability trap"
- Level 1 now requires `net_delta >= 0.15` to filter out deep OTM spreads
- Prevents "lottery tickets" with <5% win probability
- Net Delta = |buy_delta| - |sell_delta| represents combo's directional exposure

**Level Thresholds:**
| Level | Name | Cost Ratio | Delta Filter | Meaning |
|-------|------|------------|--------------|---------|
| 1 | 完美 | ≤ 20% | net_delta ≥ 0.15 | Risk-reward ≥ 1:4 with reasonable win probability |
| 2 | 及格 | ≤ 33% OR (≤20% but low Δ) | - | Professional passing line (risk-reward ≥ 1:2) |
| 3 | 勉强 | ≤ 40% | - | Acceptable but not ideal |
| 4 | 全部 | > 40% | - | All remaining combos |

**Example:**
- Buy Call @ strike 3000 for 50 points, Delta 0.60
- Sell Call @ strike 3100 for 30 points, Delta 0.40
- Net cost = 50 - 30 = 20 points
- Width = 100 points
- Cost-Width = 20/100 = 20%
- Net Delta = |0.60| - |0.40| = 0.20 ≥ 0.15 ✅
- **Result: Level 1 (完美)** - Good cost ratio with reasonable probability

---

### 2. IV Skew Arbitrage (IV偏度套利)

**Formula:**
```
vega_weighted_skew = (sell_vega × sell_iv - buy_vega × buy_iv) / (buy_vega + sell_vega)
fallback: sell_iv - buy_iv (if vega unavailable)
```

**Interpretation:** Higher is better. Positive value means selling the more expensive (higher IV) option, weighted by vega exposure.

**Audit Improvements (2026-03-05):**
- **Vega Weighting**: Accounts for vega asymmetry between ATM and OTM options
- **Adjusted Thresholds**: Level 1 lowered from >10% to >8%, Level 2 from >5% to >4%
- **Vertical Spread Only**: This formula is designed for same-expiry spreads. Calendar spreads have natural IV term structure and should not use this formula.

**Level Thresholds:**
| Level | Name | Threshold | Meaning |
|-------|------|-----------|---------|
| 1 | 完美 | > 8% | Strong arbitrage - vega-weighted IV advantage >8% |
| 2 | 及格 | > 4% | Clear bubble - significant vega-weighted IV difference |
| 3 | 勉强 | > 0% | Selling more expensive than buying |
| 4 | 全部 | ≤ 0% | All remaining (buying higher IV) |

**Example 1 - Raw IV (no vega data):**
- Buy Call with IV = 25%
- Sell Call with IV = 35%
- IV Skew = 35% - 25% = 10% → **Level 1 (完美)**

**Example 2 - Vega-weighted (with vega data):**
- Buy ATM Call: IV = 20%, Vega = 20
- Sell OTM Call: IV = 30%, Vega = 2
- Raw IV diff = 10% (would be Level 1 in old system)
- Vega-weighted = (2×0.30 - 20×0.20) / 22 = -15.4% → **Level 4**
- **Correctly identifies** that selling low-vega OTM doesn't capture much value

---

### 3. Delta Combo (Delta胜率搭配)

**Formula:**
```
value = |buy_delta| - |sell_delta|
```

**Interpretation:** Target value around 0.20. This balances probability of profit with premium received. Net delta represents the combo's directional exposure and win probability.

**Audit Improvements (2026-03-05):**
- **Buy Delta Baseline**: Level 1 requires `buy_delta ≥ 0.25` to avoid deep OTM spreads with low win probability
- **Sell Delta Minimum**: Level 1 requires `sell_delta ≥ 0.15` to avoid selling extremely OTM options that provide minimal premium
- **Quality Filters**: Distinguishes between ATM→OTM spreads (higher gamma risk, better probability) vs deep OTM→deeper OTM spreads (lower probability, minimal premium)

**Level Thresholds:**
| Level | Name | Net Delta Range | Buy Delta | Sell Delta | Meaning |
|-------|------|-----------------|-----------|------------|---------|
| 1 | 完美 | 0.15 ~ 0.25 | ≥ 0.25 | ≥ 0.15 | Golden zone - balanced win probability (~20-40%) with reasonable premium capture |
| 2 | 及格 | 0.10 ~ 0.35 | - | ≥ 0.10 | Acceptable range, or golden zone with quality issues |
| 3 | 勉强 | > 0 | - | - | Positive delta spread |
| 4 | 全部 | ≤ 0 | - | - | All remaining |

**Example 1 - Perfect Level 1:**
- Buy Call with delta = 0.50 (ATM)
- Sell Call with delta = 0.30 (slightly OTM)
- Net delta = |0.50| - |0.30| = 0.20 ✅
- Buy delta 0.50 ≥ 0.25 ✅
- Sell delta 0.30 ≥ 0.15 ✅
- **Result: Level 1 (完美)** - Good probability (~30-50% ITM) with decent premium

**Example 2 - Downgraded (Deep OTM):**
- Buy Call with delta = 0.22 (deep OTM)
- Sell Call with delta = 0.02 (extremely OTM)
- Net delta = 0.20 (in golden range)
- But buy delta 0.22 < 0.25 ❌
- **Result: Level 2 (及格) with "深虚" label** - Low win probability (~22% ITM), lottery ticket behavior

**Example 3 - Downgraded (Sell Too OTM):**
- Buy Call with delta = 0.30
- Sell Call with delta = 0.10 (very OTM)
- Net delta = 0.20 (in golden range)
- But sell delta 0.10 < 0.15 ❌
- **Result: Level 2 (及格) with "卖腿过虚" label** - Selling too far OTM captures minimal premium

**Physical Constraint:**
This formula acts as a **physical constraint** on Formula 1 (Cost-Width) and Formula 2 (IV Skew). It prevents selecting positions that "look cheap and have high IV but have near-zero probability of profit."

---

## Spread Types

### Super Level 1 (AAA级) - The Gold Standard with Market Scene Adaptation

**Super Level 1** combines all three formulas into a single, strict filter that identifies truly exceptional opportunities. The parameters adapt to different market environments to optimize for specific trading opportunities.

#### Four Market Scenes

**1. Common (常规行情) - Default Balanced Strategy**

A combo achieves AAA级 when it **simultaneously satisfies ALL FOUR criteria**:

| Criterion | Requirement | Trading Logic |
|-----------|-------------|---------------|
| **Cost-Width Ratio** | ≤ 25% | Risk-reward at least 1:3 |
| **IV Skew** | ≥ 5% | Selling overpriced vs buying underpriced |
| **Net Delta** | 0.15 ~ 0.25 | Sufficient directional exposure |
| **Buy Delta** | 0.30 ~ 0.55 | Near ATM, not deep OTM lottery |

**2. Crash Bottom-Fishing (暴跌抄底) - Aggressive Rebound Capture**

Optimized for capturing V-shaped rebounds after panic selling:

| Criterion | Requirement | Change | Trading Logic |
|-----------|-------------|--------|---------------|
| **Cost-Width Ratio** | ≤ 30% | Relaxed (+5%) | High IV environment makes options expensive |
| **IV Skew** | ≥ 0% | Relaxed (-5%) | Just avoid getting ripped off |
| **Net Delta** | 0.25 ~ 0.35 | Aggressive (+0.10) | Need strong directional exposure for fast rebounds |
| **Buy Delta** | 0.45 ~ 0.60 | Closer ATM (+0.15) | Higher win probability (~45-60% ITM) |

**3. High Consolidation (高位震荡) - Defensive Theta Harvesting**

Optimized for harvesting time decay in sideways markets:

| Criterion | Requirement | Change | Trading Logic |
|-----------|-------------|--------|---------------|
| **Cost-Width Ratio** | ≤ 20% | Strict (-5%) | Limited upside expected, need close breakeven |
| **IV Skew** | ≥ 8% | Strict (+3%) | Core profit source - sell expensive, buy cheap |
| **Net Delta** | 0.10 ~ 0.15 | Defensive (-0.05) | Don't need big moves, just stay above breakeven |
| **Buy Delta** | 0.25 ~ 0.40 | Slightly OTM (-0.05) | Lower cost while maintaining reasonable probability |

**4. Rally Fading (暴涨摸高) - High Risk-Reward Gravity Play**

Optimized for catching tops after explosive rallies (HIGHEST RISK):

| Criterion | Requirement | Change | Trading Logic |
|-----------|-------------|--------|---------------|
| **Cost-Width Ratio** | ≤ 15% | Extremely Strict (-10%) | Must have explosive payoff (1:5 to 1:6+) |
| **IV Skew** | ≥ 2% | Relaxed (-3%) | Put IV crushed after rallies |
| **Net Delta** | 0.10 ~ 0.20 | Lottery Position (-0.05) | Minimize cost if rally continues |
| **Buy Delta** | 0.25 ~ 0.35 | Slightly OTM (-0.05) | Wait for gravity to kick in |

**Why AAA级 is "Unbeatable":**
- **Theta Offset**: IV skew offsets theta decay
- **Safety Cushion**: Low cost = close breakeven
- **No Lottery Tickets**: Buy delta ensures reasonable probability
- **Balanced Exposure**: Net delta is in the sweet spot for the market environment
- **Scene Adaptation**: Parameters optimize for specific market conditions

**Usage:**
```bash
# Common scene (default)
./target/release/spread-scanner --symbol 沪铝 --level 2 --super-only

# Crash bottom-fishing (aggressive)
./target/release/spread-scanner --symbol 豆粕 --level 2 --super-only --scene crash_bottom

# High consolidation (defensive)
./target/release/spread-scanner --symbol 焦煤 --level 2 --super-only --scene high_consolidation

# Rally fading (extreme risk, high reward)
./target/release/spread-scanner --symbol 天然气 --level 2 --super-only --scene rally_fading

# Show all combos with AAA级 highlighted
./target/release/spread-scanner --symbol 沪铜 --level 2 --scene common

# Find all AAA级 across all products
./target/release/spread-scanner --level 2 --super-only --scene common
```

**Scene Selection Guide:**
- **Common:** Normal markets (60-70% of time)
- **Crash Bottom:** After >10% drop, IV >80%, RSI <30 (5-10% of time)
- **High Consolidation:** Sideways 2+ weeks, high IV vs realized vol (20-30% of time)
- **Rally Fading:** After >15% rally, RSI >70, at resistance (2-5% of time) - **USE SMALL POSITIONS**

**Frequency:** AAA级 is rare by design (2-5% of Level 2 combos in normal markets). See `MARKET_SCENES.md` for detailed documentation on scene selection, trading strategies, and risk management.

---

### Bull Call Spread (看涨)
- **Direction:** Bullish
- **Structure:** Buy lower strike Call, Sell higher strike Call
- **Max Profit:** Width - Net Cost (when price > sell strike)
- **Max Loss:** Net Cost (when price < buy strike)

### Bear Put Spread (看跌)
- **Direction:** Bearish
- **Structure:** Buy higher strike Put, Sell lower strike Put
- **Max Profit:** Width - Net Cost (when price < sell strike)
- **Max Loss:** Net Cost (when price > buy strike)

---

## Matching Process

### Step 1: Data Fetching
1. Fetch all options for the product from eastmoney API
2. Parse option codes to extract strike, type (Call/Put), and month
3. Apply volume filter (`--min-vol`) to remove illiquid options

### Step 2: Group by Month
1. Group options by expiration month
2. For each month, separate Calls and Puts
3. Sort by strike price

### Step 3: Generate Pairs
For each month:
- **Bull Call Spreads:** For each pair of Calls (buy lower strike, sell higher strike)
- **Bear Put Spreads:** For each pair of Puts (buy higher strike, sell lower strike)

### Step 4: Apply Formulas
For each pair, calculate all three formula values and assign quality levels.

### Step 5: Apply Filters
Combos are filtered by:
1. **Level filter:** Remove combos above `--level` threshold
2. **Delta filter:** Remove combos where any leg has |delta| < `--min-delta`
3. **Liquidity filter:** Min leg volume ≥ `--min-vol`, Max leg volume ≥ `--min-vol × 10`
4. **Risk-reward filter:** Remove combos with RR < `--min-rr`
5. **Profit filter:** Remove combos with max_profit < `--min-profit`

### Step 6: Sort and Truncate
- Sort by risk-reward ratio (highest first)
- Keep only top `--top` combos per level per formula

---

## Output

All output goes to `result/` folder:
- `result/scan_report.html` - HTML report with all matched combos
- `result/scan_report_{product}.json` - Per-product JSON (when using `-F json`)

### HTML Report Features
- **Tab 1:** Group by product, then by formula
- **Tab 2:** All combos sorted by risk-reward ratio
- Collapsible sections for each formula/level
- Color-coded quality levels (green=1, yellow=2, red=3/4)

---

## Supported Products

**65 products across 6 exchanges:**

| Exchange | Code | Products |
|----------|------|----------|
| **上期所 (SHFE)** | 151 | 沪铜, 橡胶, 沪金, 沪铝, 沪锌, 螺纹钢, 沪银, 丁二烯胶, 沪铅, 沪镍, 沪锡, 氧化铝, 铸造铝, 胶版纸, 燃油, 沥青, 纸浆 |
| **大商所 (DCE)** | 140 | 豆粕, 玉米, 铁矿石, LPG, 聚丙烯, PVC, 塑料, 棕榈油, 豆一, 豆二, 豆油, 乙二醇, 苯乙烯, 鸡蛋, 淀粉, 生猪, 原木, 纯苯, 焦煤 |
| **郑商所 (CZCE)** | 141 | 白糖, 棉花, 甲醇, PTA, 菜粕, 动力煤, 菜油, 花生, 对二甲苯, 烧碱, 硅铁, 锰硅, 苹果, 尿素, 纯碱, 短纤, 玻璃, 红枣, 瓶片, 丙烯 |
| **上期能源 (INE)** | 163 | 原油 |
| **广期所 (GFEX)** | 226 | 工业硅, 碳酸锂, 多晶硅, 铂, 钯 |
| **中金所 (CFFEX)** | 221 | 沪深300 (if), 中证1000 (im), 上证50 (ih) |

### Symbol Aliases

You can use either Chinese names or English symbols:
- `燃油` or `fu`
- `沪铜` or `cu`
- `沪深300` or `if`
- `中证1000` or `im`
- `上证50` or `ih`

---

## Performance

Compared to the Python implementation:
- ~10-50x faster for large option chains
- No GIL overhead
- Better memory efficiency

Benchmark on 燃油 (444 options):
- Python (fetch + scan): ~2-3 seconds
- Rust (fetch + scan): ~1-1.5 seconds (including network I/O)
- Rust (scan only): ~50-100ms

---

## Testing

```bash
cargo test
```

---

## LLM Analysis

Enable with `--llm` flag. Configure via `.env`:

```
VOLCENGINE_API_KEY=your-key
VOLCENGINE_MODEL_SEED=ep-xxxxx
LLM_TIMEOUT=120
```

**API Endpoint:** `https://ark.cn-beijing.volces.com/api/v3/chat/completions`

LLM provides analysis for each combo:
- Structure and risk-reward characteristics
- Suitable market conditions
- Main risk points
