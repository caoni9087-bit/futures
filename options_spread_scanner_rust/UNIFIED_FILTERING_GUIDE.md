# Unified Filtering System - Complete Guide

## Overview

Both the **Vertical Spread Scanner** and **Iron Condor Scanner** now use the same unified filtering system, providing a consistent user experience across both strategies.

---

## Common CLI Flags

Both scanners share these core filtering flags:

| Flag | Short | Default | Description |
|------|-------|---------|-------------|
| `--symbol` | `-s` | (all) | Product name or symbol |
| `--months` | `-m` | 1 | Number of months to scan |
| `--level` | `-l` | 2 | Maximum quality level (1-4) |
| `--top` | `-t` | 10 | Top N results per quality level |
| `--min-vol` | | 100 | Minimum volume per leg (0 to disable) |
| `--min-delta` | | 0.05 | Minimum abs(delta) per leg (0 to disable) |
| `--min-rr` | | varies | Minimum risk-reward ratio (0 to disable) |
| `--min-profit` | | varies | Minimum max profit in yuan (0 to disable) |
| `--super-only` | | false | Show only Super Level 1 opportunities |
| `--output` | `-o` | varies | Output filename |
| `--format` | `-F` | html | Output format |

---

## Filtering Pipeline (7 Stages)

Both scanners apply filters in the same order:

### Stage 1: Volume Filter (`--min-vol`)
**Applied:** During option pair generation
**Purpose:** Ensure liquidity on all legs
**Default:** 100 (both scanners)

```bash
# Disable volume filter
--min-vol 0

# Strict liquidity requirement
--min-vol 500
```

### Stage 2: Delta Filter (`--min-delta`)
**Applied:** During option pair generation
**Purpose:** Avoid deep OTM options with low probability
**Default:** 0.05 (both scanners)

```bash
# Disable delta filter
--min-delta 0

# Only near-the-money options
--min-delta 0.10
```

### Stage 3: Quality Level Filter (`--level`)
**Applied:** After all combos are generated
**Purpose:** Filter by quality level (1-4)
**Default:** 2 (both scanners)

```bash
# Only perfect opportunities
--level 1

# Show all quality levels
--level 4
```

### Stage 4: Risk-Reward Filter (`--min-rr`)
**Applied:** During combo generation
**Purpose:** Ensure favorable risk-reward ratio
**Default:**
- Vertical Spreads: 3.0 (risk 1 to make 3+)
- Iron Condors: 0.3 (risk 3 to make 1)

```bash
# Disable risk-reward filter
--min-rr 0

# Very strict (vertical spreads)
--min-rr 5.0

# Strict (iron condors)
--min-rr 0.5
```

### Stage 5: Profit Filter (`--min-profit`)
**Applied:** During combo generation
**Purpose:** Ensure meaningful profit potential
**Default:**
- Vertical Spreads: 2000 yuan
- Iron Condors: 1000 yuan

```bash
# Disable profit filter
--min-profit 0

# High profit requirement
--min-profit 5000
```

### Stage 6: Top N Filter (`--top`)
**Applied:** After sorting
**Purpose:** Limit results per quality level
**Default:** 10 (both scanners)

```bash
# Show all results
--top 0

# Show only top 5 per level
--top 5
```

### Stage 7: Super Level 1 Filter (`--super-only`)
**Applied:** Final filter
**Purpose:** Show only exceptional opportunities
**Default:** false (both scanners)

```bash
# Show only Super Level 1
--super-only
```

---

## Scanner-Specific Flags

### Vertical Spread Scanner Only

| Flag | Default | Description |
|------|---------|-------------|
| `--formula` | all | Formula filter (cost_width, iv_skew, delta, all) |
| `--scene` | common | Market scene (common, crash_bottom, high_consolidation, rally_fading) |

### Iron Condor Scanner Only

| Flag | Default | Description |
|------|---------|-------------|
| `--min-credit-ratio` | 0.30 | Minimum credit-to-width ratio (30%) |
| `--max-short-delta` | 0.30 | Maximum total short delta (30%) |
| `--min-symmetry` | 0.80 | Minimum wing symmetry (80%) |
| `--target-delta` | 0.20 | Target delta for short legs |
| `--wing-width` | 100 | Wing width in points |
| `--scene` | common | Market scene (for Super Level 1 criteria) |

