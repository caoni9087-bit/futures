#!/usr/bin/env python3
"""
Step 6: Position Review
Reads holds.json, fetches current prices, calculates profit/loss.

Input: holds.json
Output: output/.../step6_positions.json
"""

import sys
import json
import argparse
import requests
import re
from pathlib import Path
from datetime import datetime

# Add project root to path
SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from auto.util.options_api_config import get_api_config

# Constants
API_HOST = "http://127.0.0.1:8000"
TIMEOUT = 10

# Helper to identify asset type
def get_asset_type(code):
    # Regex for Option: 2-3 letters + 4 digits + [C|P] + Strike
    # e.g. SN2603P360000 -> SN (Letters), 2603 (Digits), P (Type), 360000 (Strike)
    if re.search(r'^[A-Z]{1,3}\d{4}[C|P]\d+$', code):
        return "option"
    return "futures"

def fetch_futures_price(code):
    """
    Fetch Futures Price.
    Try Eastmoney API first as it's more real-time for specific contracts.
    """
    # Simply use the local API /poll/api/trade/detail or similar if available
    # Or fallback to tech analysis util if we want OHLC
    # Here we want current price.
    
    # 1. Try Local API (simulated/cached)
    try:
        # Assuming local API has a way to get price, 
        # but let's use the Eastmoney quote API directly for accuracy if possible
        # https://futsseapi.eastmoney.com/list/varietylist/115?
        # Actually, let's use the 'step5b' logic which uses AKShare or similar
        # For simplicity, let's use a mock function that tries to find it in previous step results 
        # OR use the 'step2' market overview data if available.
        
        # Real implementation: Fetch from Eastmoney Quote
        # But we don't have a simple single-quote API url handy in this context without external lib.
        # Let's try to map code to a value from step2/step3 if possible, or just return a placeholder
        # if we can't fetch real-time.
        # WAIT! step5b_tech.py gets OHLCV. The close of the last candle is the current price.
        from util.tech_analysis import get_ohlcv_data
        
        # Parse underlying code for futures (e.g. AU2604 -> AU)
        match = re.match(r'^([A-Z]+)(\d+)', code)
        if match:
            symbol = match.group(1)
            # We need to know the specific contract vs main contract.
            # get_ohlcv_data takes 'code' (AU) and 'n' (2604).
            # But get_ohlcv_data usually expects 'main_no' logic.
            # Let's try to pass the full code logic manually.
            pass
            
        # Re-using logic from step5b to fetch DAILY data might be too slow or delayed.
        # Let's use the preview API from Step 2 if possible? No, that's top movers.
        
        pass 
    except:
        pass

    # Fallback: Just return OPEN PRICE for now if we can't fetch real-time, 
    # BUT we should really try to fetch.
    # Let's use the URL from step5a scraper if we can?
    return None

# Improved Strategy:
# We will use the `scripts/step5b_tech.py` logic to fetch OHLC data for the specific contract.
# That script uses `util.tech_analysis`.
from auto.util.tech_analysis import get_ohlcv_data

def get_current_price(code, asset_type):
    if asset_type == "futures":
        # Code: AU2604
        match = re.match(r'^([A-Z]+)(\d+)$', code)
        if not match: return None
        symbol = match.group(1)
        contract_no = match.group(2)
        
        try:
            # fetch 5 days is enough
            df = get_ohlcv_data(symbol, contract_no, days=5)
            if df is not None and not df.empty:
                return float(df.iloc[-1]['close'])
        except Exception as e:
            print(f"Failed to fetch futures price for {code}: {e}", file=sys.stderr)
            return None
            
    elif asset_type == "option":
        # Code: SN2603P360000
        # Parse: Symbol SN, Underlying 2603? Strike 360000?
        # We need to find the option in the chain.
        # 1. Get Underlying Symbol
        match = re.match(r'^([A-Z]+)', code)
        if not match: return None
        symbol = match.group(1)
        
        # 2. Get API Config
        # Need Chinese name for config
        from scripts.step5c_option import CODE_TO_NAME, fetch_option_chain
        name = CODE_TO_NAME.get(symbol)
        config = get_api_config(name)
        
        if config:
            # Fetch chain
            df = fetch_option_chain(config['base_url'], config['variety'])
            if not df.empty:
                # Find row where code matches
                # API 'dm' (code) usually matches.
                row = df[df['code'] == code]
                if not row.empty:
                    return float(row.iloc[-1]['price'])
                
                # Try partial match if format differs?
                # Eastmoney usually returns codes like "sn2603p360000" (lowercase) or similar.
                # Let's try case insensitive.
                row = df[df['code'].str.upper() == code.upper()]
                if not row.empty:
                    return float(row.iloc[-1]['price'])
                    
    return None

