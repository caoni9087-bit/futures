#!/usr/bin/env python3
"""
Step 2: 板块轮动分析 (Sector Rotation Analysis)
使用本地API获取板块涨跌数据
"""

import requests
import json
from datetime import datetime

API_HOST = "http://127.0.0.1:8000"

def fetch_sector_data():
    """获取期货板块数据"""
    result = {
        "timestamp": datetime.now().isoformat(),
        "step": "2_sector",
        "title": "板块轮动分析",
        "sectors": [],
        "ranking": []
    }
    
    # 获取板块分类数据
    category_url = f"{API_HOST}/polls/api/trade/category"
    preview_url = f"{API_HOST}/polls/preview"
    
    try:
        # 先获取market preview中的板块数据
        resp = requests.get(preview_url, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            
            # 板块涨幅前三
            if "categoryUpTop3" in data:
                for item in data["categoryUpTop3"]:
                    result["sectors"].append({
                        "name": item.get("name", ""),
                        "percent": item.get("percent", 0),
                        "direction": "up"
                    })
            
            # 板块跌幅前三
            if "categoryDownTop3" in data:
                for item in data["categoryDownTop3"]:
                    result["sectors"].append({
                        "name": item.get("name", ""),
                        "percent": item.get("percent", 0),
                        "direction": "down"
                    })
        
        # 获取完整板块分类
        resp2 = requests.get(category_url, timeout=10)
        if resp2.status_code == 200:
            categories = resp2.json()
            if isinstance(categories, list):
                result["all_categories"] = categories
            elif isinstance(categories, dict) and "data" in categories:
                result["all_categories"] = categories["data"]
                
    except requests.exceptions.ConnectionError:
        result["error"] = f"无法连接到本地API服务器 {API_HOST}"
    except Exception as e:
        result["error"] = str(e)
    
    # 生成排名
    if result["sectors"]:
        sorted_sectors = sorted(
            result["sectors"],
            key=lambda x: x["percent"],
            reverse=True
        )
        result["ranking"] = [
            {"sector": s["name"], "percent": round(s["percent"] * 100, 2)}
            for s in sorted_sectors
        ]
    
    result["analysis_guide"] = [
        "强势板块 → 资金流入方向",
        "弱势板块 → 回避或做空",
        "板块轮动规律 → 预判下一热点"
    ]
    
    return result

if __name__ == "__main__":
    data = fetch_sector_data()
    print(json.dumps(data, ensure_ascii=False, indent=2))
