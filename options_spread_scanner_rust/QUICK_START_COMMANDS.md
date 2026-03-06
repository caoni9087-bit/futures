# Quick Start Commands - Updated

## Overview

This document provides the most commonly used commands for both Vertical Spreads and Iron Condors, including maximum combination commands.

---

## Iron Condors - Quick Commands

### Basic Scans

**Default scan (single product):**
```bash
./target/release/iron_condor_scanner --symbol 沪深300
```

**Scan all products:**
```bash
./target/release/iron_condor_scanner
```

### Maximum Combinations

**Maximum iron condor combos (single product):**
```bash
./target/release/iron_condor_scanner --symbol 沪深300 --level 4 \
  --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0 \
  --min-credit-ratio 0.05 --max-short-delta 0.90 --min-symmetry 0.20
```

**Maximum iron condor combos (all products):**
```bash
./target/release/iron_condor_scanner --level 4 \
  --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0 \
  --min-credit-ratio 0.05 --max-short-delta 0.90 --min-symmetry 0.20
```

### Super Level 1 (Asymmetric Iron Condor)

**Default Super Level 1:**
```bash
./target/release/iron_condor_scanner --super-only
```

**Maximum Super Level 1 combos:**
```bash
./target/release/iron_condor_scanner --super-only \
  --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0 \
  --level 4 --top 0
```

---

## Vertical Spreads - Quick Commands

### Basic Scans

**Default scan (single product):**
```bash
./target/release/spread-scanner --symbol 沪深300
```

**Scan all products:**
```bash
./target/release/spread-scanner
```

### Maximum Combinations

**Maximum vertical spread combos (single product):**
```bash
./target/release/spread-scanner --symbol 沪深300 --level 4 \
  --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0
```

**Maximum vertical spread combos (all products):**
```bash
./target/release/spread-scanner --level 4 \
  --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0
```

### Super Level 1 (AAA级)

**Default Super Level 1:**
```bash
./target/release/spread-scanner --super-only
```

**Maximum Super Level 1 combos:**
```bash
./target/release/spread-scanner --super-only \
  --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0 \
  --level 4 --top 0
```

**Maximum Super Level 1 by scene:**
```bash
# Common scene
./target/release/spread-scanner --super-only --scene common \
  --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0

# Crash bottom
./target/release/spread-scanner --super-only --scene crash_bottom \
  --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0

# High consolidation
./target/release/spread-scanner --super-only --scene high_consolidation \
  --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0

# Rally fading
./target/release/spread-scanner --super-only --scene rally_fading \
  --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0
```

---

## Filter Presets

### Conservative (High Quality)

**Vertical Spreads:**
```bash
./target/release/spread-scanner --symbol 沪深300 --level 1 \
  --min-vol 200 --min-delta 0.10 --min-rr 5.0 --min-profit 5000
```

**Iron Condors:**
```bash
./target/release/iron_condor_scanner --symbol 沪深300 --level 1 \
  --min-vol 200 --min-delta 0.10 --min-rr 0.5 --min-profit 3000 \
  --min-credit-ratio 0.40 --max-short-delta 0.25 --min-symmetry 0.85
```

### Balanced (Default)

**Vertical Spreads:**
```bash
./target/release/spread-scanner --symbol 沪深300 --level 2 \
  --min-vol 100 --min-delta 0.05 --min-rr 3.0 --min-profit 2000
```

**Iron Condors:**
```bash
./target/release/iron_condor_scanner --symbol 沪深300 --level 2 \
  --min-vol 100 --min-delta 0.05 --min-rr 0.3 --min-profit 1000 \
  --min-credit-ratio 0.30 --max-short-delta 0.30 --min-symmetry 0.80
```

### Aggressive (More Opportunities)

**Vertical Spreads:**
```bash
./target/release/spread-scanner --symbol 沪深300 --level 3 \
  --min-vol 50 --min-delta 0.03 --min-rr 2.0 --min-profit 1000
```

**Iron Condors:**
```bash
./target/release/iron_condor_scanner --symbol 沪深300 --level 3 \
  --min-vol 50 --min-delta 0.03 --min-rr 0.2 --min-profit 500 \
  --min-credit-ratio 0.25 --max-short-delta 0.35 --min-symmetry 0.75
```

---

## Daily Workflow

### Morning Scan (Directional Opportunities)

```bash
# Scan all products for vertical spreads
./target/release/spread-scanner --level 2

# Find AAA级 opportunities
./target/release/spread-scanner --super-only \
  --min-vol 50 --min-delta 0.03 --min-rr 2.0 --min-profit 1000
```

### Afternoon Scan (Range-Bound Opportunities)

```bash
# Scan all products for iron condors
./target/release/iron_condor_scanner --level 2

# Find Super Level 1 opportunities
./target/release/iron_condor_scanner --super-only \
  --min-vol 50 --min-delta 0.03 --min-rr 0.2 --min-profit 500
```

---

## Troubleshooting

### No Results Found

If you get no results, try these commands in order:

**Step 1: Relax volume filter**
```bash
--min-vol 50  # or --min-vol 0
```

**Step 2: Relax delta filter**
```bash
--min-delta 0.03  # or --min-delta 0
```

**Step 3: Increase level**
```bash
--level 3  # or --level 4
```

**Step 4: Use maximum combos command**
```bash
# Vertical Spreads
./target/release/spread-scanner --symbol 沪深300 --level 4 \
  --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0

# Iron Condors
./target/release/iron_condor_scanner --symbol 沪深300 --level 4 \
  --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0 \
  --min-credit-ratio 0.05 --max-short-delta 0.90 --min-symmetry 0.20
```

---

## Key Differences

### Risk-Reward Ratio

**Vertical Spreads (--min-rr 3.0):**
- Risk 1 to make 3+
- Example: Risk ¥1,000 to make ¥3,000+

**Iron Condors (--min-rr 0.3):**
- Risk 3 to make 1
- Example: Risk ¥3,000 to make ¥1,000

### Minimum Profit

**Vertical Spreads (--min-profit 2000):**
- Higher default due to higher profit potential

**Iron Condors (--min-profit 1000):**
- Lower default due to premium collection strategy

---

## Summary

**Most Common Commands:**

1. **Default scan:** `./target/release/iron_condor_scanner --symbol 沪深300`
2. **Maximum combos:** Add `--level 4 --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0`
3. **Super Level 1:** Add `--super-only`
4. **Maximum Super Level 1:** Combine both

**Quick Copy:**
```bash
# Maximum iron condor combos
./target/release/iron_condor_scanner --symbol 沪深300 --level 4 --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0 --min-credit-ratio 0.05 --max-short-delta 0.90 --min-symmetry 0.20

# Maximum Super Level 1
./target/release/iron_condor_scanner --super-only --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0 --level 4 --top 0
```

---

**Quick Start Complete! 🚀**
