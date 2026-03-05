# Quick Start Guide

## Installation

```bash
cd /Users/daniel/Desktop/futures/options_spread_scanner_rust
cargo build --release
```

Binary location: `./target/release/spread-scanner`

---

## Basic Usage

### 1. Scan a Single Product
```bash
# Scan 沪铝 (Aluminum) with Level 2 filter
./target/release/spread-scanner --symbol 沪铝 --level 2

# Output: result/scan_report.html
```

### 2. Scan All Products
```bash
# Scan all 65 products across 6 exchanges
./target/release/spread-scanner --level 2

# This takes ~5-10 minutes
```

### 3. Conservative Strategy (High Quality Only)
```bash
./target/release/spread-scanner \
  --symbol 豆粕 \
  --level 1 \
  --min-rr 5.0 \
  --min-profit 5000
```

### 4. Balanced Strategy (Most Common)
```bash
./target/release/spread-scanner \
  --symbol 铁矿石 \
  --level 2 \
  --min-rr 3.0 \
  --min-profit 2000
```

---

## Understanding the Output

### Console Output
```
🚀 Fetching 沪铝 from 上期所 (SHFE) ...
📊 Fetched 458 options total
   364 期权因成交量 < 100 被过滤          # Volume filter
🔍 沪铝 扫描 53 条期权, 月份: 2604, 等级门槛: 2
   14 组合因 |delta| < 0.05 被过滤        # Delta filter
   2 组合因流动性不足被过滤               # Liquidity filter
   15 组合因盈亏比 < 3 被过滤             # Risk-reward filter
   4 组合因最大收益 < ¥2000 被过滤        # Profit filter
✅ 沪铝 找到 15 个组合
📄 HTML report saved: result/scan_report.html
```

### HTML Report (result/scan_report.html)

**Tab 1: 按品种聚合 (By Product)**
- Organized by product → formula → level
- Click to expand and see combos
- Each combo shows buy/sell legs, greeks, and formula scores

**Tab 2: 全部按盈亏比 (By Risk-Reward)**
- All combos sorted by risk-reward ratio
- Best opportunities at the top
- Great for cross-product comparison

---

## Reading Formula Descriptions

### Formula 1: Cost-Width Ratio (成本宽度比)
```
✅ ≤20% (15.0%) Δ0.20        # Perfect! Good cost + probability
⚠️ ≤20% (12.0%) 低Δ0.08      # Downgraded! Lottery ticket
```

### Formula 2: IV Skew Arbitrage (IV偏度套利)
```
✅ >8% (+10.5%) Vega加权      # Perfect! Vega-weighted IV advantage
✅ >8% (+9.2%)                # Perfect! Raw IV advantage
⚠️ >4% (+5.1%)                # Good but not perfect
```

### Formula 3: Delta Combo (Delta胜率搭配)
```
✅ 0.15~0.25 (0.20) 买Δ0.50 卖Δ0.30    # Perfect! Balanced
⚠️ 0.15~0.25 (0.20) 深虚Δ0.22          # Downgraded! Deep OTM
⚠️ 0.15~0.25 (0.20) 卖腿过虚Δ0.10      # Downgraded! Sell too OTM
```

---

## Common Flags

| Flag | Default | Description |
|------|---------|-------------|
| `--symbol` | all | Product name (e.g., 沪铝, 豆粕, 铁矿石) |
| `--level` | 2 | Max quality level (1=strict, 2=balanced, 3=permissive) |
| `--min-rr` | 3.0 | Minimum risk-reward ratio |
| `--min-profit` | 2000 | Minimum max profit in yuan |
| `--min-vol` | 100 | Minimum volume per option |
| `--min-delta` | 0.05 | Minimum \|delta\| per leg |
| `--top` | 10 | Top N combos per level |
| `--formula` | all | Filter by formula (cost_width, iv_skew, delta) |

---

## What's New (2026-03-05)

### Enhanced Formulas - "Triple Lock" System

All three formulas now work together to filter out:
- ❌ Lottery tickets (cheap but <5% win rate)
- ❌ Vega asymmetry (high IV diff but low vega capture)
- ❌ Deep OTM spreads (minimal probability)
- ❌ Minimal premium (selling too far OTM)

### Formula 1: Delta Filter
- Level 1 now requires `net_delta ≥ 0.15`
- Prevents "probability trap" (cheap but low win rate)
- Downgrade label: "低Δ"

### Formula 2: Vega Weighting
- Uses vega-weighted IV calculation
- Thresholds adjusted: 8%/4% (was 10%/5%)
- Accounts for vega asymmetry
- Label: "Vega加权"

### Formula 3: Quality Filters
- Level 1 requires `buy_delta ≥ 0.25` and `sell_delta ≥ 0.15`
- Distinguishes ATM→OTM from deep OTM spreads
- Downgrade labels: "深虚", "卖腿过虚", "卖腿极虚"

---

## Example Workflow

### Daily Morning Scan
```bash
# 1. Scan all products to find opportunities
./target/release/spread-scanner --level 2 --min-rr 4.0

# 2. Open result/scan_report.html in browser

# 3. Check Tab 2 (全部按盈亏比) for best risk-reward

# 4. For interesting products, do detailed scan
./target/release/spread-scanner --symbol 沪铝 --level 2 --top 20

# 5. Look for combos that are Level 1 on multiple formulas

# 6. Avoid downgrade labels ("深虚", "低Δ", "卖腿过虚")

# 7. Verify in your trading platform and execute
```

---

## Troubleshooting

### No Results Found
```
燃油 无匹配组合
```

**Solutions:**
1. Try `--level 2` (Level 1 is very strict)
2. Lower `--min-profit 1000`
3. Lower `--min-rr 2.0`
4. Lower `--min-vol 50`

### Too Many Results
```
✅ 豆粕 找到 150 个组合
```

**Solutions:**
1. Use `--level 1` (stricter)
2. Increase `--min-profit 5000`
3. Increase `--min-rr 5.0`
4. Reduce `--top 5`

---

## Documentation

- **README.md** - Full documentation with formula details
- **USAGE_GUIDE.md** - Comprehensive user guide with trading strategies
- **FORMULA_AUDIT_SUMMARY.md** - Technical audit summary
- **CHANGELOG.md** - Version history and changes
- **IMPLEMENTATION_SUMMARY.md** - Technical implementation details

---

## Support

For questions or issues:
- Check documentation files above
- Review HTML report for combo details
- Verify filters are appropriate for your strategy

---

## Tips

1. **Start with Level 2** - Level 1 is very strict and may return no results
2. **Check Multiple Formulas** - Combos that are Level 1 on 2+ formulas are highest quality
3. **Watch Downgrade Labels** - Understand what "深虚", "低Δ", etc. mean
4. **Diversify** - Don't put all capital in one product
5. **Verify Liquidity** - Check bid-ask spreads in your trading platform

---

**Happy Trading! 📈**
