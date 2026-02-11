#!/usr/bin/env python3
"""
Step 5e: 单品种报告生成 (Agent模式)
功能: 汇总各维度数据，生成LLM提示词文件 (prompt.md)，供IDE Agent读取并生成报告。
注意: 此脚本不再直接调用LLM API。
"""

import json
import argparse
import sys
import os
from pathlib import Path
from datetime import datetime

CONTRACT_ANALYSIS_PROMPT = """
你是一位资深期货交易员。请根据以下多维度数据，对【{name} ({code})】进行深度分析。

## 1. 综合数据
- **基本信息**: {name} ({code})
- **时间**: {time}

## 2. 新闻面分析 (News)
{news_content}

## 3. 技术面分析 (Tech)
{tech_content}

## 4. 期权面分析 (Option)
{option_content}

## 5. 产业链与板块共振 (Chain & Sector)
{chain_content}

## 6. 预测市场 (Polymarket)
{poly_content}

---

## 请输出分析报告 (Markdown格式):

1.  **核心观点 (TL;DR)**: 一句话判断多空方向及强度 (强烈看多/看多/震荡/看空/强烈看空)。
2.  **维度评分 (0-10)**:
    - 新闻情绪: _/10
    - 技术形态: _/10
    - 产业链共振: _/10
    - 综合得分: _/10
3.  **详细逻辑**:
    - **利多因素**: (列出关键点)
    - **利空因素**: (列出关键点)
    - **产业链逻辑**: (板块共振/上下游传导)
    - **关键价位**: (支撑位/压力位)
4.  **交易计划**:
    - 建议策略: (做多/做空/观望/套利)
    - 入场区间:
    - 止损位:
    - 止盈目标:

请保持客观、专业。如果数据缺失，请在分析中说明。
"""

