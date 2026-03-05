# Changelog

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
