#!/usr/bin/env python3
"""
Step 4f: 产业链与板块共振分析
功能: 分析品种所属板块的整体表现 (共振)，以及上游/下游/替代品的比价关系。
"""

import json
import argparse
import sys
import os
from pathlib import Path
from datetime import datetime
import requests

# Local API Configuration
API_HOST = "http://127.0.0.1:8000"
TIMEOUT = 30

# Fallback Supply Chain Mapping (if API data is sparse)
# 格式: Code -> {sector, upstream, downstream, substitute}
CHAIN_MAP = {
    "RB": {"sector": "黑色金属", "upstream": "I", "downstream": "房地产", "substitute": "HC"},
    "I":  {"sector": "黑色金属", "upstream": "铁矿石进口", "downstream": "RB", "substitute": "废钢"},
    "HC": {"sector": "黑色金属", "upstream": "I", "downstream": "汽车/家电", "substitute": "RB"},
    "CU": {"sector": "有色金属", "upstream": "铜精矿", "downstream": "电力/家电", "substitute": "AL"},
    "AL": {"sector": "有色金属", "upstream": "氧化铝", "downstream": "建筑/汽车", "substitute": "CU"},
    "AO": {"sector": "有色金属", "upstream": "铝土矿", "downstream": "AL", "substitute": "烧碱"},
    "SC": {"sector": "能源化工", "upstream": "勘探", "downstream": "FU/LU/BU", "substitute": "煤炭"},
    "FU": {"sector": "能源化工", "upstream": "SC", "downstream": "航运", "substitute": "LU"},
    "TA": {"sector": "能源化工", "upstream": "PX", "downstream": "长丝/短纤", "substitute": "EG"},
    "M":  {"sector": "农产品",   "upstream": "大豆", "downstream": "饲料", "substitute": "RM"},
    "Y":  {"sector": "农产品",   "upstream": "大豆", "downstream": "食品", "substitute": "P"},
    "P":  {"sector": "农产品",   "upstream": "棕榈果", "downstream": "食品", "substitute": "Y"},
    "JD": {"sector": "农产品",   "upstream": "饲料", "downstream": "食品", "substitute": "猪肉"},
}

def get_sector_data():
    """Fetch sector performance from Step 2 data or API"""
    # Try Step 2 JSON first for consistency
    # Assuming step2 is run before step4
    # But step4f is standalone, so fetch API
    url = f"{API_HOST}/polls/preview"
    try:
        resp = requests.get(url, timeout=TIMEOUT)
        if resp.status_code == 200:
            return resp.json()
    except:
        pass
    return {}

def get_contract_price(code):
    # Fetch price for ratio calculation (Stub for now)
    # Ideally reuse util.tech_analysis or simple API check
    # For now, return 1.0 to avoid error, as ratio calc needs real data
    # In real imp, fetch today's close
    return 0

def analyze_chain(code, sector_data):
    """Analyze chain relations for a specific code"""
    
    # 1. Identity Sector & Relations
    info = CHAIN_MAP.get(code, {})
    sector_name = info.get("sector", "未知板块")
    upstream = info.get("upstream", "-")
    downstream = info.get("downstream", "-")
    substitute = info.get("substitute", "-")
    
    result = {
        "code": code,
        "sector": sector_name,
        "relations": {
            "upstream": upstream,
            "downstream": downstream,
            "substitute": substitute
        },
        "resonance": "N/A",  # Sector Resonance (Bull/Bear)
        "sector_perf": 0.0,
        "signals": []
    }
    
    # 2. Analyze Sector Resonance
    # Check if sector is in Top Gainers/Losers
    up_sectors = sector_data.get("categoryUpTop3", [])
    down_sectors = sector_data.get("categoryDownTop3", [])
    
    is_sector_strong = False
    is_sector_weak = False
    
    for s in up_sectors:
        if s.get("name") == sector_name:
            result["sector_perf"] = s.get("percent", 0) * 100
            result["resonance"] = "强共振 (板块上涨)"
            result["signals"].append("板块在前三")
            is_sector_strong = True
            break
            
    for s in down_sectors:
        if s.get("name") == sector_name:
            result["sector_perf"] = s.get("percent", 0) * 100
            result["resonance"] = "弱共振 (板块下跌)"
            result["signals"].append("板块倒数前三")
            is_sector_weak = True
            break
            
    # 3. Analyze Substitute Ratio (Mock Logic for demo)
    # In full version: Fetch Price(Code) / Price(Substitute) and check trend
    if substitute != "-" and substitute in CHAIN_MAP:
        result["ratio_analysis"] = f"关注 {code}/{substitute} 比价"
    
    return result

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--code", required=True, help="Contract Code")
    parser.add_argument("--name", required=True, help="Contract Name")
    parser.add_argument("--output", required=True, help="Output Directory")
    parser.add_argument("--base-dir", required=True, help="Base Review Output Directory")
    args = parser.parse_args()
    
    contract_dir = Path(args.output)
    
    # 1. Get Data
    sector_data = get_sector_data()
    
    # 2. Analyze
    analysis = analyze_chain(args.code, sector_data)
    
    # 3. Save
    chain_file = contract_dir / "chain.json"
    with open(chain_file, "w", encoding="utf-8") as f:
        json.dump(analysis, f, ensure_ascii=False, indent=2)
        
    print(f"   🔗 Chain analysis for {args.code}: {analysis['sector']} ({analysis['resonance']})", file=sys.stderr)

if __name__ == "__main__":
    main()
