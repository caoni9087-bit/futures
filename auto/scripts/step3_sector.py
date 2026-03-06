#!/usr/bin/env python3
"""
Step 3: 板块轮动分析 (Sector Rotation Analysis)
使用本地API获取板块涨跌数据，生成LLM分析提示词和结果markdown
"""

import requests
import json
import sys
from datetime import datetime
from pathlib import Path

# Add project root to sys.path
file_path = Path(__file__).resolve()
project_root = file_path.parent.parent.parent
sys.path.append(str(project_root))

from auto.util.llm_client import LLMClient

API_HOST = "http://127.0.0.1:8000"

# ============================================================
# LLM 分析提示词模板
# ============================================================

SECTOR_ANALYSIS_PROMPT = """
你是一位资深期货板块分析师。请根据以下板块轮动数据，进行专业分析。

## 今日板块数据 ({date})

### 板块涨跌排行
{sector_ranking}

### 各板块品种明细
{sector_details}

---

## 请提供以下分析

### 1. 资金流向判断
- 今日资金主要流入哪些板块？
- 哪些板块在流出？

### 2. 板块轮动规律
- 近期板块轮动特征
- 当前处于什么轮动阶段？

### 3. 板块强弱分析
| 板块 | 强弱等级 | 操作建议 |
|------|----------|----------|

### 4. 下一个潜力板块预测
基于轮动规律，预判下一个可能走强的板块

### 5. 具体操作建议
给出2-3个板块层面的操作策略

请用简洁专业的中文回答。
"""

def fetch_sector_data():
    """获取期货板块数据"""
    result = {
        "timestamp": datetime.now().isoformat(),
        "step": "3_sector",
        "title": "板块轮动分析",
        "sectors": [],
        "ranking": [],
        "all_categories": []
    }
    
    # 获取板块分类数据
    category_url = f"{API_HOST}/polls/api/trade/category"
    preview_url = f"{API_HOST}/polls/preview"
    
    try:
        # 先获取market preview中的板块数据
        resp = requests.get(preview_url, timeout=60)
        if resp.status_code == 200:
            data = resp.json()
            
            # 板块涨幅前三
            if "categoryUpTop3" in data:
                for item in data["categoryUpTop3"]:
                    result["sectors"].append({
                        "name": item.get("name", ""),
                        "percent": item.get("percent", 0),
                        "direction": "up"
                    })
            
            # 板块跌幅前三
            if "categoryDownTop3" in data:
                for item in data["categoryDownTop3"]:
                    result["sectors"].append({
                        "name": item.get("name", ""),
                        "percent": item.get("percent", 0),
                        "direction": "down"
                    })
        
        # 获取完整板块分类
        resp2 = requests.get(category_url, timeout=60)
        if resp2.status_code == 200:
            categories = resp2.json()
            if isinstance(categories, list):
                result["all_categories"] = categories
            elif isinstance(categories, dict) and "data" in categories:
                result["all_categories"] = categories["data"]
                
    except requests.exceptions.ConnectionError:
        result["error"] = f"无法连接到本地API服务器 {API_HOST}"
    except Exception as e:
        result["error"] = str(e)
    
    # 生成排名
    if result["sectors"]:
        sorted_sectors = sorted(
            result["sectors"],
            key=lambda x: x["percent"],
            reverse=True
        )
        result["ranking"] = [
            {"sector": s["name"], "percent": round(s["percent"] * 100, 2), "direction": s["direction"]}
            for s in sorted_sectors
        ]
    
    return result

def format_sector_ranking(ranking):
    """格式化板块排名表格"""
    if not ranking:
        return "无数据"
    
    lines = ["| 排名 | 板块 | 涨跌幅 | 方向 |", "|------|------|--------|------|"]
    for i, item in enumerate(ranking, 1):
        direction = "🔼" if item.get("direction") == "up" else "🔽"
        pct = item.get("percent", 0)
        pct_str = f"+{pct:.2f}%" if pct > 0 else f"{pct:.2f}%"
        lines.append(f"| {i} | {item['sector']} | {pct_str} | {direction} |")
    return "\n".join(lines)

def format_sector_details(categories):
    """格式化板块品种明细"""
    if not categories:
        return "无数据"
    
    lines = []
    for cat in categories[:10]:  # 最多显示10个板块
        name = cat.get("name", cat.get("category", ""))
        goods = cat.get("goods", cat.get("items", []))
        if name and goods:
            goods_str = ", ".join([g.get("name", g) if isinstance(g, dict) else str(g) for g in goods[:5]])
            lines.append(f"- **{name}**: {goods_str}")
    return "\n".join(lines) if lines else "无数据"

def generate_llm_prompt(data):
    """生成LLM分析提示词"""
    prompt = SECTOR_ANALYSIS_PROMPT.format(
        date=data.get("timestamp", "")[:10],
        sector_ranking=format_sector_ranking(data.get("ranking", [])),
        sector_details=format_sector_details(data.get("all_categories", []))
    )
    return prompt


def call_llm_analysis_step3(data):
    """调用LLM进行板块轮动分析"""
    prompt = generate_llm_prompt(data)
    if not prompt:
        return None

    messages = [
        {"role": "system", "content": "你是一位资深期货板块分析师，输出语言为中文，格式为 Markdown。"},
        {"role": "user", "content": prompt}
    ]

    try:
        print("🤖 Step 3: 调用 LLM 进行板块轮动分析...", file=sys.stderr)
        client = LLMClient()
        result = client.chat(messages=messages, max_tokens=8000)
        if result:
            print("✅ Step 3: LLM 分析完成", file=sys.stderr)
            return result
    except Exception as e:
        print(f"⚠️ Step 3 LLM 分析失败: {e}", file=sys.stderr)
    return None

def generate_result_markdown(data, output_dir):
    """生成结果markdown文件"""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 确保step_result目录存在
    result_dir = output_dir / "step_result"
    result_dir.mkdir(parents=True, exist_ok=True)
    
    lines = [
        "# Step 3: 板块轮动分析",
        "",
        f"**日期**: {data.get('timestamp', '')[:10]}",
        f"**生成时间**: {data.get('timestamp', '')}",
        "",
        "---",
        "",
        "## 📊 板块涨跌排行",
        "",
        format_sector_ranking(data.get("ranking", [])),
        "",
        "---",
        "",
        "## 📋 各板块品种明细",
        "",
        format_sector_details(data.get("all_categories", [])),
        "",
        "---",
        "",
    ]
    
    # 调用LLM分析
    llm_analysis = call_llm_analysis_step3(data)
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
    
    # 保存结果文件到step_result目录
    result_path = result_dir / "step3_result.md"
    with open(result_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    
    # 保存原始JSON数据
    json_path = output_dir / "step3_data.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    return {
        "result_file": str(result_path),
        "json_file": str(json_path)
    }



if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="获取板块轮动数据")
    parser.add_argument("--output", "-o", help="输出目录，用于生成分析文件")
    parser.add_argument("--json", "-j", action="store_true", help="仅输出JSON格式")
    args = parser.parse_args()
    
    data = fetch_sector_data()
    
    if args.output:
        files = generate_result_markdown(data, args.output)
        print(f"✅ 生成板块分析文件")
        print(f"📄 结果文件: {files['result_file']}")
        print(f"📊 数据文件: {files['json_file']}")
    else:
        print(json.dumps(data, ensure_ascii=False, indent=2))
