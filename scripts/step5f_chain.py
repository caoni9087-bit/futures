#!/usr/bin/env python3
"""
Step 5f: 产业链与板块共振分析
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
    "AU": {"sector": "贵金属",   "upstream": "金矿", "downstream": "首饰/投资", "substitute": "AG"},
    "AG": {"sector": "贵金属",   "upstream": "银矿", "downstream": "工业/光伏", "substitute": "AU"},
}

def get_sector_data():
    """Fetch sector performance from Step 2 data or API"""
    # Try Step 2 JSON first for consistency
    # Assuming step2 is run before step4
    # But step5f is standalone, so fetch API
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
    
    # 1. Get Data
    sector_data = get_sector_data()
    
    # 2. Analyze
    analysis = analyze_chain(args.code, sector_data)
    
    # 3. Save Data (output/step5/{CODE}/chain.json)
    # args.output passed from main is usually output/2026MMDD_review/step5/{CODE}
    contract_dir = Path(args.output)
    contract_dir.mkdir(parents=True, exist_ok=True)

    chain_file = contract_dir / "chain.json"
    with open(chain_file, "w", encoding="utf-8") as f:
        json.dump(analysis, f, ensure_ascii=False, indent=2)
        
    print(f"   🔗 Chain analysis for {args.code}: {analysis['sector']} ({analysis['resonance']})", file=sys.stderr)

    # 4. Generate Agent Prompt & Result Template (output/step_result/step5f_{CODE}_chain_result.md)
    step_result_dir = Path(args.base_dir) / "step_result"
    step_result_dir.mkdir(parents=True, exist_ok=True)
    
    result_filename = f"step5f_{args.code}_chain_result.md"
    result_path = step_result_dir / result_filename
    
    chain_str = json.dumps(analysis, ensure_ascii=False, indent=2)
    prompt = f"""
# Step 5f: {args.name} ({args.code}) 产业链分析

你是一位资深产业研究员。请根据以下 [{args.name} ({args.code})] 的产业链与板块共振数据进行分析。

## 产业链数据
```json
{chain_str}
```

## 分析任务
请在 `{result_path}` 文件中填写分析报告。

分析要求：
1. **产业链评分 (0-10)**: 0(极度利空) -> 10(极度利多)。
2. **板块共振**: 当前板块是否强势？是否形成共振？
3. **比价关系**: 上下游或替代品是否存在套利机会？
4. **核心逻辑**: 产业基本面支持做多还是做空？

---
*此文件由 step5f_chain.py 生成*
"""
    prompt_path = contract_dir / f"step5f_{args.code}_chain.temp.md"
    with open(prompt_path, "w", encoding="utf-8") as f:
        f.write(prompt)
        
    # Generate Result Template if not exists
    if not result_path.exists():
        template = f"""# {args.name} ({args.code}) 产业链分析报告

## 1. 核心逻辑
(请在此填写)

## 2. 产业链评分
- 评分: _/10

## 3. 详细分析
- 板块共振: {analysis.get('resonance', 'N/A')}
- 比价关系: {analysis.get('ratio_analysis', '无显著机会')}

---
*生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}*
"""
        with open(result_path, "w", encoding="utf-8") as f:
            f.write(template)
            
    print(f"   📝 Prompt: {prompt_path}", file=sys.stderr)
    print(f"   📄 Result Template: {result_path}", file=sys.stderr)

if __name__ == "__main__":
    main()
