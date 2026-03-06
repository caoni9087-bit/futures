# Quick Reference - Maximum Combinations Commands

## Overview

This guide provides quick commands to get the maximum number of combinations for both Vertical Spreads and Iron Condors.

---

## Vertical Spreads - Maximum Combinations

### Single Product (Maximum Combos)

```bash
./target/release/spread-scanner --symbol 沪深300 --level 4 \
  --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0
```

### All Products (Maximum Combos)

```bash
./target/release/spread-scanner --level 4 \
  --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0
```

### Maximum AAA级 (Super Level 1)

```bash
./target/release/spread-scanner --super-only \
  --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0 \
  --level 4 --top 0
```

### Maximum AAA级 by Scene

**Common (常规行情):**
```bash
./target/release/spread-scanner --super-only --scene common \
  --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0
```

**Crash Bottom (暴跌抄底):**
```bash
./target/release/spread-scanner --super-only --scene crash_bottom \
  --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0
```

**High Consolidation (高位震荡):**
```bash
./target/release/spread-scanner --super-only --scene high_consolidation \
  --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0
```

**Rally Fading (暴涨摸高):**
```bash
./target/release/spread-scanner --super-only --scene rally_fading \
  --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0
```

---

## Iron Condors - Maximum Combinations

### Single Product (Maximum Combos)

```bash
./target/release/iron_condor_scanner --symbol 沪深300 --level 4 \
  --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0 \
  --min-credit-ratio 0.05 --max-short-delta 0.90 --min-symmetry 0.20 \
  --wing-width 200 --target-delta 0.25
```

### All Products (Maximum Combos)

```bash
./target/release/iron_condor_scanner --level 4 \
  --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0 \
  --min-credit-ratio 0.05 --max-short-delta 0.90 --min-symmetry 0.20 \
  --wing-width 200 --target-delta 0.25
```

### Maximum Super Level 1 (Asymmetric Iron Condor)

```bash
./target/release/iron_condor_scanner --super-only \
  --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0 \
  --level 4 --top 0
```

### Maximum Super Level 1 (All Products)

```bash
./target/release/iron_condor_scanner --super-only \
  --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0 \
  --level 4 --top 0
```

---

## Comparison: Default vs Maximum

### Vertical Spreads

| Filter | Default | Maximum |
|--------|---------|---------|
| `--level` | 2 | 4 |
| `--top` | 10 | 0 (unlimited) |
| `--min-vol` | 100 | 0 |
| `--min-delta` | 0.05 | 0 |
| `--min-rr` | 3.0 | 0 |
| `--min-profit` | 2000 | 0 |

### Iron Condors

| Filter | Default | Maximum |
|--------|---------|---------|
| `--level` | 2 | 4 |
| `--top` | 10 | 0 (unlimited) |
| `--min-vol` | 100 | 0 |
| `--min-delta` | 0.05 | 0 |
| `--min-rr` | 0.3 | 0 |
| `--min-profit` | 1000 | 0 |
| `--min-credit-ratio` | 0.30 | 0.05 |
| `--max-short-delta` | 0.30 | 0.90 |
| `--min-symmetry` | 0.80 | 0.20 |
| `--wing-width` | 100 | 200 |
| `--target-delta` | 0.20 | 0.25 |

---

## Balanced Approach (Recommended)

### Vertical Spreads (Relaxed but Reasonable)

```bash
./target/release/spread-scanner --symbol 沪深300 --level 3 \
  --min-vol 50 --min-delta 0.03 --min-rr 2.0 --min-profit 1000
```

### Iron Condors (Relaxed but Reasonable)

```bash
./target/release/iron_condor_scanner --symbol 沪深300 --level 3 \
  --min-vol 50 --min-delta 0.03 --min-rr 0.2 --min-profit 500 \
  --min-credit-ratio 0.25 --max-short-delta 0.35 --min-symmetry 0.75
```

---

## Progressive Relaxation Strategy

If you get no results, progressively relax filters in this order:

### Step 1: Relax Volume
```bash
--min-vol 50  # or --min-vol 0
```

### Step 2: Relax Delta
```bash
--min-delta 0.03  # or --min-delta 0
```