---

## Usage Examples

### Example 1: Maximum Opportunities (Both Scanners)

**Vertical Spreads:**
```bash
./target/release/spread-scanner --level 4 \
  --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0
```

**Iron Condors:**
```bash
./target/release/iron_condor_scanner --level 4 \
  --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0 \
  --min-credit-ratio 0.05 --max-short-delta 0.90 --min-symmetry 0.20
```

### Example 2: High Quality Only (Both Scanners)

**Vertical Spreads:**
```bash
./target/release/spread-scanner --level 1 \
  --min-vol 200 --min-delta 0.10 --min-rr 5.0 --min-profit 5000
```

**Iron Condors:**
```bash
./target/release/iron_condor_scanner --level 1 \
  --min-vol 200 --min-delta 0.10 --min-rr 0.5 --min-profit 3000 \
  --min-credit-ratio 0.40 --max-short-delta 0.25 --min-symmetry 0.85
```

### Example 3: Super Level 1 Only (Both Scanners)

**Vertical Spreads:**
```bash
./target/release/spread-scanner --super-only \
  --min-vol 50 --min-delta 0.03 --min-rr 2.0 --min-profit 1000
```

**Iron Condors:**
```bash
./target/release/iron_condor_scanner --super-only \
  --min-vol 50 --min-delta 0.03 --min-rr 0.2 --min-profit 500
```

### Example 4: Balanced Approach (Both Scanners)

**Vertical Spreads:**
```bash
./target/release/spread-scanner --level 2 \
  --min-vol 100 --min-delta 0.05 --min-rr 3.0 --min-profit 2000
```

**Iron Condors:**
```bash
./target/release/iron_condor_scanner --level 2 \
  --min-vol 100 --min-delta 0.05 --min-rr 0.3 --min-profit 1000
```

---

## Filter Presets

### Conservative (High Quality)

**Vertical Spreads:**
```bash
--level 1 --min-vol 200 --min-delta 0.10 --min-rr 5.0 --min-profit 5000
```

**Iron Condors:**
```bash
--level 1 --min-vol 200 --min-delta 0.10 --min-rr 0.5 --min-profit 3000 \
--min-credit-ratio 0.40 --max-short-delta 0.25 --min-symmetry 0.85
```

### Balanced (Default)

**Vertical Spreads:**
```bash
--level 2 --min-vol 100 --min-delta 0.05 --min-rr 3.0 --min-profit 2000
```

**Iron Condors:**
```bash
--level 2 --min-vol 100 --min-delta 0.05 --min-rr 0.3 --min-profit 1000 \
--min-credit-ratio 0.30 --max-short-delta 0.30 --min-symmetry 0.80
```

### Aggressive (More Opportunities)

**Vertical Spreads:**
```bash
--level 3 --min-vol 50 --min-delta 0.03 --min-rr 2.0 --min-profit 1000
```

**Iron Condors:**
```bash
--level 3 --min-vol 50 --min-delta 0.03 --min-rr 0.2 --min-profit 500 \
--min-credit-ratio 0.25 --max-short-delta 0.35 --min-symmetry 0.75
```

### Research (Maximum Data)

**Vertical Spreads:**
```bash
--level 4 --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0
```

**Iron Condors:**
```bash
--level 4 --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0 \
--min-credit-ratio 0.05 --max-short-delta 0.90 --min-symmetry 0.20
```

---

## Filter Interaction Matrix

| Filter Combination | Effect | Use Case |
|-------------------|--------|----------|
| `--level 1` + `--super-only` | Only Super Level 1 with Level 1 quality | Absolute best opportunities |
| `--level 4` + `--top 1` | Top 1 from each level (1-4) | Quick overview |
| `--min-vol 0` + `--min-delta 0.10` | All volumes, but near-the-money only | Illiquid but high probability |
| `--min-rr 0` + `--min-profit 5000` | Any risk-reward, but high profit | Large position sizing |
| `--super-only` + all filters at 0 | Pure Super Level 1 criteria | Maximum Super Level 1 opportunities |