def load_json(path):
    if not path.exists():
        return {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return {}

def format_news(data):
    if not data: return "无数据"
    
    parts = []
    
    # 1. News
    news_items = data.get("news", [])
    if news_items:
        parts.append("### A. 最新资讯")
        for i, item in enumerate(news_items[:5], 1):
            title = item.get('title', '无标题')
            source = item.get('source', '未知')
            content = item.get('content', '')[:100].replace('\n', ' ')
            parts.append(f"- **{title}** ({source})\n  > {content}...")
    else:
        parts.append("### A. 最新资讯\n无相关新闻。")
        
    # 2. Stock (Inventory)
    stock_items = data.get("stock", [])
    if stock_items:
        parts.append("\n### B. 库存数据 (近5期)")
        parts.append("| 日期 | 库存 | 增减 |")
        parts.append("|---|---|---|")
        for item in stock_items[:5]:
            parts.append(f"| {item.get('日期')} | {item.get('库存')} | {item.get('增减')} |")
            
    # 3. Blog (Forum)
    blog_items = data.get("blog", [])
    if blog_items:
        parts.append("\n### C. 社区讨论 (热门)")
        # Sort by Read count if possible, but assume list is already sorted or just take top
        for i, item in enumerate(blog_items[:5], 1):
            title = item.get('标题', '')
            read = item.get('阅读', 0)
            reply = item.get('评论', 0)
            parts.append(f"- 【热度:{read}/{reply}】{title}")
            
    return "\n".join(parts)

def format_tech(data):
    if not data:
        return "无技术面数据。"
    # Extract key indicators
    signal = data.get("signal", "N/A")
    trend = data.get("trend", "N/A")
    price = data.get("price", "N/A")
    signals = ", ".join(data.get("signals", []))
    score = data.get("score", 0)
    return f"- 价格: {price}\n- 信号: {signal} (得分:{score})\n- 趋势: {trend}\n- 关键信号: {signals}\n- 详情: {json.dumps(data, ensure_ascii=False)}"

def format_option(data):
    if not data: return "无数据"
    raw = data.get("data", {})
    if not raw:
        return "无期权数据。"
    iv = raw.get("avg_iv", "N/A")
    pcr = raw.get("pcr", "N/A")
    top_c = raw.get("top_call_oi", [])
    top_p = raw.get("top_put_oi", [])
    return f"- IV: {iv}\n- PCR: {pcr}\n- 最大Call持仓: {top_c}\n- 最大Put持仓: {top_p}"

def format_chain(data):
    if not data:
        return "无产业链数据。"
    sector = data.get("sector", "未知")
    resonance = data.get("resonance", "N/A")
    relations = data.get("relations", {})
    return f"- 所属板块: {sector}\n- 板块共振: {resonance}\n- 上游: {relations.get('upstream')}\n- 下游: {relations.get('downstream')}\n- 替代品: {relations.get('substitute')}"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--code", required=True, help="Contract Code")
    parser.add_argument("--name", required=True, help="Contract Name")
    parser.add_argument("--output", required=True, help="Output Directory")
    parser.add_argument("--base-dir", required=True, help="Base Review Output Directory")
    args = parser.parse_args()
    
    contract_dir = Path(args.output)
    
    # 1. Load Data
    news_data = load_json(contract_dir / "news.json")
    tech_data = load_json(contract_dir / "tech.json")
    option_data = load_json(contract_dir / "option.json")
    poly_data = load_json(contract_dir / "poly.json")
    chain_data = load_json(contract_dir / "chain.json")
    
    # 1.1 Load Sub-Reports from step_result folder
    step_result_dir = Path(args.base_dir) / "step_result"
    
    def load_report(step_prefix, suffix):
        # e.g. step4a_{CODE}_news_result.md
        filename = f"step5{step_prefix}_{args.code}_{suffix}_result.md"
        p = step_result_dir / filename
        if p.exists():
            with open(p, "r", encoding="utf-8") as f:
                return f.read()
        return None

    news_report = load_report("a", "news")
    tech_report = load_report("b", "tech")
    option_report = load_report("c", "option")
    poly_report = load_report("d", "poly")
    chain_report = load_report("f", "chain")
    
    # 2. Construct Prompt components
    def get_section_content(report, formatter, data):
        if report:
            # Check if report is empty or just template
            if "请在此填写" in report or len(report) < 50:
                 return f"> [!WARNING] Agent Analysis Pending\n\n(No report found or report is empty)\n\n<details><summary>Raw Data</summary>\n\n{formatter(data)}\n\n</details>"
            return f"> [!NOTE] Sub-Agent Analysis\n\n{report}\n\n<details><summary>Raw Data</summary>\n\n{formatter(data)}\n\n</details>"
        return formatter(data)

    prompt = CONTRACT_ANALYSIS_PROMPT.format(
        name=args.name,
        code=args.code,
        time=datetime.now().strftime("%Y-%m-%d %H:%M"),
        news_content=get_section_content(news_report, format_news, news_data),
        tech_content=get_section_content(tech_report, format_tech, tech_data),
        option_content=get_section_content(option_report, format_option, option_data),
        chain_content=get_section_content(chain_report, format_chain, chain_data),
        poly_content=get_section_content(poly_report, lambda d: json.dumps(d, ensure_ascii=False), poly_data)
    )
    
    # 3. Save Outputs (output/step_result/step5_{CODE}_final.md)
    
    # Save prompt
    prompt_path = step_result_dir / f"step5_{args.code}_final.temp.md"
    with open(prompt_path, "w", encoding="utf-8") as f:
        f.write(prompt)
        
    print(f"   📝 Final Synthesis Prompt: {prompt_path}", file=sys.stderr)
    
    # Save Result Template
    final_report_path = step_result_dir / f"step5_{args.code}_final_result.md"
    
    if not final_report_path.exists():
        template = f"""# {args.name} ({args.code}) 最终分析报告

## 1. 核心观点 (TL;DR)
(请在此填写: 强烈看多/看多/震荡/看空/强烈看空)

## 2. 维度评分
- 新闻情绪: _/10
- 技术形态: _/10
- 产业链共振: _/10
- **综合得分**: _/10

## 3. 详细逻辑
- **利多因素**:
  - 
- **利空因素**:
  - 
- **产业链逻辑**:
  - 
- **关键价位**:
  - 支撑: 
  - 压力: 

## 4. 交易计划
- 策略: 
- 入场: 
- 止损: 
- 目标: 

---
*生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}*
"""
        with open(final_report_path, "w", encoding="utf-8") as f:
            f.write(template)
            
    print(f"   📄 Final Report Template: {final_report_path}", file=sys.stderr)

if __name__ == "__main__":
    main()
