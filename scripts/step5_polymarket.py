#!/usr/bin/env python3
"""
Step 5 Polymarket: 预测市场情绪分析
查询Polymarket相关预测市场，获取交易者观点分布
"""

import requests
import json
import argparse
from datetime import datetime

# Polymarket API
POLYMARKET_API = "https://gamma-api.polymarket.com"

# 品种到搜索关键词映射
COMMODITY_KEYWORDS = {
    "AU": ["gold price", "gold $3000", "gold $2500"],
    "AG": ["silver price", "silver"],
    "CU": ["copper price", "copper demand"],
    "NI": ["nickel price", "EV battery", "nickel"],
    "AL": ["aluminum price", "aluminum"],
    "ZN": ["zinc price"],
    "SC": ["oil price", "crude oil", "WTI", "brent"],
    "FU": ["oil price", "fuel oil"],
    "RB": ["steel price", "iron ore"],
    "I": ["iron ore price", "iron ore"],
    "A": ["soybean", "agriculture"],
    "M": ["soybean meal", "feed"],
    "Y": ["soybean oil", "vegetable oil"],
    "P": ["palm oil"],
    "C": ["corn price", "corn"],
    "CF": ["cotton price", "cotton"],
    "SR": ["sugar price", "sugar"],
    "LC": ["lithium price", "lithium", "EV battery"],
    "SI": ["silicon", "solar"],
}

def search_polymarket(query, limit=5):
    """搜索Polymarket市场"""
    url = f"{POLYMARKET_API}/markets"
    params = {
        "closed": "false",
        "limit": limit,
        "_q": query
    }
    
    try:
        resp = requests.get(url, params=params, timeout=10)
        if resp.status_code == 200:
            return resp.json()
    except Exception as e:
        return {"error": str(e)}
    
    return []

def analyze_market(market):
    """分析单个市场数据"""
    result = {
        "id": market.get("id", ""),
        "question": market.get("question", ""),
        "description": market.get("description", "")[:200] if market.get("description") else "",
        "volume": float(market.get("volume", 0)),
        "liquidity": float(market.get("liquidity", 0)),
        "end_date": market.get("endDate", ""),
    }
    
    # 解析outcomes - 标准是 ["Yes", "No"]
    outcomes = market.get("outcomes", [])
    outcome_prices = market.get("outcomePrices", "")
    
    if outcomes and outcome_prices:
        try:
            prices = json.loads(outcome_prices) if isinstance(outcome_prices, str) else outcome_prices
            for i, outcome in enumerate(outcomes):
                if i < len(prices):
                    price = float(prices[i])
                    # 清理outcome名称
                    clean_outcome = outcome.strip().lower().replace('"', '').replace('[', '').replace(']', '')
                    if clean_outcome in ['yes', 'no']:
                        result[f"{clean_outcome}_price"] = round(price, 3)
                        result[f"{clean_outcome}_percent"] = f"{price * 100:.1f}%"
        except Exception:
            pass
    
    # 判断情绪
    yes_price = result.get("yes_price", 0.5)
    if yes_price > 0.65:
        result["sentiment"] = "强烈看多"
    elif yes_price > 0.55:
        result["sentiment"] = "偏看多"
    elif yes_price < 0.35:
        result["sentiment"] = "强烈看空"
    elif yes_price < 0.45:
        result["sentiment"] = "偏看空"
    else:
        result["sentiment"] = "中性/分歧"
    
    return result

def check_polymarket(good_code):
    """查询品种相关的Polymarket市场"""
    code = good_code.upper()
    keywords = COMMODITY_KEYWORDS.get(code, [code.lower()])
    
    result = {
        "timestamp": datetime.now().isoformat(),
        "good_code": code,
        "keywords": keywords,
        "markets": [],
        "summary": None
    }
    
    all_markets = []
    seen_ids = set()
    
    for keyword in keywords:
        markets = search_polymarket(keyword, limit=3)
        if isinstance(markets, list):
            for m in markets:
                if m.get("id") not in seen_ids:
                    seen_ids.add(m.get("id"))
                    analyzed = analyze_market(m)
                    analyzed["matched_keyword"] = keyword
                    all_markets.append(analyzed)
    
    # 按交易量排序
    all_markets.sort(key=lambda x: x.get("volume", 0), reverse=True)
    result["markets"] = all_markets[:5]  # 保留前5个
    
    # 生成摘要
    if all_markets:
        bullish = sum(1 for m in all_markets if "看多" in m.get("sentiment", ""))
        bearish = sum(1 for m in all_markets if "看空" in m.get("sentiment", ""))
        total = len(all_markets)
        
        if bullish > bearish:
            overall = "偏多"
        elif bearish > bullish:
            overall = "偏空"
        else:
            overall = "分歧"
        
        result["summary"] = {
            "total_markets": total,
            "bullish_count": bullish,
            "bearish_count": bearish,
            "overall_sentiment": overall,
            "top_market": all_markets[0]["question"] if all_markets else None
        }
    
    return result

def main():
    parser = argparse.ArgumentParser(description="Polymarket 情绪分析")
    parser.add_argument("codes", nargs="+", help="品种代码列表，如 AU CU NI")
    args = parser.parse_args()
    
    result = {
        "timestamp": datetime.now().isoformat(),
        "step": "5_polymarket",
        "title": "Polymarket 预测市场情绪",
        "analyses": []
    }
    
    for code in args.codes:
        analysis = check_polymarket(code)
        result["analyses"].append(analysis)
    
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
