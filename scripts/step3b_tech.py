#!/usr/bin/env python3
"""
Step 3b: 技术面筛选 (Technical Screening)
筛选技术形态突出的品种
"""

import requests
import json
from datetime import datetime

API_HOST = "http://127.0.0.1:8000"

def fetch_tech_picks():
    """技术面筛选品种"""
    result = {
        "timestamp": datetime.now().isoformat(),
        "step": "3b_tech",
        "title": "技术面筛选",
        "picks": [],
        "categories": {
            "trend_up": [],      # 五连阳/强势
            "trend_down": [],    # 五连阴/弱势
            "breakout_high": [], # 创新高
            "breakout_low": [],  # 创新低
            "high_volatility": [],  # 高振幅
            "high_volume": []    # 放量
        }
    }
    
    preview_url = f"{API_HOST}/polls/preview"
    change_url = f"{API_HOST}/polls/common/change"
    last_url = f"{API_HOST}/polls/common/last"
    
    try:
        # 获取市场总览
        resp = requests.get(preview_url, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            
            # 五连阳
            if "five_continue_upper_goods" in data:
                for item in data["five_continue_upper_goods"]:
                    result["categories"]["trend_up"].append({
                        "name": item.get("name", ""),
                        "code": item.get("good_code", ""),
                        "percent": item.get("percent", 0)
                    })
            
            # 五连阴
            if "five_continue_down_goods" in data:
                for item in data["five_continue_down_goods"]:
                    result["categories"]["trend_down"].append({
                        "name": item.get("name", ""),
                        "code": item.get("good_code", ""),
                        "percent": item.get("percent", 0)
                    })
            
            # 振幅最大
            if "rangeMostTop3" in data:
                for item in data["rangeMostTop3"]:
                    result["categories"]["high_volatility"].append({
                        "name": item.get("name", ""),
                        "code": item.get("good_code", ""),
                        "range_percent": item.get("range_percent", 0)
                    })
            
            # 成交量增幅
            if "dealMostTop3" in data:
                for item in data["dealMostTop3"]:
                    result["categories"]["high_volume"].append({
                        "name": item.get("name", ""),
                        "code": item.get("good_code", ""),
                        "deal_percent": item.get("DEAL_percent", 0)
                    })
        
        # 获取创新高新低
        resp2 = requests.get(last_url, params={"day": 20}, timeout=10)
        if resp2.status_code == 200:
            data2 = resp2.json()
            if "high" in data2:
                result["categories"]["breakout_high"] = data2["high"][:5]
            if "low" in data2:
                result["categories"]["breakout_low"] = data2["low"][:5]
        
        # 汇总picks
        seen = set()
        for category, items in result["categories"].items():
            for item in items:
                code = item.get("code", item.get("good_code", ""))
                if code and code not in seen:
                    seen.add(code)
                    result["picks"].append({
                        "good_code": code,
                        "name": item.get("name", ""),
                        "signal": category
                    })
                    
    except requests.exceptions.ConnectionError:
        result["error"] = f"无法连接到本地API服务器 {API_HOST}"
    except Exception as e:
        result["error"] = str(e)
    
    return result

if __name__ == "__main__":
    data = fetch_tech_picks()
    print(json.dumps(data, ensure_ascii=False, indent=2))
