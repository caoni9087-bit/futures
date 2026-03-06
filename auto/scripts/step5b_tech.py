#!/usr/bin/env python3
"""
Step 5b: Specific Technical Analysis
Generates detailed technical indicators and Support/Resistance levels for a specific contract.

Output: tech.json
"""

import sys
import json
import argparse
import numpy as np
import pandas as pd
from pathlib import Path
from datetime import datetime

# Add project root to path
SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from auto.util.tech_analysis import (
    get_all_main_contracts,
    get_ohlcv_data,
    analyze_contract,
    get_real_contract
)

def find_support_resistance(df: pd.DataFrame, window=5, threshold=0.01) -> dict:
    """
    Find support and resistance levels based on local min/max.
    
    Args:
        df: DataFrame with 'high', 'low', 'close'
        window: Window size for detecting local extrema
        threshold: Price difference to cluster levels (1%)
        
    Returns:
        {'support': [price1, ...], 'resistance': [price1, ...]}
    """
    if len(df) < window * 2:
        return {"support": [], "resistance": []}
    
    levels = []
    
    # Simple fractal/local extrema detection
    for i in range(window, len(df) - window):
        is_high = df['high'].iloc[i] == df['high'].iloc[i-window:i+window+1].max()
        is_low = df['low'].iloc[i] == df['low'].iloc[i-window:i+window+1].min()
        
        if is_high:
            levels.append((df['high'].iloc[i], 'resistance'))
        if is_low:
            levels.append((df['low'].iloc[i], 'support'))
            
    # Cluster levels
    current_price = df['close'].iloc[-1]
    
    supports = sorted([p for p, t in levels if t == 'support' and p < current_price])
    resistances = sorted([p for p, t in levels if t == 'resistance' and p > current_price])
    
    # Filter close levels (keep most recent/significant) - naive clustering
    def cluster(prices):
        if not prices: return []
        clusters = []
        current_cluster = [prices[0]]
        
        for p in prices[1:]:
            if (p - current_cluster[-1]) / current_cluster[-1] < threshold:
                current_cluster.append(p)
            else:
                clusters.append(sum(current_cluster)/len(current_cluster))
                current_cluster = [p]
        clusters.append(sum(current_cluster)/len(current_cluster))
        return clusters

    final_supports = cluster(supports)[-3:] # Closest 3 supports
    final_resistances = cluster(resistances)[:3] # Closest 3 resistances
    
    return {
        "supports": [round(p, 2) for p in final_supports],
        "resistances": [round(p, 2) for p in final_resistances],
        "close": current_price
    }

def main():
    parser = argparse.ArgumentParser(description="Step 5b: Specific Technical Analysis")
    parser.add_argument("--code", required=True, help="Contract Code (e.g. AU)")
    parser.add_argument("--output", required=True, help="Output directory")
    parser.add_argument("--name", help="Contract Name (optional)")
    parser.add_argument("--base-dir", help="Base review directory (optional)")
    args = parser.parse_args()
    
    code = args.code.upper()
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"📊 Analyzing {code} Technicals...", file=sys.stderr)
    
    # 1. Get Main Contract ID
    contracts = get_all_main_contracts()
    target = next((c for c in contracts if c['code'] == code), None)
    
    if not target:
        # Fallback for Akshare mode where get_all returns empty
        print(f"⚠️ Contract {code} not in list, trying direct lookup...", file=sys.stderr)
        target = get_real_contract(code)
        
    if not target:
        print(f"❌ Contract {code} not found/validated.", file=sys.stderr)
        return
        
    main_no = target['main_no']
    print(f"   Target: {code}{main_no} ({target['name']})", file=sys.stderr)
    
    # 2. Get Data (Enough for indicators + S/R)
    df = get_ohlcv_data(code, main_no, days=120) 
    # Use 120 days to find meaningful S/R levels
    
    if df is None or df.empty:
        print(f"❌ No data for {code}", file=sys.stderr)
        return
        
    # 3. Analyze Patterns & Indicators (util function usually takes shorter history, but handles long ok)
    # The utility returns last row's indicators.
    analysis = analyze_contract(code, df)
    
    # 4. Calculate S/R
    sr_levels = find_support_resistance(df, window=5)
    
    # 5. Merge Data
    result = {
        "code": code,
        "contract": f"{code}{main_no}",
        "name": target['name'],
        "timestamp": datetime.now().isoformat(),
        "price": analysis['price'],
        "signal": analysis['signal'],
        "score": analysis['score'],
        "indicators": analysis['indicators'], # Latest values
        "patterns": {
            "trend": analysis['trend'],
            "macd": analysis['macd'],
            "rsi": analysis['rsi'],
            "kdj": analysis['kdj'],
            "boll": analysis['boll'],
            "volume": analysis['volume']
        },
        "levels": sr_levels
    }
    
    # 6. Save JSON
    json_path = output_dir / "tech.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
        
    print(f"✅ Tech Analysis Saved to {json_path}")

if __name__ == "__main__":
    main()
