#!/usr/bin/env python3
"""
Step 6: LLM Deep Analysis
Aggregates all JSON data and Wyckoff image to generate a comprehensive trading report using OpenAI GPT-4o.

Usage:
    python scripts/step6_llm_analyst.py --code BU --dir output/2026xxxx_review
"""

import sys
import json
import base64
import os
import argparse
from pathlib import Path
from datetime import datetime

# Add project root to path to allow importing 'util'
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = SCRIPT_DIR.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from auto.util.llm_client import LLMClient

def load_json(path):
    if path.exists():
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"⚠️ Error loading {path}: {e}", file=sys.stderr)
            return {}
    return {}

def load_markdown(path):
    """加载 Markdown 文件内容"""
    if path.exists():
        try:
            with open(path, "r", encoding="utf-8") as f:
                return f.read()
        except Exception as e:
            print(f"⚠️ Error loading {path}: {e}", file=sys.stderr)
    return ""

def encode_image(image_path):
    if not image_path.exists():
        return None
    with open(image_path, "rb") as image_file:
        return base64.b64encode(image_file.read()).decode('utf-8')

def main():
    parser = argparse.ArgumentParser(description="Step 6: LLM Deep Analysis")
    parser.add_argument("--code", required=True, help="Contract Code")
    parser.add_argument("--dir", required=True, help="Output directory")
    
    args = parser.parse_args()
    code = args.code.upper()
    output_dir = Path(args.dir)
    step5_dir = output_dir / "step5" / code
    step_result_dir = output_dir / "step_result"
    step_result_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"🧠 Step 6: LLM Deep Analysis for {code}...", file=sys.stderr)
    
    # ========================================
    # 1. 加载前序步骤的 LLM 分析结果 (宏观层面)
    # ========================================
    step0_analysis = load_markdown(step_result_dir / "step0_result.md")
    step1_analysis = load_markdown(step_result_dir / "step1_result.md")
    step2_analysis = load_markdown(step_result_dir / "step2_result.md")
    step3_analysis = load_markdown(step_result_dir / "step3_result.md")
    
    macro_context = ""
    if step0_analysis:
        macro_context += f"\n### 全球宏观环境 (Step 0 分析结果)\n{step0_analysis}\n"
    if step1_analysis:
        macro_context += f"\n### Polymarket 预测市场信号 (Step 1 分析结果)\n{step1_analysis}\n"
    if step2_analysis:
        macro_context += f"\n### 国内期货市场总览 (Step 2 分析结果)\n{step2_analysis}\n"
    if step3_analysis:
        macro_context += f"\n### 板块轮动分析 (Step 3 分析结果)\n{step3_analysis}\n"
    
    # ========================================
    # 2. 加载品种级原始数据 (Step 5 子步骤)
    # ========================================
    news_data = load_json(step5_dir / "news.json")
    tech_data = load_json(step5_dir / "tech.json")
    option_data = load_json(step5_dir / "option.json")
    chain_data = load_json(step5_dir / "chain.json")
    
    # ========================================
    # 3. 加载 Polymarket 品种级数据 (Step 5d)
    # ========================================
    poly_data = load_json(step5_dir / "poly.json")
    poly_analysis = load_markdown(step_result_dir / f"step5d_{code}_poly_result.md")
    poly_summary = ""
    if poly_analysis:
        poly_summary = f"\n## 6. Polymarket 预测市场数据 (品种级)\n{poly_analysis}\n"
    elif poly_data:
        poly_summary = f"\n## 6. Polymarket 预测市场数据 (品种级)\n{poly_data.get('raw_content', '暂无数据')}\n"
    
    # ========================================
    # 4. 加载威科夫图表
    # ========================================
    wyckoff_path = output_dir / f"step4e_{code}_wyckoff.png"
    wyckoff_b64 = encode_image(wyckoff_path)
    
    if not wyckoff_b64:
        print(f"⚠️ Wyckoff image not found at {wyckoff_path}", file=sys.stderr)

    # ========================================
    # 5. 加载社交舆情数据
    # ========================================
    social_data = load_json(output_dir / "step4_data.json")
    social_summary = ""
    if social_data:
        tw_count = social_data.get("twitter_count", 0)
        wb_count = social_data.get("weibo_count", 0)
        tw_samples = social_data.get("twitter_data", [])[:5]
        wb_samples = social_data.get("weibo_data", [])[:5]
        social_summary = f"""
## 7. 社交舆情数据 (Social Sentiment)
Twitter 推文数: {tw_count}, Weibo 微博数: {wb_count}

### Twitter 样本 (最新5条):
{"---".join(tw_samples) if tw_samples else "(无数据)"}

### Weibo 样本 (最新5条):
{"---".join(wb_samples) if wb_samples else "(无数据)"}
"""

    # ========================================
    # 6. 构建完整的上下文数据包
    # ========================================
    context_text = f"""
# {code} 品种深度分析数据包
日期: {datetime.now().strftime('%Y-%m-%d')}

---
# 第一部分：宏观环境与市场总览 (前序步骤 LLM 分析结果)

以下是前序分析步骤已经完成的 LLM 研判结果，请在你的分析中作为重要参考和基础：

{macro_context if macro_context else "(前序宏观分析数据不可用)"}

---
# 第二部分：{code} 品种级原始数据

## 1. 基本面数据 (Fundamentals: News & Inventory)
{json.dumps(news_data, indent=2, ensure_ascii=False)}

## 2. 技术面数据 (Technical Indicators)
{json.dumps(tech_data, indent=2, ensure_ascii=False)}

## 3. 期权数据 (Options Flow)
{json.dumps(option_data, indent=2, ensure_ascii=False)}

## 4. 产业链与关联品种 (Industry Chain & Correlations)
{json.dumps(chain_data, indent=2, ensure_ascii=False)}

## 5. 威科夫分析图表
{'(附图已通过图片方式传入，请结合图表分析)' if wyckoff_b64 else '(无威科夫图表)'}
{poly_summary}
{social_summary}
"""

    # 6. Prepare OpenAI Messages with enhanced prompt
    system_prompt = """你是一位由 Deepmind 提供的专业期货投研分析师。你精通威科夫理论 (Wyckoff Method)、基本面分析、技术面分析、期权资金流分析和产业链研究。

你的核心任务是：基于多维度数据，生成一份**专业、详细、可执行**的期货投研报告。

## 数据来源说明
你会收到两部分数据：
1. **前序分析结果** — 来自 Step 0 (全球宏观)、Step 1 (Polymarket 预测市场)、Step 2 (国内市场总览)、Step 3 (板块轮动) 的 LLM 分析报告。这些是已完成的宏观层面研判，请直接引用其结论，避免重复分析。
2. **品种级原始数据** — 包括新闻、技术指标、期权、产业链、Polymarket 品种级信号、社交舆情等 JSON/Markdown 数据。这些需要你进行深度分析。

## 报告撰写规范

每个维度的分析必须严格遵循以下三段式结构：

1. **【观察】我们看到了什么** — 客观描述数据事实、指标数值、图表形态
2. **【解读】这说明了什么** — 基于专业知识解释数据背后的含义、驱动逻辑
3. **【预期】预期会怎样** — 给出该维度下的方向性判断和可能的演变路径

最终的综合研判部分，必须将所有维度的信号进行交叉验证，识别共振与矛盾，给出概率化的方向判断和具体的交易计划。

报告语言：中文
报告格式：Markdown
报告风格：专业投研报告，措辞严谨，逻辑清晰，数据详实"""

    user_prompt = f"""请基于以下多维度数据，为期货品种 **{code}** 撰写一份完整的深度投研报告。

{context_text}

---

## 报告结构要求 (请严格按此结构输出)

### 一、威科夫市场结构分析 (Wyckoff Structure Analysis)
{'请结合附图中的威科夫形态图进行分析。' if wyckoff_b64 else '(无威科夫图表，请基于技术指标数据推演市场结构)'}
- **【观察】**: 当前处于威科夫的哪个阶段 (吸筹/派发/上涨/下跌)？关键事件 (SC/AR/ST/Spring/UTAD/SOW) 是否出现？成交量与价格的配合关系如何？
- **【解读】**: 当前阶段的市场含义是什么？主力资金的意图是什么（吸货/出货/洗盘）？
- **【预期】**: 下一步最可能演变到什么阶段？关键确认信号是什么？

### 二、技术面分析 (Technical Analysis)
- **【观察】**: 均线系统 (MA5/MA10/MA20) 的排列方式、MACD 柱状图和信号线状态、RSI 数值及超买超卖区域、布林带位置、KDJ 金叉/死叉、关键支撑位和阻力位。请列出具体数值。
- **【解读】**: 各指标之间是否存在共振或背离？趋势强度如何？当前处于趋势的什么阶段（初期/中期/末期）？
- **【预期】**: 技术面给出的方向信号是什么？关键转折点位在哪里？

### 三、基本面分析 (Fundamental Analysis)
- **【观察】**: 近期重要新闻/政策有哪些？供需格局如何（库存、产量、开工率、需求端）？宏观环境（美元、原油、政策）对该品种有何影响？
- **【解读】**: 当前基本面的核心矛盾是什么？利多因素和利空因素分别有哪些？哪些是短期扰动、哪些是中长期趋势？
- **【预期】**: 基本面未来1-2周的演变方向？是否有即将到来的关键时间节点（数据发布、政策会议等）？

### 四、期权与资金情绪分析 (Options & Sentiment)
- **【观察】**: 隐含波动率 (IV) 水平及其变化趋势、PCR (持仓比) 数值、看涨/看跌持仓量分布、是否有异常大单或偏度变化？
- **【解读】**: 期权市场定价了怎样的预期？机构资金的实际行为（对冲/投机/做波动率）是什么？市场情绪偏向哪个方向？
- **【预期】**: 期权信号对标的价格的领先指示是什么？波动率变化暗示了怎样的行情？

### 五、产业链与关联品种共振 (Industry Chain & Correlation)
- **【观察】**: 上下游品种（如铁矿石、焦炭、热卷等）的走势如何？跨品种相关性是否出现异常？是否有利润传导的信号？
- **【解读】**: 产业链是否形成共振？价差/利润是否处于极端位置？关联品种是否有领先/滞后效应？
- **【预期】**: 产业链共振对本品种的方向性含义是什么？

### 六、Polymarket 预测市场分析 (Prediction Market Signals)
- **【观察】**: Polymarket 上与该品种相关的合约有哪些？Smart Money 的持仓方向和规模如何？是否存在高置信度信号？
- **【解读】**: 预测市场的资金流向暗示了怎样的市场预期？与传统市场的定价是否存在分歧？是否有潜在的黑天鹅风险信号？
- **【预期】**: 预测市场信号对该品种的短期方向有何指引？

### 七、社交舆情分析 (Social Sentiment)
- **【观察】**: Twitter (海外) 和 Weibo (国内) 上的主要讨论话题、情绪倾向、KOL 观点。
- **【解读】**: 市场参与者的情绪是恐慌/贪婪/观望？散户与机构的认知是否存在分歧？是否存在反向指标信号？
- **【预期】**: 舆情情绪对短期价格的可能影响？

---

### 八、综合研判与交易策略 (Comprehensive Synthesis & Trading Plan)

这是报告最核心的部分，请务必详尽：

#### 8.1 多维度信号汇总表
请用表格形式汇总各维度的方向信号（看多/看空/中性）和信号强度（强/中/弱）。

#### 8.2 信号共振与矛盾分析
- 哪些维度的信号形成了共振（方向一致）？
- 哪些维度之间存在矛盾？如何权衡？
- 当前的核心矛盾是什么？

#### 8.3 综合方向判断
- **方向偏向**: (看多/看空/中性震荡)
- **确信度**: (高/中/低) 及量化概率
- **时间框架**: 该判断适用于什么周期（日内/短期1-3天/中期1-2周）
- **核心逻辑**: 用2-3句话概括判断依据

#### 8.4 具体交易计划
- **策略方向**: 做多/做空/观望
- **入场区间**: 具体价位
- **止损位**: 具体价位及设置逻辑
- **第一目标**: 具体价位
- **第二目标**: 具体价位
- **仓位建议**: 轻仓/标准/重仓
- **持仓周期**: 预计持仓时间

#### 8.5 风险提示
- 列出可能导致判断失效的 2-3 个核心风险因素
- 给出需要立刻止损/离场的信号

---
请输出完整的 Markdown 格式报告，内容越详细越好。"""

    messages = [
        {
            "role": "system",
            "content": system_prompt
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": user_prompt
                }
            ]
        }
    ]

    if wyckoff_b64:
        messages[1]["content"].append({
            "type": "image_url",
            "image_url": {
                "url": f"data:image/png;base64,{wyckoff_b64}"
            }
        })

    # 7. Call LLM
    try:
        client = LLMClient()
        report_content = client.chat(messages=messages, max_tokens=8000)
        
        # Check for error message returned by LLMClient (simple check, though LLMClient logs errors)
        if report_content.startswith("Error:"):
             print(f"❌ LLM generation error: {report_content}", file=sys.stderr)
             # We might want to exit or continue based on preference, exiting for now as it's critical
             sys.exit(1)
        
        # 6. Save Result
        output_file = step_result_dir / f"step6_{code}_llm_result.md"
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(report_content)
            
        print(f"✅ LLM Report saved to: {output_file}", file=sys.stderr)
        
    except Exception as e:
        print(f"❌ LLM generation failed: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
