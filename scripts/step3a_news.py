#!/usr/bin/env python3
"""
Step 3a: 宏观新闻筛选 (News-based Filtering)
从AI新闻分析中筛选提及的品种
"""

import requests
import json
from datetime import datetime

API_HOST = "http://127.0.0.1:8000"

def fetch_news_picks():
    """从新闻分析中提取品种推荐"""
    result = {
        "timestamp": datetime.now().isoformat(),
        "step": "3a_news",
        "title": "宏观新闻筛选",
        "picks": [],
        "news_summary": []
    }
    
    # 获取AI新闻分析列表
    news_url = f"{API_HOST}/ml/list"
    
    try:
        resp = requests.get(news_url, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            news_list = data if isinstance(data, list) else data.get("data", [])
            
            # 统计品种被提及次数
            goods_mentions = {}
            
            for news in news_list[:20]:  # 最近20条新闻
                result["news_summary"].append({
                    "title": news.get("title", news.get("content", "")[:50]),
                    "goods": news.get("goods", []),
                    "direction": news.get("direction", "neutral"),
                    "date": news.get("date", "")
                })
                
                # 统计品种
                for good in news.get("goods", []):
                    if good not in goods_mentions:
                        goods_mentions[good] = {"count": 0, "bullish": 0, "bearish": 0}
                    goods_mentions[good]["count"] += 1
                    if news.get("direction") == "bullish":
                        goods_mentions[good]["bullish"] += 1
                    elif news.get("direction") == "bearish":
                        goods_mentions[good]["bearish"] += 1
            
            # 按提及次数排序
            for good, stats in sorted(goods_mentions.items(), key=lambda x: x[1]["count"], reverse=True):
                sentiment = "neutral"
                if stats["bullish"] > stats["bearish"]:
                    sentiment = "bullish"
                elif stats["bearish"] > stats["bullish"]:
                    sentiment = "bearish"
                    
                result["picks"].append({
                    "good_code": good,
                    "mentions": stats["count"],
                    "sentiment": sentiment,
                    "bullish_count": stats["bullish"],
                    "bearish_count": stats["bearish"]
                })
                
    except requests.exceptions.ConnectionError:
        result["error"] = f"无法连接到本地API服务器 {API_HOST}"
    except Exception as e:
        result["error"] = str(e)
    
    return result

if __name__ == "__main__":
    data = fetch_news_picks()
    print(json.dumps(data, ensure_ascii=False, indent=2))
