#!/usr/bin/env python3
"""
Step 3d: 社交媒体筛选 (Social Media Screening)
从微博/Twitter关注账号中提取品种提及

使用方法:
1. 设置环境变量 X_AUTH_TOKEN 和 X_CT0 (Twitter认证)
2. 或使用 --weibo 参数指定微博数据文件
"""

import json
import argparse
import subprocess
import os
from datetime import datetime
from pathlib import Path

# 品种关键词映射
GOODS_KEYWORDS = {
    "AU": ["黄金", "gold", "沪金"],
    "AG": ["白银", "silver", "沪银"],
    "CU": ["铜", "copper", "沪铜"],
    "NI": ["镍", "nickel", "沪镍"],
    "AL": ["铝", "aluminum", "沪铝"],
    "ZN": ["锌", "zinc", "沪锌"],
    "SN": ["锡", "tin", "沪锡"],
    "PB": ["铅", "lead", "沪铅"],
    "RB": ["螺纹", "螺纹钢", "rebar"],
    "HC": ["热卷", "热轧卷板"],
    "I": ["铁矿", "铁矿石", "iron ore"],
    "JM": ["焦煤", "coking coal"],
    "J": ["焦炭", "coke"],
    "SC": ["原油", "crude", "oil"],
    "FU": ["燃油", "燃料油", "fuel oil"],
    "TA": ["PTA", "pta"],
    "MA": ["甲醇", "methanol"],
    "EG": ["乙二醇", "MEG"],
    "PP": ["聚丙烯", "polypropylene"],
    "L": ["聚乙烯", "塑料", "PE"],
    "V": ["PVC", "聚氯乙烯"],
    "M": ["豆粕", "soybean meal"],
    "Y": ["豆油", "soybean oil"],
    "P": ["棕榈", "棕榈油", "palm"],
    "OI": ["菜油", "菜籽油", "rapeseed"],
    "SR": ["白糖", "sugar"],
    "CF": ["棉花", "cotton"],
    "C": ["玉米", "corn"],
    "LC": ["碳酸锂", "lithium carbonate"],
    "SI": ["工业硅", "silicon"],
}

def extract_goods_from_text(text):
    """从文本中提取提及的品种"""
    mentioned = []
    text_lower = text.lower()
    for code, keywords in GOODS_KEYWORDS.items():
        for kw in keywords:
            if kw.lower() in text_lower:
                mentioned.append(code)
                break
    return list(set(mentioned))

def fetch_social_picks(twitter_urls=None, weibo_file=None):
    """社交媒体筛选品种"""
    result = {
        "timestamp": datetime.now().isoformat(),
        "step": "3d_social",
        "title": "社交媒体筛选",
        "picks": [],
        "sources": []
    }
    
    goods_mentions = {}
    
    # 处理微博数据文件
    if weibo_file and Path(weibo_file).exists():
        try:
            with open(weibo_file, 'r', encoding='utf-8') as f:
                weibo_data = json.load(f)
            
            for post in weibo_data:
                content = post.get("content", "") + post.get("title", "")
                goods = extract_goods_from_text(content)
                
                result["sources"].append({
                    "platform": "weibo",
                    "author": post.get("author", "unknown"),
                    "content": content[:100] + "..." if len(content) > 100 else content,
                    "goods": goods
                })
                
                for g in goods:
                    goods_mentions[g] = goods_mentions.get(g, 0) + 1
        except Exception as e:
            result["weibo_error"] = str(e)
    
    # 处理Twitter URLs (如果提供)
    if twitter_urls:
        skill_dir = Path.home() / ".gemini/antigravity/skills/baoyu-danger-x-to-markdown"
        if skill_dir.exists():
            for url in twitter_urls:
                try:
                    # 调用x-to-markdown skill
                    cmd = f"npx -y bun {skill_dir}/scripts/main.ts {url} --json"
                    proc = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=30)
                    if proc.returncode == 0:
                        tweet_data = json.loads(proc.stdout)
                        content = tweet_data.get("content", "")
                        goods = extract_goods_from_text(content)
                        
                        result["sources"].append({
                            "platform": "twitter",
                            "url": url,
                            "content": content[:100] + "..." if len(content) > 100 else content,
                            "goods": goods
                        })
                        
                        for g in goods:
                            goods_mentions[g] = goods_mentions.get(g, 0) + 1
                except Exception as e:
                    result["sources"].append({
                        "platform": "twitter",
                        "url": url,
                        "error": str(e)
                    })
    
    # 汇总picks
    for code, count in sorted(goods_mentions.items(), key=lambda x: x[1], reverse=True):
        result["picks"].append({
            "good_code": code,
            "mentions": count,
            "source": "social"
        })
    
    if not result["picks"]:
        result["note"] = "未检测到品种提及。请提供 --weibo 或 --twitter 参数"
    
    return result

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="社交媒体品种筛选")
    parser.add_argument("--weibo", help="微博数据JSON文件路径")
    parser.add_argument("--twitter", nargs="+", help="Twitter URL列表")
    args = parser.parse_args()
    
    data = fetch_social_picks(
        twitter_urls=args.twitter,
        weibo_file=args.weibo
    )
    print(json.dumps(data, ensure_ascii=False, indent=2))