def main():
    parser = argparse.ArgumentParser(description="Step 6: Position Review")
    parser.add_argument("--output", "-o", help="Output directory (e.g. output/20260304_review)")
    args = parser.parse_args()
    
    # 1. Read holds.json
    holds_path = PROJECT_ROOT / "holds.json"
    if not holds_path.exists():
        print("❌ holds.json not found.", file=sys.stderr)
        return
        
    with open(holds_path, "r") as f:
        holds = json.load(f)
    
    if not holds:
        print("⚠️ holds.json is empty, no positions to review.", file=sys.stderr)
        return
        
    positions = []
    
    print(f"📊 Reviewing {len(holds)} positions...", file=sys.stderr)
    
    for h in holds:
        code = h.get('code')
        direction = h.get('direction', 'long').lower()
        open_price = h.get('open_price', 0)
        volume = h.get('volume', 0)
        
        asset_type = get_asset_type(code)
        print(f"   Scanning {code} ({asset_type})...", file=sys.stderr)
        
        current_price = get_current_price(code, asset_type)
        
        profit = 0
        if current_price is not None:
            diff = current_price - open_price
            if direction == 'short':
                diff = -diff
            profit = diff * volume 
            
        pos_data = {
            "code": code,
            "direction": direction,
            "type": asset_type,
            "open_price": open_price,
            "current_price": current_price,
            "volume": volume,
            "profit_points": profit if current_price else None,
            "status": "Open"
        }
        positions.append(pos_data)
        
    # 2. Determine output directory
    if args.output:
        output_dir = Path(args.output)
    else:
        today = datetime.now().strftime("%Y%m%d")
        output_dir = PROJECT_ROOT / f"output/{today}_review"
    
    output_dir.mkdir(parents=True, exist_ok=True)
    
    out_path = output_dir / "step6_positions.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(positions, f, indent=2, ensure_ascii=False)
        
    print(f"✅ Positions saved to {out_path}")
    
    # 3. Generate step6_result.md
    result_dir = output_dir / "step_result"
    result_dir.mkdir(parents=True, exist_ok=True)
    
    lines = [
        "# Step 6: 持仓复盘",
        "",
        f"**日期**: {datetime.now().strftime('%Y-%m-%d')}",
        "",
        "---",
        "",
        "## 📊 当前持仓",
        "",
        "| 代码 | 方向 | 类型 | 开仓价 | 现价 | 数量 | 盈亏(点) | 状态 |",
        "|------|------|------|--------|------|------|----------|------|",
    ]
    
    for p in positions:
        cp = f"{p['current_price']:.2f}" if p['current_price'] else "N/A"
        pp = f"{p['profit_points']:.2f}" if p['profit_points'] is not None else "N/A"
        direction_str = "多" if p['direction'] == 'long' else "空"
        lines.append(f"| {p['code']} | {direction_str} | {p['type']} | {p['open_price']} | {cp} | {p['volume']} | {pp} | {p['status']} |")
    
    lines.extend(["", "---", ""])
    
    result_path = result_dir / "step6_result.md"
    with open(result_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    
    print(f"📄 Result: {result_path}")

if __name__ == "__main__":
    main()

