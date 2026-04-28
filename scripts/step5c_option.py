#!/usr/bin/env python3
"""
Step 5c: Specific Option Analysis
Fetches and analyzes option data for a specific futures contract.

Output: option.json
"""

import sys
import json
import argparse
import requests
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime

# Add project root to path
SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent
sys.path.insert(0, str(PROJECT_ROOT))

from util.options_api_config import get_api_config

# Mapping Futures Code to Option Product Name in API Config
CODE_TO_NAME = {
    'AU': '沪金', 'AG': '沪银', 'CU': '沪铜', 'AL': '沪铝', 'ZN': '沪锌',
    'PB': '沪铅', 'NI': '沪镍', 'SN': '沪锡', 'RB': '螺纹钢', 'HC': '热卷',
    'SS': '不锈钢', 'SP': '纸浆', 'FU': '燃油', 'BU': '沥青', 'RU': '橡胶',
    'BR': '丁二烯胶', 'AO': '氧化铝',
    'M': '豆粕', 'Y': '豆油', 'P': '棕榈油', 'C': '玉米', 'CS': '淀粉',
    'I': '铁矿石', 'JD': '鸡蛋', 'LH': '生猪', 'PG': 'LPG', 'PP': '聚丙烯',
    'V': 'PVC', 'L': '塑料', 'EG': '乙二醇', 'EB': '苯乙烯',
    'SR': '白糖', 'CF': '棉花', 'TA': 'PTA', 'MA': '甲醇', 'FG': '玻璃',
    'SA': '纯碱', 'UR': '尿素', 'SF': '硅铁', 'SM': '锰硅', 'AP': '苹果',
    'PK': '花生', 'PX': '对二甲苯', 'SH': '烧碱', 'PF': '短纤', 'CJ': '红枣',
    'SC': '原油',
    'SI': '工业硅', 'LC': '碳酸锂', 'PS': '多晶硅', 'PL': '铂', 'PA': '钯'
}

TIMEOUT = 10

def fetch_option_chain(base_url: str, variety: int, max_pages: int = 5) -> pd.DataFrame:
    """Fetch option chain (Copied from step4c_option.py for isolation)"""
    all_data = []
    page_index = 0
    
    while page_index < max_pages:
        params = {
            "field": "dm,p,ccl,vol,xqj,yhbdl,delta,gamma,vega,theta",
            "orderBy": "dm",
            "sort": "asc",
            "pageSize": 100,
            "pageIndex": page_index,
            "variety": variety
        }
        
        try:
            resp = requests.get(base_url, params=params, timeout=TIMEOUT)
            if resp.status_code != 200: break
            
            data_list = resp.json().get('list', [])
            if not data_list: break
            
            all_data.extend(data_list)
            
            if len(data_list) < 100: break
            page_index += 1
            
        except Exception as e:
            print(f"  ❌ Fetch failed: {e}", file=sys.stderr)
            break
            
    if not all_data: return pd.DataFrame()
    
    df = pd.DataFrame(all_data)
    col_map = {
        "dm": "code", "p": "price", "ccl": "open_interest", "vol": "volume",
        "xqj": "strike", "yhbdl": "iv", "delta": "delta", "gamma": "gamma",
        "vega": "vega", "theta": "theta"
    }
    df = df.rename(columns={k: v for k, v in col_map.items() if k in df.columns})
    
    numeric_cols = ["price", "strike", "open_interest", "volume", "iv", "delta", "gamma", "vega", "theta"]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
            
    if 'iv' in df.columns: df['iv'] = df['iv'] * 100
    if 'code' in df.columns:
        df['type'] = df['code'].apply(lambda x: 'Call' if 'C' in str(x).upper() else 'Put')
        # Extract underlying month/code? Usually contained in code. 
        # For simplicity, we assume the API returns the correct variety.
        
    return df

