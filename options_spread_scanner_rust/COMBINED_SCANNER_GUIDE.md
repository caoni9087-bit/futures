# Combined Scanner Guide

## Overview

The **Combined Scanner** runs both vertical spread and iron condor scanners in a single execution, outputting **only Super Level 1 (AAA级)** combos in a unified HTML report with complete audit tags.

## Quick Start

```bash
# Build
cargo build --release

# Standard mode (default filters, Super Level 1 only)
./target/release/combined-scanner

# Maximum mode (relaxed filters for MAXIMUM Super Level 1)
./target/release/combined-scanner --maximum

# Single product
./target/release/combined-scanner --symbol 沪铝

# Single product with maximum mode
./target/release/combined-scanner --symbol 沪深300 --maximum
```

## Command Line Flags

| Flag | Default | Description |
|------|---------|-------------|
| `--output` / `-o` | combined_report | Output filename (saved to result/) |
| `--symbol` / `-s` | (all) | Product name or symbol (e.g. 燃油, fu, 沪铜, cu) |
| `--months` / `-m` | 1 | Number of months to scan |
| `--maximum` | false | **Relax ALL filters** to get maximum Super Level 1 combos |
| `--scene` | common | Market scene: common, crash_bottom, high_consolidation, rally_fading |
| `--min-vol` | 100 | Minimum volume per option (ignored with --maximum) |
| `--min-delta` | 0.05 | Minimum \|delta\| for each leg (ignored with --maximum) |
| `--min-rr` | 3.0 | Minimum risk-reward ratio (ignored with --maximum) |
| `--min-profit` | 2000 | Minimum max profit in yuan (ignored with --maximum) |

## Mode Comparison

### Standard Mode (Default)
- Uses default filters: min-vol=100, min-delta=0.05, min-rr=3.0, min-profit=2000
- Outputs only Super Level 1 combos that pass quality filters
- **Use when:** You want high-quality AAA级 opportunities

```bash
./target/release/combined-scanner
./target/release/combined-scanner --symbol 沪铝
```

### Maximum Mode (`--maximum`)
- Relaxes ALL filters to 0 (except Super Level 1 criteria)
- Captures every possible Super Level 1 combo regardless of liquidity/profit
- **Use when:** You want to see ALL AAA级 opportunities, even low-liquidity ones

```bash
./target/release/combined-scanner --maximum
./target/release/combined-scanner --symbol 沪深300 --maximum
```

## Market Scenes

The `--scene` flag adapts Super Level 1 criteria to different market conditions:

### Common (常规行情) - Default
Balanced strategy for normal markets:
- Cost-Width ≤ 25%
- IV Skew ≥ 5%
- Net Delta: 0.15 ~ 0.25
- Buy Delta: 0.30 ~ 0.55

```bash
./target/release/combined-scanner --scene common
```

### Crash Bottom (暴跌抄底)
Aggressive rebound capture after panic selling:
- Cost-Width ≤ 30% (relaxed for high IV)
- IV Skew ≥ 0% (just avoid getting ripped off)
- Net Delta: 0.25 ~ 0.35 (aggressive)
- Buy Delta: 0.45 ~ 0.60 (higher win probability)

```bash
./target/release/combined-scanner --maximum --scene crash_bottom
```

### High Consolidation (高位震荡)
Defensive theta harvesting in sideways markets:
- Cost-Width ≤ 20% (strict)
- IV Skew ≥ 8% (core profit source)
- Net Delta: 0.10 ~ 0.15 (defensive)
- Buy Delta: 0.25 ~ 0.40 (slightly OTM)

```bash
./target/release/combined-scanner --maximum --scene high_consolidation
```

### Rally Fading (暴涨摸高)
High risk-reward gravity plays after explosive rallies:
- Cost-Width ≤ 15% (extremely strict, 1:5+ payoff)
- IV Skew ≥ 2% (Put IV crushed after rallies)
- Net Delta: 0.10 ~ 0.20 (lottery position)
- Buy Delta: 0.25 ~ 0.35 (wait for gravity)

```bash
./target/release/combined-scanner --maximum --scene rally_fading
```

## Output Report

### File Location
`result/combined_report.html`

### Report Structure

#### 1. Summary Section
- Total products scanned
- Total AAA级 combos found
- Breakdown: Vertical Spreads vs Iron Condors

#### 2. Vertical Spreads Section (📈)
All Super Level 1 vertical spreads (Bull Call / Bear Put):
- Grouped by product
- Each combo shows:
  - Direction and month
  - Buy/Sell leg details (code, strike, price, IV, Delta)
  - Metrics (net cost, risk-reward, max profit)
  - Super Level 1 description
  - **Audit Tags** (4 phases)

#### 3. Iron Condors Section (🦅)
All Super Level 1 iron condors (Asymmetric):
- Grouped by product
- Each combo shows:
  - 4-leg structure (Buy Call, Sell Call, Sell Put, Buy Put)
  - Metrics (credit ratio, premium, profit zone, efficiency, IV skew, net delta)
  - Super Level 1 description
  - **Audit Tags** (4 phases)

