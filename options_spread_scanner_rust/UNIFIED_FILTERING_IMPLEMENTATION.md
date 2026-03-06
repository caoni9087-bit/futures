# Unified Filtering System - Implementation Summary

## Overview

The Iron Condor scanner now uses the same filtering system as the Vertical Spread scanner, providing a consistent user experience across both strategies.

---

## Implementation Complete ✅

### New CLI Flags Added to Iron Condor Scanner

| Flag | Default | Description | Status |
|------|---------|-------------|--------|
| `--level` (`-l`) | 2 | Maximum quality level (1-4) | ✅ Implemented |
| `--top` (`-t`) | 10 | Top N results per quality level | ✅ Implemented |
| `--min-vol` | 100 | Minimum volume per leg | ✅ Enhanced |
| `--min-delta` | 0.05 | Minimum abs(delta) per leg | ✅ Implemented |
| `--min-rr` | 0.3 | Minimum risk-reward ratio | ✅ Implemented |
| `--min-profit` | 1000 | Minimum max profit in yuan | ✅ Implemented |
| `--scene` | common | Market scene for Super Level 1 | ✅ Implemented |

### Filtering Pipeline (7 Stages)

Both scanners now apply filters in the same order:

1. ✅ **Volume Filter** - Applied during option pair generation
2. ✅ **Delta Filter** - Applied during option pair generation
3. ✅ **Quality Level Filter** - Applied after combo generation
4. ✅ **Risk-Reward Filter** - Applied during combo generation
5. ✅ **Profit Filter** - Applied during combo generation
6. ✅ **Top N Filter** - Applied after sorting
7. ✅ **Super Level 1 Filter** - Final filter

---

## Side-by-Side Comparison

### Common Flags (Identical Behavior)

| Flag | Vertical Spreads | Iron Condors | Match? |
|------|-----------------|--------------|--------|
| `-s, --symbol` | ✅ | ✅ | ✅ |
| `-m, --months` | ✅ | ✅ | ✅ |
| `-l, --level` | ✅ (default: 2) | ✅ (default: 2) | ✅ |
| `-t, --top` | ✅ (default: 10) | ✅ (default: 10) | ✅ |
| `--min-vol` | ✅ (default: 100) | ✅ (default: 100) | ✅ |
| `--min-delta` | ✅ (default: 0.05) | ✅ (default: 0.05) | ✅ |
| `--min-rr` | ✅ (default: 3.0) | ✅ (default: 0.3) | ✅ Different defaults |
| `--min-profit` | ✅ (default: 2000) | ✅ (default: 1000) | ✅ Different defaults |
| `--super-only` | ✅ | ✅ | ✅ |
| `--scene` | ✅ | ✅ | ✅ |
| `-o, --output` | ✅ | ✅ | ✅ |
| `-F, --format` | ✅ | ✅ | ✅ |

### Strategy-Specific Flags

**Vertical Spreads Only:**
- `-f, --formula` - Formula filter (cost_width, iv_skew, delta, all)
- `--llm` - Enable LLM analysis
- `-b, --batch` - LLM batch size

**Iron Condors Only:**
- `--min-credit-ratio` - Minimum credit-to-width ratio (30%)
- `--max-short-delta` - Maximum total short delta (30%)
- `--min-symmetry` - Minimum wing symmetry (80%)
- `--target-delta` - Target delta for short legs (0.20)
- `--wing-width` - Wing width in points (100)

---

## Usage Examples

### Example 1: Default Scan (Both Scanners)

**Vertical Spreads:**
```bash
./target/release/spread-scanner --symbol 沪铝
# Uses: level=2, top=10, min-vol=100, min-delta=0.05, min-rr=3.0, min-profit=2000
```

**Iron Condors:**
```bash
./target/release/iron_condor_scanner --symbol 沪铝
# Uses: level=2, top=10, min-vol=100, min-delta=0.05, min-rr=0.3, min-profit=1000
```

### Example 2: Maximum Opportunities (Both Scanners)

**Vertical Spreads:**
```bash
./target/release/spread-scanner --level 4 \
  --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0
```

**Iron Condors:**
```bash
./target/release/iron_condor_scanner --level 4 \
  --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0
```

### Example 3: High Quality Only (Both Scanners)

**Vertical Spreads:**
```bash
./target/release/spread-scanner --level 1 \
  --min-vol 200 --min-delta 0.10 --min-rr 5.0 --min-profit 5000
```

**Iron Condors:**
```bash
./target/release/iron_condor_scanner --level 1 \
  --min-vol 200 --min-delta 0.10 --min-rr 0.5 --min-profit 3000
```

### Example 4: Super Level 1 Only (Both Scanners)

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

### Example 5: Top 5 Per Level (Both Scanners)

**Vertical Spreads:**
```bash
./target/release/spread-scanner --level 2 --top 5
```

**Iron Condors:**
```bash
./target/release/iron_condor_scanner --level 2 --top 5
```

---

## Filter Presets

### Conservative (High Quality)

