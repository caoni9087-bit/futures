#!/usr/bin/env python3
"""
Step 5d: Polymarket 预测市场分析 (Email-based)
功能: 从 Gmail 获取 "Polymarket期货监控" 邮件，提取特定品种的内幕信号。

数据流程:
1. util/gmail.py -> 获取特定邮件 (from:danieltsing@126.com subject:Polymarket期货监控)
2. 解析邮件内容，寻找目标品种 (如 "黄金", "Gold") 相关的段落
3. 生成分析报告
"""

import sys
import json
import argparse
import re
from pathlib import Path
from datetime import datetime


# 添加项目根目录到路径
SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent
sys.path.insert(0, str(PROJECT_ROOT))

def load_polymarket_data(base_dir):
    """从 Step 0 生成的 JSON 文件加载 Polymarket 数据"""
    json_path = Path(base_dir) / "data" / "step1_polymarket.json"
    
    print(f"📂 Loading Polymarket data from: {json_path}...", file=sys.stderr)
    
    if not json_path.exists():
        print(f"⚠️ Data file not found: {json_path}", file=sys.stderr)
        return None
        
    try:
        with open(json_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"⚠️ Failed to load data: {e}", file=sys.stderr)
        return None

def extract_commodity_section(email_body, code, name):
    """
    从邮件正文中提取特定品种的段落
    
    策略:
    1. 寻找包含品种名称 (如 "黄金", "Gold", "GC") 的标题行
    2. 提取该标题行到下一个标题行之间的内容
    """
    if not email_body:
        return None

    # 规范化品种名称列表
    keywords = [code.upper()]
    if name:
        keywords.append(name)
    
    # 特殊映射
    if code.upper() == 'AU':
        keywords.extend(['Gold', '黄金'])
    elif code.upper() == 'AG':
        keywords.extend(['Silver', '白银'])
    elif code.upper() == 'CL':
        keywords.extend(['Crude', '原油', 'Oil'])
    
    # 打印调试信息
    # print(f"🔍 Searching for keywords: {keywords}", file=sys.stderr)

    lines = email_body.split('\n')
    extracted_lines = []
    in_section = False
    
    # 简单的状态机提取
    # 标题特征: "#### 🔴 黄金" 或 "### 黄金" 或 "**黄金**"
    section_header_pattern = re.compile(r'^[#\*]+.*(' + '|'.join(map(re.escape, keywords)) + r').*', re.IGNORECASE)
    # 下一个标题特征 (假设是 #### 或 ### 开头)
    next_header_pattern = re.compile(r'^[#]+ .*') 

    for line in lines:
        clean_line = line.strip()
        
        # 检查是否进入目标段落
        if section_header_pattern.match(clean_line):
            # 只有当还没有进入或者是一个新的更匹配的段落时
            if not in_section:
                in_section = True
                extracted_lines.append(line)
                continue
        
        if in_section:
            # 检查是否遇到下一个主标题 (退出条件)
            # 忽略空行和简单的分隔符
            if next_header_pattern.match(clean_line) and not section_header_pattern.match(clean_line):
                # 遇到了包含其他关键词的标题，停止
                break
            
            extracted_lines.append(line)
            
    return "\n".join(extracted_lines) if extracted_lines else None

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--code", required=True, help="Contract Code")
    parser.add_argument("--name", required=True, help="Contract Name")
    parser.add_argument("--output", help="Output Directory (Optional, unused)")
    parser.add_argument("--base-dir", required=True, help="Base Review Output Directory")
    args = parser.parse_args()
    
    # 1. Load Data from Step 0
    email = load_polymarket_data(args.base_dir)
    
    # 2. Extract Data
    content = ""
    email_date = ""
    raw_text = ""
    
    if email:
        email_date = email.get("date", "")
        # Get raw body directly
        raw_text = email.get("body", "")
        
        # 1. Try Structured Analysis First
        analysis = email.get("analysis", {})
        # Map Futures Code to Polymarket Code (if different)
        POLY_MAP = {
            "AU": "GC",
            "AG": "SI",
            "CU": "HG",
            "NG": "NG",
            "CL": "CL",
            "SC": "CL", # SC is crude oil too
            "IH": "A50",
            "IF": "A50",
            "IC": "A50",
            "IM": "A50",
        }
        target_code = POLY_MAP.get(args.code, args.code)
        
        # 2. Agent-Based Analysis Preparation
        # We don't call LLM here directly. We prepare the data for the Agent to analyze.
        print(f"🤖 Preparing Agent analysis data for {args.name} ({target_code})...", file=sys.stderr)
        
        # Prepare data for LLM
        all_items_text = []
        for key, item in analysis.items():
            item_text = f"Item: {item.get('name', 'Unknown')}\nSignals: {item.get('signals', [])}\nStrategies: {item.get('strategies', [])}\nDetails: {item.get('content', '')}"
            all_items_text.append(item_text)
            
        if not all_items_text and raw_text:
             all_items_text.append(f"Raw Email Body (Partial): {raw_text[:3000]}")

        # Construct Prompt content
        prompt_content = f"""
You are an expert crypto-market and prediction market analyst (Smart Money Hunter).
I have extracted the following market intelligence from a Polymarket email.
Your task is to identify "Smart Money" and "Insider Signals" relevant to "{args.name}" (Code: {target_code}) and provide a deep-dive analysis.

Target Commodity: {args.name}
Related Keywords: {target_code}, {args.name}, related commodities or economic events.

Extracted Market Items:
{json.dumps(analysis, ensure_ascii=False, indent=2)}

Please analyze the data and provide a report in the following format:

### **1. Core Strategy Summary**
*   **Fund Flow**: Describe the "Smart Money" positioning (e.g., Insider money is piling into extreme long calls...).
*   **Logic**: Explain the reasoning (e.g., Follow order book imbalances > 3x).

### **2. Specific Trade Recommendations (Focus on {args.name})**
*   **Market Signal**: (e.g., Extreme Bearish / Long Gamma)
*   **Signal Details**: Cite specific data points like "Sell Wall of $10M" or "Buy Imbalance 31x".
*   **Actionable Advice**:
    *   **Strategy**: (e.g., Short Volatility / Buy 'Yes')
    *   **Specific Targets**: (e.g., Buy 'No' on $10k Gold).

### **3. Summary Table**
| Asset | Contract | Signal Strength | Direction | Action |
| --- | --- | --- | --- | --- |
| {args.name} | ... | ... | ... | ... |

**Risk Warning**:
Mention that Polymarket data differs from CME liquidity and should be used as a sentiment/insider radar.

### **4. Insider Trading Flag (内幕交易标记)**
For each prediction contract, evaluate whether the data suggests potential insider activity.
Flag as **"高度疑似内幕交易"** (Highly Suspected Insider Trading) if ANY of these conditions are met:
- Order imbalance ratio > 5x (extreme one-sided positioning)
- Single wallet controlling > 50% of volume
- Price spike > 30% inconsistent with public information
- Large single orders (> $100k) appearing before major news events

Use the tag `🚨 高度疑似内幕` in the output for flagged items.

**Tone**: Professional, Insightful, "Smart Money" focused. Use emojis (🔴, 🟢, ⚠️, 🚨) for visual hierarchy.
"""
        # Save prompt file
        # Folder Structure: output/review/step4/{CODE}/
        goods_dir = Path(args.base_dir) / "step5" / args.code
        goods_dir.mkdir(parents=True, exist_ok=True)
        
        prompt_path = goods_dir / "poly_prompt.md"
        with open(prompt_path, "w", encoding="utf-8") as f:
            f.write(prompt_content)
        print(f"   📝 Saved Agent prompt to {prompt_path}", file=sys.stderr)

        # Content for the report is just a placeholder or the fallback structured data if available
        if analysis and target_code in analysis:
            item = analysis[target_code]
            content = f"""### {item.get('name', target_code)} (Rule-Based)
* **市场信号**: {item.get('signal', 'N/A')}
* **操作建议**: {item.get('strategy', 'N/A')}

{item.get('content', '')}

<!-- AGENT_ANALYSIS_START -->
<!-- Please run the Agent on {prompt_path} and paste result here -->
<!-- AGENT_ANALYSIS_END -->
"""
        else:
            content = f"""
No direct rule-based match found.

<!-- AGENT_ANALYSIS_START -->
<!-- Please run the Agent on {prompt_path} and paste result here -->
<!-- AGENT_ANALYSIS_END -->
"""
    else:
        print("⚠️ No email data available.", file=sys.stderr)

    # 3. Save Raw Data
    # Folder Structure: output/review/step4/{CODE}/
    goods_dir = Path(args.base_dir) / "step5" / args.code
    goods_dir.mkdir(parents=True, exist_ok=True)
    
    result = {
        "timestamp": datetime.now().isoformat(),
        "step": "5d_polymarket",
        "code": args.code,
        "name": args.name,
        "email_date": email_date,
        "found_content": bool(content),
        "raw_content": content # 只保存提取出的部分
    }
    
    json_path = goods_dir / "poly.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
        
    # 4. Generate Result
    step_result_dir = Path(args.base_dir) / "step_result"
    step_result_dir.mkdir(parents=True, exist_ok=True)
    
    result_filename = f"step5d_{args.code}_poly_result.md"
    result_path = step_result_dir / result_filename
    
    if content:
        print(f"   ✅ Found Polymarket signals for {args.name}", file=sys.stderr)
        
        # 生成报告
        report = f"""# {args.name} ({args.code}) Polymarket 预测分析

## 核心信号
{content}

## 交易建议
(基于上述信号的自动建议或人工判断)
- 若出现 **买方失衡** (Buy Imbalance) -> 关注 **多头** 机会
- 若出现 **卖单压顶** (Sell Wall) -> 关注 **空头/阻力** 机会

---
*数据来源: 邮件监控 ({email_date})*
*生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}*
"""
    else:
        print(f"   ℹ️ No Polymarket signals found for {args.name}", file=sys.stderr)
        report = f"""# {args.name} ({args.code}) Polymarket 预测分析

## 核心信号
*暂无特定监控信号*

---
*数据来源: 邮件监控 (未找到相关内容)*
*生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}*
"""

    with open(result_path, "w", encoding="utf-8") as f:
        f.write(report)
        
    print(f"   📄 Result: {result_path}", file=sys.stderr)

if __name__ == "__main__":
    main()