---

## Comparison: Vertical Spreads vs Iron Condors

### Default Filter Values

| Filter | Vertical Spreads | Iron Condors | Reason |
|--------|-----------------|--------------|--------|
| `--min-vol` | 100 | 100 | Same liquidity requirement |
| `--min-delta` | 0.05 | 0.05 | Same probability threshold |
| `--min-rr` | 3.0 | 0.3 | Different risk profiles |
| `--min-profit` | 2000 | 1000 | Vertical spreads have higher profit potential |
| `--level` | 2 | 2 | Same quality baseline |
| `--top` | 10 | 10 | Same result limit |

### Risk-Reward Ratio Interpretation

**Vertical Spreads (--min-rr 3.0):**
- Risk 1 to make 3+
- Example: Risk ¥1,000 to make ¥3,000+
- Higher profit potential, lower win probability

**Iron Condors (--min-rr 0.3):**
- Risk 3 to make 1 (or credit/max_loss ≥ 0.3)
- Example: Risk ¥3,000 to make ¥1,000
- Lower profit potential, higher win probability

---

## Troubleshooting

### No Results Found

**Problem:** Scanner returns 0 results

**Solutions:**
1. **Relax volume filter:** `--min-vol 0` or `--min-vol 10`
2. **Relax delta filter:** `--min-delta 0` or `--min-delta 0.01`
3. **Relax risk-reward:** `--min-rr 0`
4. **Relax profit:** `--min-profit 0`
5. **Increase level:** `--level 4`
6. **Check product liquidity:** Some products have low option volume

### Too Many Results

**Problem:** Scanner returns too many results

**Solutions:**
1. **Strict quality:** `--level 1`
2. **Strict volume:** `--min-vol 500`
3. **Strict delta:** `--min-delta 0.10`
4. **Strict risk-reward:** `--min-rr 5.0` (vertical) or `--min-rr 0.5` (iron condor)
5. **Strict profit:** `--min-profit 5000`
6. **Limit results:** `--top 5`

### Only Low Quality Results

**Problem:** All results are Level 3-4

**Solutions:**
1. **Try different product:** Some products have better opportunities
2. **Adjust market scene:** `--scene crash_bottom` or `--scene high_consolidation`
3. **Relax filters:** Lower `--min-rr` or `--min-profit`
4. **Check market conditions:** Quality opportunities are market-dependent

---

## Best Practices

### 1. Start with Defaults

Both scanners have sensible defaults. Start with:
```bash
./target/release/spread-scanner --symbol 沪铝
./target/release/iron_condor_scanner --symbol 沪铝
```

### 2. Progressively Relax Filters

If no results, relax filters one at a time:
1. Volume: `--min-vol 50`
2. Delta: `--min-delta 0.03`
3. Risk-reward: `--min-rr 2.0` (vertical) or `--min-rr 0.2` (iron condor)
4. Profit: `--min-profit 1000`
5. Level: `--level 3`

### 3. Use Super Level 1 for Best Opportunities

```bash
# Find the absolute best
./target/release/spread-scanner --super-only
./target/release/iron_condor_scanner --super-only
```

### 4. Scan All Products Regularly

```bash
# Daily scan for all opportunities
./target/release/spread-scanner --level 2
./target/release/iron_condor_scanner --level 2
```

### 5. Adjust for Market Conditions

**Trending Market:**
```bash
./target/release/spread-scanner --scene common
```

**After Crash:**
```bash
./target/release/spread-scanner --scene crash_bottom
```

**Consolidating Market:**
```bash
./target/release/iron_condor_scanner --level 2
```

---

## Summary

The unified filtering system provides:

1. **Consistency:** Same flags and behavior across both scanners
2. **Flexibility:** 7-stage filtering pipeline with granular control
3. **Simplicity:** Sensible defaults for quick scans
4. **Power:** Advanced filters for research and optimization

**Key Principle:** Start with defaults, progressively adjust based on results.

---

**Happy Trading! 📈🦅**
