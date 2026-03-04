import os
import json
from pathlib import Path
import re

def clean_and_summarize(items):
    summary_items = []
    
    noisy_phrases = [
        "行情中心",
        "Source:",
        "在东方财富看",
        "专业金融数据",
        "每日期货龙虎榜",
        "市场一览：",
        "品种盈亏榜：",
        "今日商品期货上榜机构",
        "注：盈亏数据",
        "您可通过点击",
        "本信息来源于东方财富",
        "炒股第一步",
        "来自",
        "文章来源",
        "一站式开户交易",
        ">>",
        "【",  # Removing headers like 【原油】 if on their own line
        "】",
        "---",
        "市场成交量为",
        "持仓量为",
        "市场成交量前十",
        "亏损第一",
        "盈利第一",
        "收盘",
        "2026-",
        "*"
    ]
    
    for item in items:
        raw_content = item.get("content", "")
        lines = raw_content.split('\n')
        
        valid_lines = []
        for line in lines:
            line = line.strip()
            if not line:
                continue
                
            # Check if line contains any noisy phrases
            is_noise = False
            for noise in noisy_phrases:
                if noise in line:
                    # special case: if it's a long sentence, it might just contain the noise.
                    # but usually these are boilerplate lines.
                    is_noise = True
                    break
            
            if not is_noise and len(line) > 5:
                valid_lines.append(line)
        
        if not valid_lines:
            continue
            
        # The first valid line usually has the core info
        core_text = valid_lines[0]
        if len(valid_lines) > 1:
            core_text += " " + valid_lines[1]
            
        # Create a title from the core text (up to first punctuation or 30 chars)
        match = re.split(r'[，。！？；,:!?;]', core_text)
        if match and len(match[0]) > 5:
            new_title = match[0][:30]
        else:
            new_title = core_text[:30]
            
        new_content = core_text[:150] + ("..." if len(core_text) > 150 else "")
        
        summary_items.append({
            "title": new_title.strip(),
            "content": new_content.strip()
        })
        
    return summary_items

def main():
    base_dir = Path("output/20260304_review/step5")
    for symbol_dir in base_dir.iterdir():
        if not symbol_dir.is_dir():
            continue
        news_file = symbol_dir / "news.json"
        if not news_file.exists():
            continue
            
        print(f"Cleaning {symbol_dir.name}...")
        with open(news_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            
        if "news" in data and data["news"]:
            raw_news = data["news"]
            summarized = clean_and_summarize(raw_news[:5])
            
            if summarized:
                data["news"] = summarized + raw_news[5:]
                with open(news_file, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)
                print(f"  ✅ Saved cleaned news for {symbol_dir.name}")
            else:
                print(f"  ⚠️ No valid content left after cleaning for {symbol_dir.name}")

if __name__ == "__main__":
    main()
