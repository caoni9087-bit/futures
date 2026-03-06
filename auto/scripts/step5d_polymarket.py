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
PROJECT_ROOT = SCRIPT_DIR.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from auto.util.llm_client import LLMClient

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
        # We prepare the data and call LLM directly.
        print(f"🤖 Step 5d: 调用 LLM 分析 Polymarket 信号 for {args.name} ({target_code})...", file=sys.stderr)
        
        # Construct Prompt content
        prompt_content = f"""
你是一位加密货币和预测市场分析师 (Smart Money Hunter)。
我已从 Polymarket 邮件中提取了以下市场情报。
你的任务是识别与 "{args.name}" (代码: {target_code}) 相关的 "Smart Money" 和 "内幕信号"，并提供深度分析。

目标品种: {args.name}
相关关键词: {target_code}, {args.name}

提取的市场项目:
{json.dumps(analysis, ensure_ascii=False, indent=2)}

请用中文分析数据并提供以下格式的报告:

### 1. 核心策略摘要
- **资金流向**: 描述 Smart Money 的布局方向
- **逻辑**: 解释背后的推理

### 2. 具体交易建议 (聚焦 {args.name})
- **市场信号**: (如极度看空/看多)
- **信号详情**: 引用具体数据点
- **可操作建议**: 具体策略和目标

### 3. 汇总表
| 资产 | 合约 | 信号强度 | 方向 | 操作 |
| --- | --- | --- | --- | --- |
| {args.name} | ... | ... | ... | ... |

**风险提示**: Polymarket 数据与 CME 流动性不同，应作为情绪/内幕雷达使用。

**语气**: 专业、洞察、聚焦 Smart Money。使用 emoji (🔴, 🟢, ⚠️) 来增强可读性。
"""

        # Call LLM
        llm_analysis = None
        try:
            messages = [
                {"role": "system", "content": "你是一位专注于预测市场的 Smart Money 分析师，输出语言为中文，格式为 Markdown。"},
                {"role": "user", "content": prompt_content}
            ]
            client = LLMClient()
            llm_analysis = client.chat(messages=messages, max_tokens=8000)
            if llm_analysis:
                print(f"   ✅ Step 5d: LLM 分析完成 for {target_code}", file=sys.stderr)
        except Exception as e:
            print(f"   ⚠️ Step 5d LLM 分析失败: {e}", file=sys.stderr)

        # Build content with LLM result
        if llm_analysis:
            content = llm_analysis
        elif analysis and target_code in analysis:
            item = analysis[target_code]
            content = f"""### {item.get('name', target_code)} (规则分析)
* **市场信号**: {item.get('signal', 'N/A')}
* **操作建议**: {item.get('strategy', 'N/A')}

{item.get('content', '')}
"""
        else:
            content = "_LLM分析未能完成，无规则匹配数据_"
    else:
        print("⚠️ No email data available.", file=sys.stderr)

    # 3. Save Raw Data
    goods_dir = Path(args.base_dir) / "step5" / args.code
    goods_dir.mkdir(parents=True, exist_ok=True)
    
    result = {
        "timestamp": datetime.now().isoformat(),
        "step": "5d_polymarket",
        "code": args.code,
        "name": args.name,
        "email_date": email_date,
        "found_content": bool(content),
        "raw_content": content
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
        
        report = f"""# {args.name} ({args.code}) Polymarket 预测分析

## 核心信号
{content}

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
