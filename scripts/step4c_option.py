#!/usr/bin/env python3
"""
Step 4c: 专项期权分析
功能: 从 Step 3c 的期权数据中，提取特定品种的IV、PCR等指标。
"""

import json
import argparse
import sys
from pathlib import Path
from datetime import datetime

def load_option_data(base_dir):
    """加载Step 3c数据"""
    option_file = Path(base_dir) / "step3c_data.json"
    if not option_file.exists():
        return None
        
    try:
        with open(option_file, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"❌ Error loading option data: {e}", file=sys.stderr)
        return None

def find_product_data(data, name, code):
    """查找品种数据 (支持模糊匹配)"""
    market_data = {}
    
    # 1. Search in Exchanges list
    exchanges = data.get("exchanges", [])
    for exc in exchanges:
        products = exc.get("products", [])
        for prod in products:
            p_name = prod.get("name", "")
            # Fuzzy match
            if name and (name in p_name or p_name in name):
                market_data = prod
                market_data["exchange"] = exc.get("name")
                break
        if market_data:
            break
            
    # 2. Check Signals
    signals = []
    all_signals = data.get("signals", [])
    for s in all_signals:
        s_prod = s.get("product", "")
        if name and (name in s_prod or s_prod in name):
            signals.append(s)
            
    if market_data:
        market_data["signals"] = signals
        return market_data
        
    return None

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--code", required=True, help="Contract Code")
    parser.add_argument("--name", required=True, help="Contract Name")
    parser.add_argument("--output", required=True, help="Output Directory")
    parser.add_argument("--base-dir", required=True, help="Base Review Output Directory")
    args = parser.parse_args()
    
    # 1. Load Data
    data = load_option_data(args.base_dir)
    if not data:
        return

    # 2. Find Specific
    # Map code/name if needed. For now use passed name.
    target_data = find_product_data(data, args.name, args.code)
    
    # 3. Save
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    result = {
        "timestamp": datetime.now().isoformat(),
        "step": "4c_option",
        "code": args.code,
        "name": args.name,
        "data": target_data
    }
    
    json_path = output_dir / "option.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    if target_data:
        print(f"   ✅ Option data extracted for {args.name} (IV: {target_data.get('avg_iv')})", file=sys.stderr)
    else:
        # Create empty file to avoid errors
        pass
        # print(f"   ℹ️ No option data found for {args.name}", file=sys.stderr)

if __name__ == "__main__":
    main()
