#!/usr/bin/env python3
"""
Step 4e: 单品种报告生成 (Agent模式)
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
    items = data.get("news", [])
    if not items:
        return "无相关新闻数据。"
    lines = []
    for i, item in enumerate(items[:5], 1):
        lines.append(f"- {item.get('title', '')} ({item.get('source', '')})")
    return "\n".join(lines)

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
    
    # 2. Construct Prompt
    prompt = CONTRACT_ANALYSIS_PROMPT.format(
        name=args.name,
        code=args.code,
        time=datetime.now().strftime("%Y-%m-%d %H:%M"),
        news_content=format_news(news_data),
        tech_content=format_tech(tech_data),
        option_content=format_option(option_data),
        chain_content=format_chain(chain_data),
        poly_content=json.dumps(poly_data, ensure_ascii=False)
    )
    
    # 3. Save Outputs (Prompt only)
    
    # Save prompt
    prompt_path = contract_dir / "prompt.md"
    with open(prompt_path, "w", encoding="utf-8") as f:
        f.write(prompt)
        
    print(f"   📝 Prompt generated: {prompt_path}", file=sys.stderr)
    
    # Save Placeholder Report
    report_path = contract_dir / "report.md"
    if not report_path.exists():
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(f"# {args.name} ({args.code}) 分析报告\n\n> [!IMPORTANT]\n> 此报告等待 Agent 生成。请读取 `prompt.md` 并填写分析结果。\n\n[查看 Prompt](prompt.md)")

if __name__ == "__main__":
    main()
