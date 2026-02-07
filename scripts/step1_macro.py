#!/usr/bin/env python3
"""
Step 1: 宏观环境扫描 (Macro Environment Scan)
使用本地API获取市场总览数据
"""

import requests
import json
from datetime import datetime

# 本地API配置
API_HOST = "http://127.0.0.1:8000"

def fetch_macro_data():
    """获取宏观市场参考数据"""
    result = {
        "timestamp": datetime.now().isoformat(),
        "step": "1_macro",
        "title": "宏观环境扫描",
        "data": {}
    }
    
    # 调用市场总览API
    preview_url = f"{API_HOST}/polls/preview"
    
    try:
        resp = requests.get(preview_url, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            
            # 市场涨跌统计
            if "total" in data:
                result["data"]["market_summary"] = {
                    "description": "市场涨跌统计",
                    "data": data["total"]
                }
            
            # 涨幅前三
            if "upperTop3" in data and data["upperTop3"]:
                result["data"]["top_gainers"] = {
                    "description": "涨幅前三品种",
                    "data": data["upperTop3"]
                }
            
            # 跌幅前三
            if "downTop3" in data and data["downTop3"]:
                result["data"]["top_losers"] = {
                    "description": "跌幅前三品种",
                    "data": data["downTop3"]
                }
            
            # 板块涨幅前三
            if "categoryUpTop3" in data and data["categoryUpTop3"]:
                result["data"]["sector_gainers"] = {
                    "description": "板块涨幅前三",
                    "data": data["categoryUpTop3"]
                }
            
            # 板块跌幅前三
            if "categoryDownTop3" in data and data["categoryDownTop3"]:
                result["data"]["sector_losers"] = {
                    "description": "板块跌幅前三",
                    "data": data["categoryDownTop3"]
                }
            
            # 五连阳品种
            if "five_continue_upper_goods" in data and data["five_continue_upper_goods"]:
                result["data"]["five_up"] = {
                    "description": "五连阳品种",
                    "data": data["five_continue_upper_goods"]
                }
            
            # 五连阴品种
            if "five_continue_down_goods" in data and data["five_continue_down_goods"]:
                result["data"]["five_down"] = {
                    "description": "五连阴品种",
                    "data": data["five_continue_down_goods"]
                }
            
            # 跳空高开
            if "jump_upper_goods" in data and data["jump_upper_goods"]:
                result["data"]["gap_up"] = {
                    "description": "跳空高开品种",
                    "data": data["jump_upper_goods"]
                }
            
            # 跳空低开
            if "jump_down_goods" in data and data["jump_down_goods"]:
                result["data"]["gap_down"] = {
                    "description": "跳空低开品种",
                    "data": data["jump_down_goods"]
                }
            
            # 多单增仓前三
            if "buyInTop3" in data and data["buyInTop3"]:
                result["data"]["long_increase"] = {
                    "description": "多单增仓前三",
                    "data": data["buyInTop3"]
                }
            
            # 空单增仓前三
            if "sellInTop3" in data and data["sellInTop3"]:
                result["data"]["short_increase"] = {
                    "description": "空单增仓前三",
                    "data": data["sellInTop3"]
                }
            
            # 振幅最大前三
            if "rangeMostTop3" in data and data["rangeMostTop3"]:
                result["data"]["high_volatility"] = {
                    "description": "振幅最大前三",
                    "data": data["rangeMostTop3"]
                }
                
    except requests.exceptions.ConnectionError:
        result["error"] = f"无法连接到本地API服务器 {API_HOST}，请确保服务已启动"
    except Exception as e:
        result["error"] = str(e)
    
    result["analysis_guide"] = [
        "涨跌家数比例 → 市场整体强弱",
        "板块涨跌排行 → 资金流向判断",
        "五连阳/阴 → 趋势延续性",
        "跳空高开/低开 → 短期动能",
        "多空增仓 → 主力资金动向"
    ]
    
    return result

if __name__ == "__main__":
    data = fetch_macro_data()
    print(json.dumps(data, ensure_ascii=False, indent=2))
