#!/usr/bin/env python3
"""
Step 4a: 专项新闻分析
功能: 从 Step 3a 的宏观新闻数据中，筛选与特定品种相关的新闻。
"""

import json
import argparse
import sys
from pathlib import Path
from datetime import datetime

# Helper to load global news
def load_global_news(base_dir):
    """加载Step 3a的全局新闻数据"""
    news_file = Path(base_dir) / "step3a_data.json"
    if not news_file.exists():
        # print(f"⚠️ Global news file not found: {news_file}", file=sys.stderr)
        return []
        
    try:
        with open(news_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data.get("news", [])
    except Exception as e:
        print(f"❌ Error loading global news: {e}", file=sys.stderr)
        return []

def filter_news(news_items, keywords):
    """筛选包含关键词的新闻"""
    relevant_news = []
    
    for item in news_items:
        title = item.get("title", "")
        summary = item.get("summary", "")
        content = (title + " " + summary).lower()
        
        # Check matching
        match = False
        for kw in keywords:
            if kw.lower() in content:
                match = True
                break
        
        if match:
            relevant_news.append(item)
            
    return relevant_news

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--code", required=True, help="Contract Code")
    parser.add_argument("--name", required=True, help="Contract Name")
    parser.add_argument("--output", required=True, help="Output Directory for this contract")
    parser.add_argument("--base-dir", required=True, help="Base Review Output Directory")
    args = parser.parse_args()
    
    # 1. Load Global News
    all_news = load_global_news(args.base_dir)
    
    # 2. Filter
    keywords = [args.code, args.name]
    specific_news = filter_news(all_news, keywords)
    
    # 3. Save
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    result = {
        "timestamp": datetime.now().isoformat(),
        "step": "4a_news",
        "code": args.code,
        "name": args.name,
        "news_count": len(specific_news),
        "news": specific_news
    }
    
    json_path = output_dir / "news.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
        
    if specific_news:
        print(f"   ✅ Found {len(specific_news)} related news items.", file=sys.stderr)

if __name__ == "__main__":
    main()
