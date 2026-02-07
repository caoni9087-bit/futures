#!/usr/bin/env python3
"""
Step 0: 全球宏观数据 (Global Macro Data)
获取美元指数、黄金、原油等全球宏观指标
使用免费API: Yahoo Finance (yfinance)
"""

import json
from datetime import datetime, timedelta

try:
    import yfinance as yf
    HAS_YFINANCE = True
except ImportError:
    HAS_YFINANCE = False

# 全球宏观指标配置
MACRO_SYMBOLS = {
    "DXY": {"symbol": "DX-Y.NYB", "name": "美元指数", "impact": "美元强→商品弱"},
    "GOLD": {"symbol": "GC=F", "name": "COMEX黄金", "impact": "避险资产"},
    "OIL": {"symbol": "CL=F", "name": "WTI原油", "impact": "能源成本"},
    "COPPER": {"symbol": "HG=F", "name": "COMEX铜", "impact": "经济指标"},
    "VIX": {"symbol": "^VIX", "name": "恐慌指数", "impact": "市场情绪"},
    "US10Y": {"symbol": "^TNX", "name": "美国10年期国债收益率", "impact": "资金成本"},
    "SPX": {"symbol": "^GSPC", "name": "标普500", "impact": "风险偏好"},
}

def fetch_global_data():
    """获取全球宏观数据"""
    result = {
        "timestamp": datetime.now().isoformat(),
        "step": "0_global",
        "title": "全球宏观数据",
        "data": {},
        "summary": []
    }
    
    if not HAS_YFINANCE:
        result["error"] = "请安装 yfinance: pip install yfinance"
        result["install_cmd"] = "pip install yfinance"
        return result
    
    for key, config in MACRO_SYMBOLS.items():
        try:
            ticker = yf.Ticker(config["symbol"])
            hist = ticker.history(period="5d")
            
            if len(hist) >= 2:
                current = hist['Close'].iloc[-1]
                prev = hist['Close'].iloc[-2]
                change = current - prev
                change_pct = (change / prev) * 100
                
                # 5日变化
                first = hist['Close'].iloc[0]
                change_5d = ((current - first) / first) * 100
                
                result["data"][key] = {
                    "name": config["name"],
                    "symbol": config["symbol"],
                    "price": round(current, 2),
                    "change": round(change, 2),
                    "change_pct": round(change_pct, 2),
                    "change_5d_pct": round(change_5d, 2),
                    "impact": config["impact"]
                }
                
                # 生成摘要
                direction = "↑" if change > 0 else "↓"
                result["summary"].append(
                    f"{config['name']}: {current:.2f} ({direction}{abs(change_pct):.2f}%)"
                )
            else:
                result["data"][key] = {
                    "name": config["name"],
                    "error": "数据不足"
                }
        except Exception as e:
            result["data"][key] = {
                "name": config["name"],
                "error": str(e)
            }
    
    # 市场环境判断
    dxy = result["data"].get("DXY", {})
    vix = result["data"].get("VIX", {})
    gold = result["data"].get("GOLD", {})
    
    if dxy.get("change_pct", 0) > 0.5:
        result["summary"].append("⚠️ 美元走强，商品可能承压")
    elif dxy.get("change_pct", 0) < -0.5:
        result["summary"].append("✅ 美元走弱，利好商品")
        
    if vix.get("price", 0) > 25:
        result["summary"].append("⚠️ VIX > 25，市场恐慌情绪较高")
    elif vix.get("price", 0) < 15:
        result["summary"].append("✅ VIX < 15，市场情绪稳定")
    
    return result

if __name__ == "__main__":
    data = fetch_global_data()
    print(json.dumps(data, ensure_ascii=False, indent=2))
