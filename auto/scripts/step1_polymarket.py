
import sys
import os
import json
import argparse
from pathlib import Path
from datetime import datetime

# Add project root to sys.path
file_path = Path(__file__).resolve()
project_root = file_path.parent.parent.parent
sys.path.append(str(project_root))

from auto.util.gmail_poly import fetch_latest_email_body
from auto.util.llm_client import LLMClient

POLYMARKET_PROMPT = """
你是一位专注于预测市场 (Prediction Markets) 的套利交易员。请根据以下 Polymarket 的"Smart Money"信号，分析当前市场的风险偏好与潜在黑天鹅事件。

## 📅 分析日期: {date}

## 🔮 Polymarket 信号汇总
{poly_summary}

## 🎯 分析任务

请撰写一份 Polymarket 市场分析报告。

### 1. 市场情绪概览
- **风险偏好**: 资金是在追逐高风险回报，还是在对冲尾部风险？
- **热点板块**: 资金集中在哪些领域 (地缘政治、货币政策、选举等)？

### 2. 高置信度信号分析
请列出置信度为 [High] 的信号，并解读其背后的逻辑：

| 标的 | 信号方向 | 置信度 | 隐含概率 | 核心逻辑 |
|---|---|---|---|---|
| ... | ... | ... | ... | ... |

### 3. 对传统金融市场的影响
- 这些预测信号对 黄金/原油/美债/汇率 可能产生什么影响？

## ⚠️ 风格要求
- 直接给结论，不要罗列数据。
- 重点关注**异常值**和**高额投注**。
- 输出格式必须符合 Markdown。
"""

def save_agent_prompt(data, output_dir):
    """保存供Agent使用的分析提示词"""
    print("🤖 Generating Agent Prompt...", file=sys.stderr)
    
    poly_summary = "\\n".join(data.get("summary", []))
    
    # 构建 Prompt
    prompt = POLYMARKET_PROMPT.format(
        date=data.get("target_date"),
        poly_summary=poly_summary
    )
    
    # 保存到文件
    output_dir = Path(output_dir)
    filepath = output_dir / "step1_agent_prompt.md"
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(prompt)
        
    return str(filepath)

def call_llm_analysis_step1(data):
    """调用LLM进行Polymarket分析"""
    poly_summary = "\n".join(data.get("summary", []))
    if not poly_summary:
        return None

    prompt = POLYMARKET_PROMPT.format(
        date=data.get("target_date"),
        poly_summary=poly_summary
    )

    messages = [
        {"role": "system", "content": "你是一位专注于预测市场的套利交易员，输出语言为中文，格式为 Markdown。"},
        {"role": "user", "content": prompt}
    ]

    try:
        print("🤖 Step 1: 调用 LLM 进行 Polymarket 分析...", file=sys.stderr)
        client = LLMClient()
        result = client.chat(messages=messages, max_tokens=8000)
        if result:
            print("✅ Step 1: LLM 分析完成", file=sys.stderr)
            return result
    except Exception as e:
        print(f"⚠️ Step 1 LLM 分析失败: {e}", file=sys.stderr)
    return None


