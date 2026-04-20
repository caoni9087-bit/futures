#!/usr/bin/env python3
"""
Step 4a: 宏观新闻筛选 (News-based Filtering)
使用util/gmail.py读取Google Alerts新闻，分析对期货品种的影响

数据流程:
1. util/gmail.py -> 获取Gmail Google Alerts邮件
2. 解析邮件内容提取新闻
3. 生成LLM分析提示词

备用方案:
- 本地API /ml/list -> 获取新闻摘要
"""

import sys
import json
import argparse
import requests
from pathlib import Path
from datetime import datetime

# 添加项目根目录到路径
SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent
sys.path.insert(0, str(PROJECT_ROOT))

# API配置
API_HOST = "http://127.0.0.1:8000"


# LLM分析提示词模板
NEWS_ANALYSIS_PROMPT = """
你是一位专业的期货市场分析师。请分析以下宏观新闻资讯，判断对国内期货市场的影响。

## 今日新闻资讯 ({date})

{news_list}

---

## 请提供以下分析

### 1. 新闻分类与重要性排序
按对期货市场影响程度，将新闻分为：
- 🔴 重大影响 (必须关注)
- 🟡 中等影响 (建议关注)
- 🟢 轻微影响 (可忽略)

### 2. 品种影响分析
| 品种 | 影响方向 | 核心逻辑 | 相关新闻 |
|------|----------|----------|----------|

### 3. 新闻驱动的交易机会
根据新闻分析，给出2-3个具体的交易建议

### 4. 风险提示
基于新闻分析，提醒需要回避的品种或方向

请用简洁专业的中文回答。
"""


def fetch_news_from_gmail() -> list:
    """
    从Gmail获取Google Alerts新闻
    使用 util/gmail.py 
    """
    try:
        # 尝试导入util/gmail模块
        from util.gmail import smart_fetch_alerts
        
        print("📧 使用util/gmail.py获取Google Alerts新闻...", file=sys.stderr)
        emails = smart_fetch_alerts(max_emails=6)
        
        news_items = []
        for email in emails:
            subject = email.get("subject", "")
            items = email.get("items", [])
            
            for item in items:
                news_items.append({
                    "title": item.get("title", ""),
                    "source": item.get("source", ""),
                    "summary": item.get("summary", ""),
                    "link": item.get("link", ""),
                    "alert_topic": subject
                })
        
        return news_items
        
    except ImportError as e:
        print(f"⚠️ Gmail模块导入失败: {e}", file=sys.stderr)
        return []
    except Exception as e:
        print(f"⚠️ Gmail获取失败: {e}", file=sys.stderr)
        return []


def fetch_news_from_api() -> list:
    """从本地API获取新闻"""
    try:
        resp = requests.get(f"{API_HOST}/ml/list", timeout=60)
        resp.raise_for_status()
        data = resp.json()
        
        news_items = []
        for item in data:
            if isinstance(item, str):
                news_items.append({
                    "title": item[:100],
                    "source": "Local API",
                    "summary": item,
                    "link": ""
                })
                continue
            news_items.append({
                "title": item.get("summary", item.get("title", ""))[:100],
                "source": "Local API",
                "summary": item.get("summary", ""),
                "link": item.get("link", "")
            })
        
        return news_items
        
    except Exception as e:
        print(f"⚠️ API获取失败: {e}", file=sys.stderr)
        return []


def format_news_for_llm(news_items: list) -> str:
    """格式化新闻列表用于LLM分析"""
    lines = []
    for i, item in enumerate(news_items, 1):
        title = item.get("title", "")
        source = item.get("source", "")
        summary = item.get("summary", "")[:200]
        
        lines.append(f"**{i}. {title}**")
        if source:
            lines.append(f"   来源: {source}")
        if summary and summary != title:
            lines.append(f"   摘要: {summary}")
        lines.append("")
    
    return "\n".join(lines)