### Step 3: Relax Risk-Reward
```bash
--min-rr 2.0  # (vertical) or --min-rr 0.2 (iron condor)
```

### Step 4: Relax Profit
```bash
--min-profit 1000  # (vertical) or --min-profit 500 (iron condor)
```

### Step 5: Increase Level
```bash
--level 3  # or --level 4
```

### Step 6: Iron Condor Specific - Relax Audit Filters
```bash
--min-credit-ratio 0.25
--max-short-delta 0.35
--min-symmetry 0.75
```

---

## One-Liner Commands (Copy & Paste)

### Vertical Spreads

**Maximum Combos:**
```bash
./target/release/spread-scanner --symbol 沪深300 --level 4 --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0
```

**Maximum AAA级:**
```bash
./target/release/spread-scanner --super-only --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0 --level 4 --top 0
```

### Iron Condors

**Maximum Combos:**
```bash
./target/release/iron_condor_scanner --symbol 沪深300 --level 4 --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0 --min-credit-ratio 0.05 --max-short-delta 0.90 --min-symmetry 0.20 --wing-width 200 --target-delta 0.25
```

**Maximum Super Level 1:**
```bash
./target/release/iron_condor_scanner --super-only --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0 --level 4 --top 0
```

---

## Filter Presets (Quick Copy)

### Conservative
```bash
# Vertical Spreads
--level 1 --min-vol 200 --min-delta 0.10 --min-rr 5.0 --min-profit 5000

# Iron Condors
--level 1 --min-vol 200 --min-delta 0.10 --min-rr 0.5 --min-profit 3000 --min-credit-ratio 0.40 --max-short-delta 0.25 --min-symmetry 0.85
```

### Balanced (Default)
```bash
# Vertical Spreads
--level 2 --min-vol 100 --min-delta 0.05 --min-rr 3.0 --min-profit 2000

# Iron Condors
--level 2 --min-vol 100 --min-delta 0.05 --min-rr 0.3 --min-profit 1000 --min-credit-ratio 0.30 --max-short-delta 0.30 --min-symmetry 0.80
```

### Aggressive
```bash
# Vertical Spreads
--level 3 --min-vol 50 --min-delta 0.03 --min-rr 2.0 --min-profit 1000

# Iron Condors
--level 3 --min-vol 50 --min-delta 0.03 --min-rr 0.2 --min-profit 500 --min-credit-ratio 0.25 --max-short-delta 0.35 --min-symmetry 0.75
```

### Maximum (Research)
```bash
# Vertical Spreads
--level 4 --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0

# Iron Condors
--level 4 --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0 --min-credit-ratio 0.05 --max-short-delta 0.90 --min-symmetry 0.20
```

---

## Common Use Cases

### Daily Scan (All Products)

**Morning - Directional Opportunities:**
```bash
./target/release/spread-scanner --level 2
```

**Afternoon - Range-Bound Opportunities:**
```bash
./target/release/iron_condor_scanner --level 2
```

### Weekly Research (Maximum Data)

**Vertical Spreads:**
```bash
./target/release/spread-scanner --level 4 --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0 > weekly_spreads.log
```

**Iron Condors:**
```bash
./target/release/iron_condor_scanner --level 4 --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0 --min-credit-ratio 0.05 --max-short-delta 0.90 --min-symmetry 0.20 > weekly_condors.log
```

### Super Level 1 Hunt (Daily)

**Vertical Spreads:**
```bash
./target/release/spread-scanner --super-only --min-vol 50 --min-delta 0.03 --min-rr 2.0 --min-profit 1000
```

**Iron Condors:**
```bash
./target/release/iron_condor_scanner --super-only --min-vol 50 --min-delta 0.03 --min-rr 0.2 --min-profit 500
```

---

## Tips

1. **Start with defaults** - Most of the time, default filters work well
2. **Progressively relax** - If no results, relax filters one at a time
3. **Use maximum for research** - Understand what's available in the market
4. **Use Super Level 1 for best opportunities** - These are rare but high quality
5. **Scan all products regularly** - Opportunities rotate across products

---

**Quick Reference Complete! 📋**
