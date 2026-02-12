#!/usr/bin/env python3
"""
Step 5f: Industry Chain & Sector Resonance Analysis
Analyzes the performance of the sector/chain the contract belongs to.
Uses local API: /polls/api/trade/category

Output: chain.json
"""

import sys
import json
import argparse
import requests
import pandas as pd
from pathlib import Path
from datetime import datetime

# Add project root to path
SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent
sys.path.insert(0, str(PROJECT_ROOT))

API_HOST = "http://127.0.0.1:8000"
TIMEOUT = 10

# Manual Mapping for Resilience (in case API name doesn't match perfectly)
CODE_TO_SECTOR_KEYWORDS = {
    'AU': ['贵金属', '有色'], 'AG': ['贵金属', '有色'],
    'CU': ['有色', '铜'], 'AL': ['有色', '铝'], 'ZN': ['有色', '锌'],
    'RB': ['黑色', '建材'], 'I': ['黑色', '铁矿'], 'HC': ['黑色'],
    'M': ['农产品', '油脂', '饲料'], 'Y': ['农产品', '油脂'], 'P': ['农产品', '油脂'],
    'TA': ['化工', '聚酯'], 'MA': ['化工', '甲醇'],
    'SC': ['能源', '原油'], 'FU': ['能源', '石油'],
    'EC': ['航运'],
}

def fetch_all_categories():
    """Fetch all sector data from local API"""
    url = f"{API_HOST}/polls/api/trade/category"
    try:
        resp = requests.get(url, timeout=TIMEOUT)
        if resp.status_code == 200:
            data = resp.json()
            if isinstance(data, dict) and 'data' in data:
                return data['data']
            return data
    except Exception as e:
        print(f"❌ API Error: {e}", file=sys.stderr)
    return []

def find_contract_in_sectors(code, sectors):
    """Find which sectors contain the contract"""
    related_sectors = []
    
    # 1. Direct Search in API data
    for sector in sectors:
        sector_name = sector.get('name', '')
        items = sector.get('items', [])
        
        # Check if code or name is in items
        # API items might be dicts or strings
        for item in items:
            item_name = item.get('name', '') if isinstance(item, dict) else str(item)
            item_code = item.get('code', '') if isinstance(item, dict) else ''
            
            if code.upper() in item_name.upper() or code.upper() == item_code.upper():
                related_sectors.append(sector)
                break
                
    # 2. Keyword Fallback if not found
    if not related_sectors:
        keywords = CODE_TO_SECTOR_KEYWORDS.get(code.upper(), [])
        for sector in sectors:
            name = sector.get('name', '')
            if any(k in name for k in keywords):
                related_sectors.append(sector)
                
    return related_sectors

def analyze_chain(code, related_sectors):
    """Analyze sector performance"""
    analysis = {
        "code": code,
        "sectors": [],
        "resonance": "None",
        "score": 0
    }
    
    if not related_sectors:
        return analysis
        
    total_score = 0
    
    for s in related_sectors:
        name = s.get('name', 'Unknown')
        pct = s.get('percent', 0)
        direction = "Up" if pct > 0 else "Down"
        
        # Determine intensity
        intensity = "Normal"
        if abs(pct) > 2.0: intensity = "Strong"
        if abs(pct) < 0.2: intensity = "Flat"
        
        sector_info = {
            "name": name,
            "change": pct,
            "direction": direction,
            "intensity": intensity
        }
        analysis["sectors"].append(sector_info)
        
        # Scoring
        if pct > 0.5: total_score += 1
        elif pct < -0.5: total_score -= 1
        
        if pct > 2.0: total_score += 2
        elif pct < -2.0: total_score -= 2
        
    # Resonance
    if len(related_sectors) > 0:
        avg_change = sum(s['change'] for s in analysis['sectors']) / len(related_sectors)
        analysis['avg_change'] = round(avg_change, 2)
        
        if avg_change > 0.5:
            analysis['resonance'] = "Bullish Resonance"
        elif avg_change < -0.5:
            analysis['resonance'] = "Bearish Resonance"
        else:
            analysis['resonance'] = "Neutral"
            
    analysis['score'] = total_score
    return analysis

def main():
    parser = argparse.ArgumentParser(description="Step 5f: Chain Analysis")
    parser.add_argument("--code", required=True, help="Contract Code")
    parser.add_argument("--output", required=True, help="Output directory")
    # Compatibility
    parser.add_argument("--name", help="Ignored")
    parser.add_argument("--base-dir", help="Ignored")
    
    args = parser.parse_args()
    code = args.code.upper()
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"🔗 Analyzing Chain for {code}...", file=sys.stderr)
    
    # 1. Fetch Data
    sectors = fetch_all_categories()
    if not sectors:
        print("⚠️ No sector data found.", file=sys.stderr)
        # Empty result
        with open(output_dir / "chain.json", "w") as f:
            json.dump({}, f)
        return

    # 2. Find Relations
    related = find_contract_in_sectors(code, sectors)
    
    # 3. Analyze
    result = analyze_chain(code, related)
    result['timestamp'] = datetime.now().isoformat()
    
    # 4. Save
    json_path = output_dir / "chain.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
        
    print(f"✅ Chain Analysis Saved to {json_path}")
    if result.get('sectors'):
        print(f"   Found {len(result['sectors'])} related sectors: {[s['name'] for s in result['sectors']]}", file=sys.stderr)

if __name__ == "__main__":
    main()
