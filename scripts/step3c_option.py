#!/usr/bin/env python3
"""
Step 3c: 期权数据筛选 (Options Screening)
根据期权指标筛选品种
"""

import requests
import json
from datetime import datetime

API_HOST = "http://127.0.0.1:8000"

def fetch_option_picks():
    """期权数据筛选品种"""
    result = {
        "timestamp": datetime.now().isoformat(),
        "step": "3c_option",
        "title": "期权数据筛选",
        "picks": [],
        "market_pcr": None,
        "vix_data": None
    }
    
    vix_url = f"{API_HOST}/polls/api/options/vix"
    pcr_url = f"{API_HOST}/polls/api/trade/pc"
    
    try:
        # 获取整体PCR指标
        resp = requests.get(pcr_url, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            result["market_pcr"] = data
            
            # 分析PCR异常品种
            if isinstance(data, dict) and "data" in data:
                for item in data["data"]:
                    pcr = item.get("pcr", 1.0)
                    # PCR > 1.5 极度看空 或 PCR < 0.5 极度看多
                    if pcr > 1.5 or pcr < 0.5:
                        result["picks"].append({
                            "good_code": item.get("good_code", ""),
                            "name": item.get("name", ""),
                            "pcr": pcr,
                            "signal": "extreme_bearish" if pcr > 1.5 else "extreme_bullish"
                        })
        
        # 获取VIX指标
        resp2 = requests.get(vix_url, timeout=10)
        if resp2.status_code == 200:
            vix_data = resp2.json()
            result["vix_data"] = vix_data
            
            # 分析IV异常品种
            if isinstance(vix_data, dict) and "data" in vix_data:
                for item in vix_data["data"]:
                    iv = item.get("iv", 0)
                    iv_percentile = item.get("iv_percentile", 50)
                    # IV分位数 > 90 或 < 10 为异常
                    if iv_percentile > 90 or iv_percentile < 10:
                        # 避免重复
                        code = item.get("good_code", "")
                        if not any(p["good_code"] == code for p in result["picks"]):
                            result["picks"].append({
                                "good_code": code,
                                "name": item.get("name", ""),
                                "iv": iv,
                                "iv_percentile": iv_percentile,
                                "signal": "iv_high" if iv_percentile > 90 else "iv_low"
                            })
                            
    except requests.exceptions.ConnectionError:
        result["error"] = f"无法连接到本地API服务器 {API_HOST}"
    except Exception as e:
        result["error"] = str(e)
    
    result["analysis_guide"] = [
        "PCR > 1.5 → 市场极度看空，可能反弹",
        "PCR < 0.5 → 市场极度看多，注意回调",
        "IV高分位 → 不宜买权，可考虑卖权",
        "IV低分位 → 买权性价比高"
    ]
    
    return result

if __name__ == "__main__":
    data = fetch_option_picks()
    print(json.dumps(data, ensure_ascii=False, indent=2))
