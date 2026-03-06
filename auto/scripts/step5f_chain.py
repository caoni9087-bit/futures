#!/usr/bin/env python3
"""
Step 5f: Industry Chain & Sector Resonance Analysis (Enhanced)
Analyzes the performance of the sector/chain the contract belongs to, 
AND correlates with Global Macro (Step 0), Polymarket (Step 1), and Social Sentiment (Step 4d).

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
PROJECT_ROOT = SCRIPT_DIR.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

API_HOST = "http://127.0.0.1:8000"
TIMEOUT = 10

# Manual Mapping for Sector Keywords
CODE_TO_SECTOR_KEYWORDS = {
    'AU': ['贵金属', '有色'], 'AG': ['贵金属', '有色'],
    'CU': ['有色', '铜'], 'AL': ['有色', '铝'], 'ZN': ['有色', '锌'],
    'RB': ['黑色', '建材'], 'I': ['黑色', '铁矿'], 'HC': ['黑色'],
    'M': ['农产品', '油脂', '饲料'], 'Y': ['农产品', '油脂'], 'P': ['农产品', '油脂'],
    'TA': ['化工', '聚酯'], 'MA': ['化工', '甲醇'], 'BU': ['化工', '沥青', '基建'], 
    'EB': ['化工', '苯乙烯', '塑料'], 'FG': ['玻璃', '建材'], 'SA': ['纯碱', '化工'],
    'SC': ['能源', '原油'], 'FU': ['能源', '石油'],
    'EC': ['航运'],
}

# Global Correlation Rules
# Key: Contract Code, Value: List of related global assets/indicators
GLOBAL_CORRELATIONS = {
    'AU': ['GC=F', 'DX-Y.NYB', '^TNX'], # Gold -> COMEX Gold, DXY, US 10Y
    'AG': ['SI=F', 'GC=F', 'DX-Y.NYB'], # Silver -> COMEX Silver, Gold
    'CU': ['HG=F', 'COPX', 'DX-Y.NYB'], # Copper -> COMEX Copper, Copper ETF
    'SC': ['CL=F', 'BZ=F', 'NG=F'],     # Crude -> WTI, Brent, NatGas
    'BU': ['CL=F', 'BZ=F', 'SC'],       # Asphalt -> Crude (Cost side)
    'TA': ['CL=F', 'BZ=F'],             # PTA -> Crude
    'EB': ['CL=F', 'BZ=F'],             # Styrene -> Crude
    'A50': ['FXI', 'KWEB', '2823.HK'],  # A50 -> China ETFs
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

def load_json_data(file_path):
    if not file_path.exists():
        return None
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"⚠️ Failed to load {file_path}: {e}", file=sys.stderr)
        return None

def analyze_global_correlation(code, step0_data):
    """Analyze correlation with Global Macro assets"""
    correlations = []
    if not step0_data:
        return correlations

    targets = GLOBAL_CORRELATIONS.get(code, [])
    
    # Generic correlations if specific not found
    if not targets:
        # Default to checking DXY and Oil for everyone as they are major factors
        targets = ['DX-Y.NYB', 'CL=F']

    # Extract data items (step0_data is dict with 'data' key)
    data_items = step0_data.get('data', {}).values() if isinstance(step0_data, dict) else []

    for item in data_items:
        symbol = item.get('symbol')
        if symbol in targets:
            info = {
                "symbol": symbol,
                "name": item.get('name', symbol),
                "price": item.get('latest', {}).get('close') if isinstance(item.get('latest'), dict) else None,
                "change_percent": item.get('change_pct'),
                "correlation_type": "Positive" if symbol not in ['DX-Y.NYB', '^TNX'] else "Negative" 
                # Simplistic assumption: Commodities inv correlated to DXY/Rates
            }
            # Refine assumption for Gold/Rates
            if code in ['AU', 'AG'] and symbol in ['DX-Y.NYB', '^TNX']:
                info['impact'] = "Bearish" if info['change_percent'] > 0 else "Bullish"
            elif code in ['SC', 'BU', 'TA'] and symbol in ['CL=F', 'BZ=F']:
                info['impact'] = "Bullish" if info['change_percent'] > 0 else "Bearish"
            else:
                info['impact'] = "Neutral" # Needs more complex logic, leave for Agent to interpret final
            
            correlations.append(info)
            
    return correlations

def analyze_polymarket_correlation(code, step1_data):
    """Find relevant Polymarket events"""
    relevant_events = []
    if not step1_data:
        return relevant_events
        
    keywords = CODE_TO_SECTOR_KEYWORDS.get(code, [code])
    # Add English keywords
    if code in ['AU', 'AG']: keywords.extend(['Gold', 'Silver', 'Fed', 'Rate', 'Inflation'])
    if code in ['SC', 'BU', 'FU']: keywords.extend(['Oil', 'Energy', 'War', 'Middle East'])
    if code in ['CU', 'AL']: keywords.extend(['Copper', 'Metal', 'China'])
    
    for event in step1_data:
        title = event.get('title', '')
        description = event.get('description', '')
        text = (title + " " + description).lower()
        
        matches = [k for k in keywords if k.lower() in text]
        if matches:
            relevant_events.append({
                "title": title,
                "volume": event.get('volume'),
                "outcome": event.get('outcome', 'Unknown'),
                "probability": event.get('prob', 0),
                "keywords": matches
            })
            
    # Sort by volume
    try:
        relevant_events.sort(key=lambda x: float(str(x['volume']).replace('$','').replace(',','')), reverse=True)
    except:
        pass
        
    return relevant_events[:5] # Top 5

def split_social_text(text, limit=300):
    return text[:limit] + "..." if len(text) > limit else text

def analyze_social_sentiment(code, step4d_data):
    """Extract social sentiment relevant to the code"""
    social_highlights = {
        "twitter": [],
        "weibo": []
    }
    
    if not step4d_data:
        return social_highlights
        
    keywords = CODE_TO_SECTOR_KEYWORDS.get(code, [code])
    # Add Code itself
    keywords.append(code)
    
    # Check Twitter
    for tweet in step4d_data.get('twitter_data', []):
        if any(k.lower() in tweet.lower() for k in keywords):
            social_highlights['twitter'].append(split_social_text(tweet))
            
    # Check Weibo
    for post in step4d_data.get('weibo_data', []):
        if any(k in post for k in keywords):
            social_highlights['weibo'].append(split_social_text(post))
            
    return social_highlights

def main():
    parser = argparse.ArgumentParser(description="Step 5f: Chain & Correlation Analysis")
    parser.add_argument("--code", required=True, help="Contract Code")
    parser.add_argument("--output", required=True, help="Output directory")
    # Compatibility
    parser.add_argument("--name", help="Ignored")
    parser.add_argument("--base-dir", help="Ignored")
    
    args = parser.parse_args()
    code = args.code.upper()
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Determine Review Root Directory (parent of output_dir usually, or passed via args)
    # output_dir is likely .../step5/CODE
    # We need to find .../YYYYMMDD_review/
    review_root = output_dir.parent.parent 
    
    print(f"🔗 Analyzing Correlation for {code}...", file=sys.stderr)
    
    # 0. Load External Data
    step0_data = load_json_data(review_root / "step0_data.json")
    step1_data = load_json_data(review_root / "step1_polymarket.json")
    step4d_data = load_json_data(review_root / "step4d_data.json")

    # 1. Sector Analysis (Local)
    sectors = fetch_all_categories()
    related_sectors = []
    
    # Find contract in sectors (reusing logic from previous version slightly modified for inline)
    for sector in sectors:
        name = sector.get('name', '')
        items = sector.get('items', [])
        is_related = False
        
        # Check items
        for item in items:
            item_name = item.get('name', '') if isinstance(item, dict) else str(item)
            item_code = item.get('code', '') if isinstance(item, dict) else ''
            if code in item_name.upper() or code == item_code.upper():
                is_related = True
                break
        
        # Check Keywords
        if not is_related:
            keywords = CODE_TO_SECTOR_KEYWORDS.get(code, [])
            if any(k in name for k in keywords):
                is_related = True
                
        if is_related:
            related_sectors.append({
                "name": name,
                "change": sector.get('percent', 0),
                "intensity": "Strong" if abs(sector.get('percent', 0)) > 2 else "Normal"
            })

    # 2. Global Correlation
    global_corr = analyze_global_correlation(code, step0_data)
    
    # 3. Polymarket Correlation
    poly_corr = analyze_polymarket_correlation(code, step1_data)
    
    # 4. Social Correlation
    social_corr = analyze_social_sentiment(code, step4d_data)
    
    # 5. Compile Result
    result = {
        "code": code,
        "timestamp": datetime.now().isoformat(),
        "sectors": related_sectors,
        "global_macro": global_corr,
        "polymarket": poly_corr,
        "social": social_corr
    }
    
    # 6. Correlation Summary (Rule Based)
    summary = []
    if related_sectors:
        sector_dir = "Up" if related_sectors[0]['change'] > 0 else "Down"
        summary.append(f"Sector {related_sectors[0]['name']} is {sector_dir} ({related_sectors[0]['change']}%)")
        
    for g in global_corr:
        summary.append(f"Global Correlation: {g['symbol']} ({g['change_percent']}%) -> {g.get('impact', 'Neutral')} for {code}")
        
    result['summary_text'] = "; ".join(summary)

    # 7. Save
    json_path = output_dir / "chain.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
        
    print(f"✅ Correlation Analysis Saved to {json_path}", file=sys.stderr)

if __name__ == "__main__":
    main()
