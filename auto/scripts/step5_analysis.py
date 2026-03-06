#!/usr/bin/env python3
"""
Step 5: 具体品种分析 (Deep Analysis)
对筛选的品种进行多维度综合分析
"""

import requests
import json
import argparse
from datetime import datetime

API_HOST = "http://127.0.0.1:8000"

def fetch_analysis(good_code):
    """获取单个品种的综合分析数据"""
    result = {
        "good_code": good_code.upper(),
        "timestamp": datetime.now().isoformat(),
        "dimensions": {},
        "scores": {},
        "total_score": 0
    }
    
    code = good_code.upper()
    
    # 1. 获取持仓与价格综合走势
    try:
        url = f"{API_HOST}/polls/totalinfo/{code}"
        resp = requests.get(url, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            result["dimensions"]["price_position"] = {
                "main_contract": data.get("main_contract", {}),
                "price_trend": data.get("price_trend", []),
                "top_holders": data.get("top_holders", [])
            }
    except Exception as e:
        result["dimensions"]["price_position"] = {"error": str(e)}
    
    # 2. 获取板块分类
    try:
        url = f"{API_HOST}/polls/search/category/{code}"
        resp = requests.get(url, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            result["dimensions"]["category"] = data
    except Exception as e:
        result["dimensions"]["category"] = {"error": str(e)}
    
    # 3. 获取产业链关系 (上下游/替代品)
    try:
        url = f"{API_HOST}/polls/search/relation/{code}"
        resp = requests.get(url, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            result["dimensions"]["supply_chain"] = {
                "upstream": data.get("upstream", []),
                "downstream": data.get("downstream", []),
                "substitutes": data.get("substitutes", [])
            }
    except Exception as e:
        result["dimensions"]["supply_chain"] = {"error": str(e)}
    
    # 4. 获取期权数据
    try:
        url = f"{API_HOST}/polls/api/options/chain/{code}"
        resp = requests.get(url, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            result["dimensions"]["options"] = {
                "pcr": data.get("pcr", 1.0),
                "avg_iv": data.get("avg_iv", 0),
                "total_volume": data.get("total_volume", 0)
            }
    except Exception as e:
        result["dimensions"]["options"] = {"error": str(e)}
    
    # 5. 生成评分模板
    result["scores"] = {
        "news": {"score": 0, "note": "待AI分析填写"},
        "technical": {"score": 0, "note": "待AI分析填写"},
        "options": {"score": 0, "note": "待AI分析填写"},
        "position": {"score": 0, "note": "待AI分析填写"},
        "category_resonance": {"score": 0, "note": "待AI分析填写"},
        "supply_chain": {"score": 0, "note": "待AI分析填写"},
        "substitutes": {"score": 0, "note": "待AI分析填写"},
        "a_stock": {"score": 0, "note": "待AI分析填写"}
    }
    
    result["analysis_template"] = """
## {code} 品种分析

### 综合评分: X/10

| 维度 | 评分 | 说明 |
|------|------|------|
| 新闻面 | /10 | |
| 技术面 | /10 | |
| 期权面 | /10 | |
| 资金面 | /10 | |
| 板块共振 | /10 | |
| 产业链联动 | /10 | |
| 替代品比价 | /10 | |
| A股关联 | /10 | |

### 结论
- 是否值得介入: 
- 建议方向: 
- 风险提示: 
""".format(code=code)
    
    return result

def main():
    """分析多个品种"""
    parser = argparse.ArgumentParser(description="品种综合分析")
    parser.add_argument("codes", nargs="+", help="品种代码列表，如 NI CU AU")
    args = parser.parse_args()
    
    result = {
        "timestamp": datetime.now().isoformat(),
        "step": "5_analysis",
        "title": "具体品种分析",
        "analyses": []
    }
    
    for code in args.codes:
        analysis = fetch_analysis(code)
        result["analyses"].append(analysis)
    
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