## Audit Tags

Each Super Level 1 combo includes comprehensive audit tags:

### Vertical Spreads Audit Tags

**Phase 1: 趋势确认 (展示项)**
- 均线排列审计 (grey) - Manual check: MA alignment
- 动能放量审计 (grey) - Manual check: Volume confirmation
- 波动率环境审计 (grey) - Manual check: IV Rank < 50%

**Phase 2: 组合构建 (数学指标)**
- 性价比审计 (red/grey) - Cost-Width ratio check
- 胜率平衡审计 (red/grey) - Net Delta 0.15~0.25
- 质量门槛审计 (red/grey) - Buy Delta 0.30~0.55
- 偏度套利审计 (red/grey) - IV Skew ≥ 5%

**Phase 3: 执行质量**
- 流动性磨损审计 (red/grey) - Slippage < 10% of cost
- 持仓深度审计 (red/grey) - Volume > 500 per leg
- 时间衰减审计 (grey) - Manual check: 20~45 DTE

**Phase 4: 管理与特别通行证 (提示项)**
- 止盈止损设定 (grey) - Exit at 50-75% profit
- 时间止损预警 (grey) - Exit after 10 days if no breakout
- 牛市偏度提示 (grey) - Exploit Call IV inflation
- 熊市膨胀提示 (grey) - Allow 30% cost ratio in crashes

### Iron Condors Audit Tags

**Phase 1: 市场环境 (展示项)**
- 震荡区间确认 (grey) - Manual check: Range-bound market
- 波动率环境 (grey) - Manual check: IV Rank > 50%

**Phase 2: 组合构建 (数学指标)**
- 效率分数审计 (red/grey) - Efficiency Score ≥ 0.55
- IV偏度审计 (red/grey) - IV Skew Gap > 8%
- 平衡因子审计 (red/grey) - Balance Factor 50%~80%
- Delta负相关审计 (red/grey) - Net Delta ≈ 0 (±0.05)

**Phase 3: 执行质量**
- 流动性磨损审计 (red/grey) - Min volume ≥ 50
- 事件审计 (grey) - Manual check: No major events

**Phase 4: 管理与风险提示**
- 止盈管理 (grey) - Exit at 30-50% max profit or 50% time
- 止损设定 (grey) - Exit if price breaks short strike
- 调整策略 (grey) - Roll or close when price approaches short strike

### Tag Colors
- **Grey (pass)**: Informational or manual check required
- **Red (fail)**: Computed check that passed (rule met)

## Examples

### Example 1: Scan All Products (Standard Mode)
```bash
./target/release/combined-scanner
```
Output: All Super Level 1 combos across 65 products with default quality filters

### Example 2: Maximum AAA级 for Single Product
```bash
./target/release/combined-scanner --symbol 沪深300 --maximum
```
Output: Every possible Super Level 1 combo for 沪深300, ignoring liquidity/profit filters

### Example 3: Crash Bottom Fishing (All Products)
```bash
./target/release/combined-scanner --maximum --scene crash_bottom
```
Output: All AAA级 combos optimized for post-crash rebound capture

### Example 4: Custom Filters (Without Maximum)
```bash
./target/release/combined-scanner \
  --min-vol 50 \
  --min-delta 0.03 \
  --min-rr 2.0 \
  --min-profit 1000
```
Output: Super Level 1 combos with relaxed but reasonable filters

### Example 5: High Consolidation Strategy
```bash
./target/release/combined-scanner --symbol 焦煤 --maximum --scene high_consolidation
```
Output: AAA级 combos for 焦煤 optimized for sideways theta harvesting

## Performance

- **Speed**: ~1-2 seconds per product (including network I/O)
- **All products**: ~2-3 minutes for 65 products
- **Output**: Single HTML file with all results

## Tips

1. **Start with standard mode** to see high-quality opportunities
2. **Use --maximum** when markets are quiet and you want more options
3. **Match scene to market conditions** for optimal parameter tuning
4. **Check audit tags** - red tags indicate potential issues
5. **Grey tags require manual verification** - don't skip them!

## Comparison with Individual Scanners

| Feature | Combined Scanner | Spread Scanner | Iron Condor Scanner |
|---------|-----------------|----------------|---------------------|
| Output | Super Level 1 only | All levels | All levels |
| Strategies | Both | Vertical spreads | Iron condors |
| Report | Unified HTML | Separate HTML | Separate HTML |
| Audit Tags | ✓ Both | ✓ Spreads | ✓ Iron Condors |
| Maximum Mode | ✓ | Manual filters | Manual filters |

## When to Use Combined Scanner

✅ **Use Combined Scanner when:**
- You want to see the best opportunities from both strategies
- You only care about Super Level 1 (AAA级) combos
- You want a single unified report
- You want to compare directional vs neutral strategies

❌ **Use Individual Scanners when:**
- You want to see all quality levels (Level 1-4)
- You need detailed analysis of a specific strategy
- You want LLM analysis (not yet supported in combined scanner)
- You need JSON output for further processing