def generate_final_markdown(data, output_dir, llm_analysis=None):
    """生成最终的step1分析结果markdown"""
    output_dir = Path(output_dir)
    
    lines = [
        "# Step 1: Polymarket 预测市场分析",
        "",
        f"**日期**: {data.get('target_date', '')}",
        f"**生成时间**: {data.get('timestamp', '')}",
        "",
        "---",
        "",
        "## 📊 信号摘要",
        "",
    ]
    
    for s in data.get("summary", []):
        lines.append(f"- {s}")
        
    if not data.get("summary"):
        lines.append("- 暂无显著信号")
        
    lines.extend([
        "",
        "---",
        "",
    ])
    
    if llm_analysis:
        lines.extend([
            "## 🎯 综合分析",
            "",
            llm_analysis,
            "",
        ])
    else:
        lines.extend([
            "## 🎯 综合分析 (LLM分析失败)",
            "",
            "_LLM分析未能完成，请检查API配置_",
            "",
        ])
    
    lines.append("---")
    
    # 确保step_result目录存在
    result_dir = output_dir / "step_result"
    result_dir.mkdir(parents=True, exist_ok=True)
    
    # 保存文件到step_result目录
    filepath = result_dir / "step1_result.md"
    with open(filepath, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    
    return str(filepath)

def fetch_polymarket_data(output_dir):
    """获取Polymarket数据并保存"""
    print("📧 Fetching Polymarket data...", file=sys.stderr)
    try:
        email_data = fetch_latest_email_body('subject:Polymarket')
        if not email_data:
            return None
            
        # 保存原始数据
        if output_dir:
            data_dir = Path(output_dir) / "data"
            data_dir.mkdir(parents=True, exist_ok=True)
            json_path = data_dir / "step1_polymarket.json"
            
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump(email_data, f, ensure_ascii=False, indent=2)
                
        return email_data
    except Exception as e:
        print(f"⚠️ Polymarket fetch failed: {e}", file=sys.stderr)
        return None

def generate_polymarket_summary(poly_data):
    """生成Polymarket简要汇总"""
    if not poly_data:
        return ["Polymarket: 获取失败或无数据"]
        
    analysis = poly_data.get("analysis", {})
    summary = []
    
    # 统计有多少个品种有高置信度信号
    high_conf_count = 0
    assets = []
    
    for code, item in analysis.items():
        raw_items = item.get("raw_items", {})
        signals = raw_items.get("signals", [])
        
        high_signals = [s for s in signals if "置信度: 高" in s or "[High]" in s]
        if high_signals:
            high_conf_count += len(high_signals)
            assets.append(item.get("name", code))
            
    if high_conf_count > 0:
        summary.append(f"Polymarket: 发现 {high_conf_count} 个高置信度信号 ({', '.join(assets[:3])}...)")
        
        # 添加具体的信号描述
        for code, item in analysis.items():
             raw_items = item.get("raw_items", {})
             signals = raw_items.get("signals", [])
             for s in signals:
                 if "置信度: 高" in s or "[High]" in s:
                     summary.append(f"  - [{code}] {s}")

    else:
        summary.append("Polymarket: 暂无高置信度信号")
        
    return summary

def run_step1(target_date=None, output_dir=None):
    """执行 Step 1: Polymarket 分析"""
    if target_date is None:
        target_date = datetime.now().date()
    elif isinstance(target_date, str):
        target_date = datetime.strptime(target_date, "%Y-%m-%d").date()
        
    result = {
        "timestamp": datetime.now().isoformat(),
        "target_date": str(target_date),
        "step": "1_polymarket",
        "title": "Polymarket 预测市场分析",
        "summary": [],
        "result_file": None,
        "prompt_file": None
    }
    
    # 获取 Polymarket 数据
    poly_data = fetch_polymarket_data(output_dir)
    
    # 生成摘要
    if poly_data:
        result["summary"] = generate_polymarket_summary(poly_data)
        
    # 生成输出文件
    if output_dir:
        llm_analysis = call_llm_analysis_step1(result)
        result["result_file"] = generate_final_markdown(result, output_dir, llm_analysis=llm_analysis)
        
    return result

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="获取 Polymarket 预测市场数据")
    parser.add_argument("--date", "-d", help="目标日期 YYYY-MM-DD，默认今天")
    parser.add_argument("--output", "-o", help="输出目录")
    args = parser.parse_args()
    
    data = run_step1(args.date, args.output)
    
    if args.output:
        print(f"🤖 Agent Prompt: {data.get('prompt_file')}")
        print(f"📄 结果文件: {data.get('result_file')}")
    else:
        print(json.dumps(data, ensure_ascii=False, indent=2))