def analyze_options(df: pd.DataFrame, underlying_price: float = None) -> dict:
    if df.empty:
        return {"status": "no_data"}
        
    # Overall PCR
    total_call_oi = df[df['type'] == 'Call']['open_interest'].sum()
    total_put_oi = df[df['type'] == 'Put']['open_interest'].sum()
    total_call_vol = df[df['type'] == 'Call']['volume'].sum()
    total_put_vol = df[df['type'] == 'Put']['volume'].sum()
    
    pcr_oi = total_put_oi / total_call_oi if total_call_oi > 0 else 0
    pcr_vol = total_put_vol / total_call_vol if total_call_vol > 0 else 0
    
    # IV Analysis (Weighted by OI)
    # Filter out weird IVs
    valid_iv = df[(df['iv'] > 0) & (df['iv'] < 200)]
    avg_iv = valid_iv['iv'].mean() if not valid_iv.empty else 0
    
    # Max Pain (Simplified: Strike with min (CallValue + PutValue) at expiry?)
    # Or just Max OI Strike? 
    # Let's find Strike with Max Call OI and Max Put OI
    max_call_oi_row = df[df['type'] == 'Call'].sort_values('open_interest', ascending=False).iloc[0] if not df[df['type']=='Call'].empty else None
    max_put_oi_row = df[df['type'] == 'Put'].sort_values('open_interest', ascending=False).iloc[0] if not df[df['type']=='Put'].empty else None
    
    max_pain_strike = "N/A" # Complex calculation skipped for now, use Max OI as proxy
    
    # Signal
    signal = "Neutral"
    score = 0
    
    if pcr_oi > 1.2: 
        signal = "Bearish Sentinel (High Put OI)" # Or Bullish contrarian? usually high pcr = bearish sentiment, but >1.5 could be oversold.
        # Let's stick to standard Step 4c logic: >1.5 is Fear (Potential Bottom)
        if pcr_oi > 1.5: 
            signal = "Oversold (Potential Bounce)"
            score += 10
        else:
            score -= 5
            
    if pcr_oi < 0.6:
        signal = "Bullish Sentinel (High Call OI)"
        if pcr_oi < 0.4:
            signal = "Overbought (Potential Pullback)"
            score -= 10
        else:
            score += 5
            
    if avg_iv > 30: # Customized threshold
        signal += " + High Vol"
        
    return {
        "pcr_oi": round(pcr_oi, 3),
        "pcr_vol": round(pcr_vol, 3),
        "total_oi": int(total_call_oi + total_put_oi),
        "total_vol": int(total_call_vol + total_put_vol),
        "avg_iv": round(avg_iv, 2),
        "max_call_oi": float(max_call_oi_row['strike']) if max_call_oi_row is not None else 0,
        "max_put_oi": float(max_put_oi_row['strike']) if max_put_oi_row is not None else 0,
        "signal": signal,
        "score": score
    }

def main():
    parser = argparse.ArgumentParser(description="Step 5c: Option Analysis")
    parser.add_argument("--code", required=True, help="Contract Code")
    parser.add_argument("--output", required=True, help="Output directory")
    # Compatibility args
    parser.add_argument("--name", help="Ignored")
    parser.add_argument("--base-dir", help="Ignored")
    
    args = parser.parse_args()
    code = args.code.upper()
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"📊 Analyzing {code} Options...", file=sys.stderr)
    
    name = CODE_TO_NAME.get(code)
    if not name:
        print(f"⚠️ No Chinese name mapping for {code}. Skipping.", file=sys.stderr)
        # Create empty json
        with open(output_dir / "option.json", "w") as f:
            json.dump({}, f)
        return
        
    config = get_api_config(name)
    if not config:
        print(f"⚠️ No API config for {name}. Skipping.", file=sys.stderr)
        with open(output_dir / "option.json", "w") as f:
             json.dump({}, f)
        return

    # Fetch
    df = fetch_option_chain(config['base_url'], config['variety'])
    
    # Analyze
    result = analyze_options(df)
    result['code'] = code
    result['name'] = name
    result['timestamp'] = datetime.now().isoformat()
    
    # Save
    json_path = output_dir / "option.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
        
    print(f"✅ Option Analysis Saved to {json_path}")

if __name__ == "__main__":
    main()
