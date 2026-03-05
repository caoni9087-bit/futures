# Options Spread Scanner (Rust)

A high-performance options spread scanner written in Rust. Scans option chains for optimal bull call and bear put spreads based on three quantitative formulas.

## Features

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

- **Smart filtering** by volume, delta, risk-reward, and profit
- **HTML report generation** with modern styling
- **Rate-limited API calls** (100ms between pages)

## Build

```bash
cd options_spread_scanner_rust
cargo build --release
```

The binary will be at `target/release/spread-scanner`.

## Usage

### Command Line

```bash
# Scan a single product
./target/release/spread-scanner --symbol 燃油 --level 2

# Scan with custom filters
./target/release/spread-scanner --symbol 沪铜 --min-profit 5000 --min-rr 5.0

# Scan all products
./target/release/spread-scanner
# Output: result/scan_report.html
```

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

---

## Formula Logic

### 1. Cost-Width Ratio (成本宽度比)

**Formula:**
```
value = net_cost / width = (buy_price - sell_price) / |sell_strike - buy_strike|
```

**Interpretation:** Lower is better. Represents the cost efficiency of the spread.

**Level Thresholds:**
| Level | Name | Threshold | Meaning |
|-------|------|-----------|---------|
| 1 | 完美 | ≤ 20% | Risk-reward ratio ≥ 1:4 (pay 1 to gain 4) |
| 2 | 及格 | ≤ 33% | Professional passing line (risk-reward ≥ 1:2) |
| 3 | 勉强 | ≤ 40% | Acceptable but not ideal |
| 4 | 全部 | > 40% | All remaining combos |

**Example:**
- Buy Call @ strike 3000 for 50 points
- Sell Call @ strike 3100 for 30 points
- Net cost = 50 - 30 = 20 points
- Width = 100 points
- Cost-Width = 20/100 = 20% → **Level 1 (完美)**

---

### 2. IV Skew Arbitrage (IV偏度套利)

**Formula:**
```
value = sell_iv - buy_iv
```

**Interpretation:** Higher is better. Positive value means selling the more expensive (higher IV) option.

**Level Thresholds:**
| Level | Name | Threshold | Meaning |
|-------|------|-----------|---------|
| 1 | 完美 | > 10% | Epic arbitrage - sell leg IV is 10%+ higher |
| 2 | 及格 | > 5% | Clear bubble - significant IV difference |
| 3 | 勉强 | > 0% | Selling more expensive than buying |
| 4 | 全部 | ≤ 0% | All remaining (buying higher IV) |

**Example:**
- Buy Call with IV = 25%
- Sell Call with IV = 38%
- IV Skew = 38% - 25% = 13% → **Level 1 (完美)**

---

### 3. Delta Combo (Delta胜率搭配)

**Formula:**
```
value = |buy_delta| - |sell_delta|
```

**Interpretation:** Target value around 0.20. This balances probability of profit with premium received.

**Level Thresholds:**
| Level | Name | Range | Meaning |
|-------|------|-------|---------|
| 1 | 完美 | 0.15 ~ 0.25 | Golden zone - optimal delta spread |
| 2 | 及格 | 0.10 ~ 0.35 | Acceptable range |
| 3 | 勉强 | > 0 | Positive delta spread |
| 4 | 全部 | ≤ 0 | All remaining |

**Example:**
- Buy Call with delta = 0.45
- Sell Call with delta = 0.25
- Delta spread = |0.45| - |0.25| = 0.20 → **Level 1 (完美)**

---

## Spread Types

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