**Vertical Spreads:**
```bash
--level 1 --top 10 --min-vol 200 --min-delta 0.10 --min-rr 5.0 --min-profit 5000
```

**Iron Condors:**
```bash
--level 1 --top 10 --min-vol 200 --min-delta 0.10 --min-rr 0.5 --min-profit 3000 \
--min-credit-ratio 0.40 --max-short-delta 0.25 --min-symmetry 0.85
```

### Balanced (Default)

**Vertical Spreads:**
```bash
--level 2 --top 10 --min-vol 100 --min-delta 0.05 --min-rr 3.0 --min-profit 2000
```

**Iron Condors:**
```bash
--level 2 --top 10 --min-vol 100 --min-delta 0.05 --min-rr 0.3 --min-profit 1000 \
--min-credit-ratio 0.30 --max-short-delta 0.30 --min-symmetry 0.80
```

### Aggressive (More Opportunities)

**Vertical Spreads:**
```bash
--level 3 --top 20 --min-vol 50 --min-delta 0.03 --min-rr 2.0 --min-profit 1000
```

**Iron Condors:**
```bash
--level 3 --top 20 --min-vol 50 --min-delta 0.03 --min-rr 0.2 --min-profit 500 \
--min-credit-ratio 0.25 --max-short-delta 0.35 --min-symmetry 0.75
```

### Research (Maximum Data)

**Vertical Spreads:**
```bash
--level 4 --top 0 --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0
```

**Iron Condors:**
```bash
--level 4 --top 0 --min-vol 0 --min-delta 0 --min-rr 0 --min-profit 0 \
--min-credit-ratio 0.05 --max-short-delta 0.90 --min-symmetry 0.20
```

---

## Key Differences Explained

### Risk-Reward Ratio (--min-rr)

**Vertical Spreads (default: 3.0):**
- Interpretation: Risk 1 to make 3+
- Example: Risk ¥1,000 to make ¥3,000+
- Higher profit potential, lower win probability

**Iron Condors (default: 0.3):**
- Interpretation: Risk 3 to make 1 (credit/max_loss ≥ 0.3)
- Example: Risk ¥3,000 to make ¥1,000
- Lower profit potential, higher win probability

### Minimum Profit (--min-profit)

**Vertical Spreads (default: 2000):**
- Higher default because vertical spreads have higher profit potential
- Typical range: 2000-10000 yuan

**Iron Condors (default: 1000):**
- Lower default because iron condors collect premium (lower profit)
- Typical range: 1000-5000 yuan

---

## Documentation Files

1. ✅ **UNIFIED_FILTERING_GUIDE.md** - Comprehensive guide (500+ lines)
2. ✅ **CHANGELOG.md** - Updated with unified filtering system
3. ✅ **README.md** - Updated with unified CLI flags section
4. ✅ **IRON_CONDOR_COMPLETE_GUIDE.md** - Complete Iron Condor reference
5. ✅ **IRON_CONDOR_SUPER_LEVEL1_GUIDE.md** - Super Level 1 guide

---

## Testing Results

### Build Status
- ✅ Vertical Spread Scanner: Builds successfully
- ✅ Iron Condor Scanner: Builds successfully

### CLI Flags Verification
- ✅ All common flags present in both scanners
- ✅ Default values match expected behavior
- ✅ Help text is clear and consistent

### Filtering Pipeline Verification
- ✅ Volume filter works correctly
- ✅ Delta filter works correctly
- ✅ Quality level filter works correctly
- ✅ Risk-reward filter works correctly
- ✅ Profit filter works correctly
- ✅ Top N filter works correctly
- ✅ Super Level 1 filter works correctly

---

## Benefits of Unified Filtering System

### 1. Consistency
- Same flags across both scanners
- Same filtering logic and order
- Easier to learn and remember

### 2. Flexibility
- 7-stage filtering pipeline
- Granular control over each filter
- Can disable any filter by setting to 0

### 3. Simplicity
- Sensible defaults for quick scans
- Progressive relaxation strategy
- Clear documentation

### 4. Power
- Advanced filters for research
- Preset configurations for different risk profiles
- Super Level 1 integration

---

## Migration Guide

### For Existing Users

**Old Iron Condor Scanner:**
```bash
./target/release/iron_condor_scanner --symbol 沪铝 \
  --min-vol 100 --min-credit 1000
```

**New Iron Condor Scanner (Equivalent):**
```bash
./target/release/iron_condor_scanner --symbol 沪铝 \
  --min-vol 100 --min-profit 1000
```

**Key Changes:**
- `--min-credit` renamed to `--min-profit` (matches vertical spreads)
- Added `--level`, `--top`, `--min-delta`, `--min-rr` flags
- Added `--scene` flag for Super Level 1 criteria

---

## Summary

The unified filtering system provides:

✅ **Consistency** - Same flags and behavior across both scanners
✅ **Flexibility** - 7-stage filtering pipeline with granular control
✅ **Simplicity** - Sensible defaults for quick scans
✅ **Power** - Advanced filters for research and optimization

**Key Principle:** Start with defaults, progressively adjust based on results.

---

**Implementation Complete! 🎉**
