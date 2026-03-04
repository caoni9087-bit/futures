# Options Spread Scanner (Rust)

A high-performance options spread scanner written in Rust. Scans option chains for optimal bull call and bear put spreads based on three quantitative formulas.

## Features

- **Direct API fetching** from eastmoney.com (62 products across 5 exchanges)
- **Three formulas** for evaluating spread combinations:
  1. **Cost-Width Ratio** (成本宽度比): Net cost / spread width
  2. **IV Skew Arbitrage** (IV偏度套利): Sell leg IV - Buy leg IV
  3. **Delta Combo** (Delta胜率搭配): |Buy Delta| - |Sell Delta|

- **Four quality levels** for each formula:
  - Level 1: 完美 (Perfect)
  - Level 2: 及格 (Passing)
  - Level 3: 勉强 (Marginal)
  - Level 4: 全部 (All)

- **HTML report generation** with modern styling
- **JSON output** for programmatic use
- **Multi-month scanning** with automatic filtering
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
# Scan a single product (default batch size 5)
./target/release/spread-scanner --product 燃油 --level 2

# Custom batch size for LLM analysis
./target/release/spread-scanner --product 沪铜 --batch 10

# All products (combined HTML + batch LLM analysis)
./target/release/spread-scanner
# Output: result/scan_report.html
```

**Available Flags**

- `-p, --product <PRODUCT>` — Product name (e.g. 燃油, 沪铜, 豆粕). **If omitted, scans ALL 62 products.**
- `-m, --months <MONTHS>` — Number of months to scan (default: 1)
- `-f, --formula <FORMULA>` — Filter: all, cost_width, iv_skew, delta (default: all)
- `-l, --level <LEVEL>` — Max level 1-4 (default: 2)
- `-t, --top <TOP>` — Top N per level (default: 10)
- `-b, --batch <BATCH>` — LLM batch size for analysis (default: 5)
- `-F, --format <FORMAT>` — Output format: json or html (default: html)
- `-o, --output <OUTPUT>` — Output file name, saved to result/ folder (default: scan_report)

**LLM Analysis**

LLM analysis is enabled by default with batch mode (default batch size: 5). Configure via `.env` file:
```
OPENAI_API_KEY=your-key
OPENAI_BASE_URL=https://openai-proxy.miracleplus.com/v1
LLM_MODEL=gemini-3-pro-preview
LLM_TIMEOUT=120
```

**HTML Output**

- **Product sections**: Expanded by default, click header to collapse
- **Level sections (1-4)**: Collapsed by default, click to expand
- Each combo includes AI analysis from LLM
- Combo count shown in headers

### Input Format

Not applicable - the scanner now fetches data directly from the eastmoney API.

### Python Integration

```python
import subprocess

# Scan a single product
subprocess.run([
    "./target/release/spread-scanner",
    "--product", "燃油",
    "--level", "2",
])

# Scan all products
subprocess.run([
    "./target/release/spread-scanner",
    "--level", "2",
])
# Output: result/scan_report.html
```

## Output

All output goes to `result/` folder:
- `result/scan_report.html` - Combined HTML report with all matched combos + LLM analysis
- `result/scan_report_{product}.json` - Per-product JSON files (when using `-F json`)

## Performance

Compared to the Python implementation:
- ~10-50x faster for large option chains
- No GIL overhead
- Better memory efficiency
- **Direct API fetching** eliminates Python→Rust data marshalling overhead

Benchmark on 燃油 (444 options):
- Python (fetch + scan): ~2-3 seconds
- Rust (fetch + scan): ~1-1.5 seconds (including network I/O)
- Rust (scan only): ~50-100ms

## Supported Products

**62 products across 5 exchanges:**

- **上期所 (SHFE)**: 沪铜, 橡胶, 沪金, 沪铝, 沪锌, 螺纹钢, 沪银, 丁二烯胶, 沪铅, 沪镍, 沪锡, 氧化铝, 铸造铝, 胶版纸, 燃油, 沥青, 纸浆
- **大商所 (DCE)**: 豆粕, 玉米, 铁矿石, LPG, 聚丙烯, PVC, 塑料, 棕榈油, 豆一, 豆二, 豆油, 乙二醇, 苯乙烯, 鸡蛋, 淀粉, 生猪, 原木, 纯苯, 焦煤
- **郑商所 (CZCE)**: 白糖, 棉花, 甲醇, PTA, 菜粕, 动力煤, 菜油, 花生, 对二甲苯, 烧碱, 硅铁, 锰硅, 苹果, 尿素, 纯碱, 短纤, 玻璃, 红枣, 瓶片, 丙烯
- **上期能源 (INE)**: 原油
- **广期所 (GFEX)**: 工业硅, 碳酸锂, 多晶硅, 铂, 钯

## Testing

```bash
cargo test
```

## Integration with Existing Code

The scanner is now a standalone tool that fetches data directly from the eastmoney API. No Python wrapper needed - just call the binary via subprocess.
