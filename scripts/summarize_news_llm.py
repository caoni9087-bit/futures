import os
import json
import glob
from pathlib import Path
from openai import OpenAI
import re

client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

def summarize_news_items(items):
    if not items:
        return []
    
    prompt = """
    你是一个专业的期货市场分析Agent。我将给你几条原始的新闻或帖子片段（可能包含很多无用的广告和提示文本，如"在东方财富看资讯行情"，"专业金融数据"等）。
    请对每条新闻进行高度精炼的总结：
    1. 过滤掉所有广告、推广文字或无用字符。
    2. 将核心内容总结为一句话（约30-50字）。
    3. 为总结生成一个核心且简短的标题（约5-15字）。
    
    返回结果必须为纯JSON数组格式，结构如下：
    [
      {
         "title": "精炼标题",
         "content": "一句话核心总结"
      },
      ...
    ]
    不要返回任何其他内容或markdown代码块。
    """
    
    user_content = json.dumps(items, ensure_ascii=False)
    
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": user_content}
            ],
            temperature=0.3
        )
        
        content = response.choices[0].message.content.strip()
        # Clean up potential markdown formatting
        if content.startswith("```json"):
            content = content[7:]
        if content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]
            
        summarized = json.loads(content.strip())
        return summarized
    except Exception as e:
        print(f"Error summarizing: {e}")
        return items

def main():
    base_dir = Path("output/20260304_review/step5")
    for symbol_dir in base_dir.iterdir():
        if not symbol_dir.is_dir():
            continue
        news_file = symbol_dir / "news.json"
        if not news_file.exists():
            continue
            
        print(f"Processing {symbol_dir.name}...")
        with open(news_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            
        if "news" in data and data["news"]:
            # Original raw items
            raw_news = data["news"]
            
            # To save tokens and context limit, only summarize the first 5 (which are shown in dashboard)
            top_news = raw_news[:5]
            
            print(f"  Summarizing {len(top_news)} items...")
            summarized_news = summarize_news_items(top_news)
            
            if summarized_news and len(summarized_news) > 0:
                data["news"] = summarized_news + raw_news[5:]
                with open(news_file, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)
                print(f"  ✅ Saved summarized news for {symbol_dir.name}")
            else:
                print(f"  ⚠️ Skipping {symbol_dir.name} due to summary failure")

if __name__ == "__main__":
    main()