def generate_result_markdown(data: dict, output_dir: Path):
    """生成分析结果Markdown文件"""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    news_items = data.get("news", [])
    source = data.get("source", "Unknown")
    
    lines = [
        "# Step 4a: 宏观新闻筛选",
        "",
        f"**日期**: {datetime.now().strftime('%Y-%m-%d')}",
        f"**生成时间**: {data.get('timestamp', '')}",
        f"**新闻来源**: {source}",
        f"**新闻数量**: {len(news_items)}条",
        "",
        "---",
        "",
        "## 📰 今日新闻列表",
        "",
        "| # | 标题 | 来源 |",
        "|---|------|------|",
    ]
    
    for i, item in enumerate(news_items[:30], 1):
        title = item.get("title", "")[:60]
        source_name = item.get("source", "")
        lines.append(f"| {i} | {title} | {source_name} |")
    
    lines.extend([
        "",
        "---",
        "",
        "## 🎯 LLM分析 (待填写)",
        "",
        "### 1. 新闻分类与重要性排序",
        "",
        "🔴 **重大影响 (必须关注)**",
        "- ",
        "",
        "🟡 **中等影响 (建议关注)**",
        "- ",
        "",
        "🟢 **轻微影响 (可忽略)**",
        "- ",
        "",
        "### 2. 品种影响分析",
        "",
        "| 品种 | 影响方向 | 核心逻辑 | 相关新闻 |",
        "|------|----------|----------|----------|",
        "| | | | |",
        "",
        "### 3. 新闻驱动的交易机会",
        "",
        "1. ",
        "2. ",
        "3. ",
        "",
        "### 4. 风险提示",
        "",
        "1. ",
        "2. ",
        "",
        "---",
        "",
        f"*生成时间: {datetime.now().isoformat()}*",
        "*工具脚本: scripts/step3a_news.py -> util/gmail.py*"
    ])
    
    # 确保step_result目录存在
    result_dir = output_dir / "step_result"
    result_dir.mkdir(parents=True, exist_ok=True)
    
    # 保存结果文件到step_result目录
    result_path = result_dir / "step4a_result.md"
    with open(result_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    
    # 保存LLM提示词文件
    prompt = NEWS_ANALYSIS_PROMPT.format(
        date=datetime.now().strftime('%Y-%m-%d'),
        news_list=format_news_for_llm(news_items)
    )
    prompt_path = output_dir / "step4a_news.temp.md"
    with open(prompt_path, "w", encoding="utf-8") as f:
        f.write(f"# Step 4a 新闻分析提示词\n\n{prompt}\n\n---\n*此文件由 step4a_news.py 自动生成*")
    
    # 保存JSON数据
    json_path = output_dir / "step4a_data.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    return {
        "result_file": str(result_path),
        "prompt_file": str(prompt_path),
        "json_file": str(json_path)
    }


def main():
    parser = argparse.ArgumentParser(description="Step 4a: 获取宏观新闻并分析对期货的影响")
    parser.add_argument("--output", "-o", required=True, help="输出目录")
    parser.add_argument("--source", choices=['gmail', 'api', 'auto'], default='auto',
                        help="新闻来源: gmail=Google Alerts, api=本地API, auto=自动选择")
    parser.add_argument("--json", action="store_true", help="输出JSON到stdout")
    args = parser.parse_args()
    
    print("📰 Step 4a: 宏观新闻筛选", file=sys.stderr)
    print("=" * 40, file=sys.stderr)
    
    result = {
        "timestamp": datetime.now().isoformat(),
        "step": "4a_news",
        "title": "宏观新闻筛选",
        "news": [],
        "source": ""
    }
    
    news_items = []
    
    # 尝试从Gmail获取
    if args.source in ['gmail', 'auto']:
        news_items = fetch_news_from_gmail()
        if news_items:
            result['source'] = 'Gmail (Google Alerts)'
            print(f"✅ 获取到 {len(news_items)} 条新闻", file=sys.stderr)
    
    # 如果Gmail没有获取到，尝试API
    if not news_items and args.source in ['api', 'auto']:
        print("🌐 从本地API获取新闻...", file=sys.stderr)
        news_items = fetch_news_from_api()
        if news_items:
            result['source'] = 'Local API'
            print(f"✅ 获取到 {len(news_items)} 条新闻", file=sys.stderr)
    
    result['news'] = news_items
    
    if not news_items:
        result['error'] = "未能获取到新闻数据"
        print("⚠️ 未获取到新闻数据", file=sys.stderr)
    
    # 生成输出文件
    files = generate_result_markdown(result, args.output)
    print(f"📄 结果文件: {files['result_file']}", file=sys.stderr)
    print(f"📝 提示词文件: {files['prompt_file']}", file=sys.stderr)
    print(f"📊 数据文件: {files['json_file']}", file=sys.stderr)
    
    # 输出JSON
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    
    print(f"\n✅ 新闻分析完成，共 {len(news_items)} 条新闻", file=sys.stderr)


if __name__ == "__main__":
    main()
