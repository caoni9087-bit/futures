#!/usr/bin/env python3
"""
Step 2: 宏观环境扫描 (Macro Environment Scan)
使用本地API获取市场总览数据，生成LLM分析提示词和结果markdown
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

# 本地API配置
API_HOST = "http://127.0.0.1:8000"

# ============================================================
# LLM 分析提示词模板
# ============================================================

MARKET_ANALYSIS_PROMPT = """
你是一位资深期货市场分析师。请根据以下市场总览数据，进行专业分析。

## 今日市场数据 ({date})

### 市场涨跌统计
{market_summary}

### 涨幅前三品种
{top_gainers}

### 跌幅前三品种
{top_losers}

### 板块涨幅前三
{sector_gainers}

### 板块跌幅前三
{sector_losers}

### 五连阳品种
{five_up}

### 五连阴品种
{five_down}

### 跳空高开品种
{gap_up}

### 跳空低开品种
{gap_down}

### 多单增仓前三
{long_increase}

### 空单增仓前三
{short_increase}

### 振幅最大前三
{high_volatility}

---

## 请提供以下分析

### 1. 市场整体情绪判断
- 今日市场是偏多/偏空/震荡？
- 涨跌比例分析
- 资金流向判断

### 2. 板块强弱排序
根据涨跌幅和资金流向，给出板块强弱排序

### 3. 重点关注品种
- 五连阳品种是否有追涨机会？
- 五连阴品种是否有超跌反弹？
- 多空增仓品种的主力意图分析

### 4. 风险提示
- 高振幅品种的风险
- 跳空品种的风险

### 5. 明日操作建议
给出2-3个具体的操作建议

请用简洁专业的中文回答。
"""

def format_goods_list(goods_list, max_items=5):
    """格式化品种列表为表格"""
    if not goods_list:
        return "无数据"
    
    lines = ["| 品种 | 代码 | 收盘价 | 涨跌幅 | 成交量 |", "|------|------|--------|--------|--------|"]
    for item in goods_list[:max_items]:
        name = item.get("name", "")
        code = item.get("good_code", "")
        close = item.get("close_price", 0)
        pct = item.get("percent", 0) * 100
        vol = item.get("deal_vol", 0)
        lines.append(f"| {name} | {code} | {close:.2f} | {pct:+.2f}% | {vol:,} |")
    return "\n".join(lines)

def format_sector_list(sector_list, max_items=5):
    """格式化板块列表"""
    if not sector_list:
        return "无数据"
    
    lines = ["| 板块 | 涨跌幅 |", "|------|--------|"]
    for item in sector_list[:max_items]:
        name = item.get("name", "")
        pct = item.get("percent", 0) * 100
        lines.append(f"| {name} | {pct:+.2f}% |")
    return "\n".join(lines)

def format_market_summary(summary):
    """格式化市场统计"""
    if not summary:
        return "无数据"
    
    lines = []
    if "upper" in summary:
        lines.append(f"- 上涨品种: {summary.get('upper', 0)}个")
    if "down" in summary:
        lines.append(f"- 下跌品种: {summary.get('down', 0)}个")
    if "flat" in summary:
        lines.append(f"- 持平品种: {summary.get('flat', 0)}个")
    return "\n".join(lines) if lines else str(summary)

def fetch_macro_data():
    """获取宏观市场参考数据"""
    result = {
        "timestamp": datetime.now().isoformat(),
        "step": "2_macro",
        "title": "市场总览",
        "data": {},
        "raw_data": {}
    }
    
    # 调用市场总览API
    preview_url = f"{API_HOST}/polls/preview"
    
    try:
        resp = requests.get(preview_url, timeout=60)
        if resp.status_code == 200:
            data = resp.json()
            result["raw_data"] = data
            
            # 市场涨跌统计
            if "total" in data:
                result["data"]["market_summary"] = {
                    "description": "市场涨跌统计",
                    "data": data["total"]
                }
            
            # 涨幅前三
            if "upperTop3" in data and data["upperTop3"]:
                result["data"]["top_gainers"] = {
                    "description": "涨幅前三品种",
                    "data": data["upperTop3"]
                }
            
            # 跌幅前三
            if "downTop3" in data and data["downTop3"]:
                result["data"]["top_losers"] = {
                    "description": "跌幅前三品种",
                    "data": data["downTop3"]
                }
            
            # 板块涨幅前三
            if "categoryUpTop3" in data and data["categoryUpTop3"]:
                result["data"]["sector_gainers"] = {
                    "description": "板块涨幅前三",
                    "data": data["categoryUpTop3"]
                }
            
            # 板块跌幅前三
            if "categoryDownTop3" in data and data["categoryDownTop3"]:
                result["data"]["sector_losers"] = {
                    "description": "板块跌幅前三",
                    "data": data["categoryDownTop3"]
                }
            
            # 五连阳品种
            if "five_continue_upper_goods" in data and data["five_continue_upper_goods"]:
                result["data"]["five_up"] = {
                    "description": "五连阳品种",
                    "data": data["five_continue_upper_goods"]
                }
            
            # 五连阴品种
            if "five_continue_down_goods" in data and data["five_continue_down_goods"]:
                result["data"]["five_down"] = {
                    "description": "五连阴品种",
                    "data": data["five_continue_down_goods"]
                }
            
            # 跳空高开
            if "jump_upper_goods" in data and data["jump_upper_goods"]:
                result["data"]["gap_up"] = {
                    "description": "跳空高开品种",
                    "data": data["jump_upper_goods"]
                }
            
            # 跳空低开
            if "jump_down_goods" in data and data["jump_down_goods"]:
                result["data"]["gap_down"] = {
                    "description": "跳空低开品种",
                    "data": data["jump_down_goods"]
                }
            
            # 多单增仓前三
            if "buyInTop3" in data and data["buyInTop3"]:
                result["data"]["long_increase"] = {
                    "description": "多单增仓前三",
                    "data": data["buyInTop3"]
                }
            
            # 空单增仓前三
            if "sellInTop3" in data and data["sellInTop3"]:
                result["data"]["short_increase"] = {
                    "description": "空单增仓前三",
                    "data": data["sellInTop3"]
                }
            
            # 振幅最大前三
            if "rangeMostTop3" in data and data["rangeMostTop3"]:
                result["data"]["high_volatility"] = {
                    "description": "振幅最大前三",
                    "data": data["rangeMostTop3"]
                }
                
    except requests.exceptions.ConnectionError:
        result["error"] = f"无法连接到本地API服务器 {API_HOST}，请确保服务已启动"
    except Exception as e:
        result["error"] = str(e)
    
    return result

def generate_llm_prompt(data):
    """生成LLM分析提示词"""
    d = data.get("data", {})
    
    prompt = MARKET_ANALYSIS_PROMPT.format(
        date=data.get("timestamp", "")[:10],
        market_summary=format_market_summary(d.get("market_summary", {}).get("data")),
        top_gainers=format_goods_list(d.get("top_gainers", {}).get("data")),
        top_losers=format_goods_list(d.get("top_losers", {}).get("data")),
        sector_gainers=format_sector_list(d.get("sector_gainers", {}).get("data")),
        sector_losers=format_sector_list(d.get("sector_losers", {}).get("data")),
        five_up=format_goods_list(d.get("five_up", {}).get("data")),
        five_down=format_goods_list(d.get("five_down", {}).get("data")),
        gap_up=format_goods_list(d.get("gap_up", {}).get("data")),
        gap_down=format_goods_list(d.get("gap_down", {}).get("data")),
        long_increase=format_goods_list(d.get("long_increase", {}).get("data")),
        short_increase=format_goods_list(d.get("short_increase", {}).get("data")),
        high_volatility=format_goods_list(d.get("high_volatility", {}).get("data"))
    )
    
    return prompt


def call_llm_analysis_step2(data):
    """调用LLM进行市场总览分析"""
    prompt = generate_llm_prompt(data)
    if not prompt:
        return None

    messages = [
        {"role": "system", "content": "你是一位资深期货市场分析师，输出语言为中文，格式为 Markdown。"},
        {"role": "user", "content": prompt}
    ]

    try:
        print("🤖 Step 2: 调用 LLM 进行市场总览分析...", file=sys.stderr)
        client = LLMClient()
        result = client.chat(messages=messages, max_tokens=8000)
        if result:
            print("✅ Step 2: LLM 分析完成", file=sys.stderr)
            return result
    except Exception as e:
        print(f"⚠️ Step 2 LLM 分析失败: {e}", file=sys.stderr)
    return None

def generate_result_markdown(data, output_dir):
    """生成结果markdown文件"""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    d = data.get("data", {})
    
    lines = [
        "# Step 2: 市场总览分析",
        "",
        f"**日期**: {data.get('timestamp', '')[:10]}",
        f"**生成时间**: {data.get('timestamp', '')}",
        "",
        "---",
        "",
        "## 📊 市场涨跌统计",
        "",
        format_market_summary(d.get("market_summary", {}).get("data")),
        "",
        "---",
        "",
        "## 📈 涨幅前三品种",
        "",
        format_goods_list(d.get("top_gainers", {}).get("data")),
        "",
        "## 📉 跌幅前三品种",
        "",
        format_goods_list(d.get("top_losers", {}).get("data")),
        "",
        "---",
        "",
        "## 🏢 板块涨跌排行",
        "",
        "### 涨幅前三板块",
        "",
        format_sector_list(d.get("sector_gainers", {}).get("data")),
        "",
        "### 跌幅前三板块",
        "",
        format_sector_list(d.get("sector_losers", {}).get("data")),
        "",
        "---",
        "",
        "## 🔥 趋势延续品种",
        "",
        "### 五连阳品种",
        "",
        format_goods_list(d.get("five_up", {}).get("data")),
        "",
        "### 五连阴品种",
        "",
        format_goods_list(d.get("five_down", {}).get("data")),
        "",
        "---",
        "",
        "## ⚡ 跳空品种",
        "",
        "### 跳空高开",
        "",
        format_goods_list(d.get("gap_up", {}).get("data")),
        "",
        "### 跳空低开",
        "",
        format_goods_list(d.get("gap_down", {}).get("data")),
        "",
        "---",
        "",
        "## 💰 主力资金动向",
        "",
        "### 多单增仓前三",
        "",
        format_goods_list(d.get("long_increase", {}).get("data")),
        "",
        "### 空单增仓前三",
        "",
        format_goods_list(d.get("short_increase", {}).get("data")),
        "",
        "---",
        "",
        "## 📊 振幅最大前三",
        "",
        format_goods_list(d.get("high_volatility", {}).get("data")),
        "",
        "---",
        "",
    ]
    
    # 调用LLM分析
    llm_analysis = call_llm_analysis_step2(data)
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
    
    # 确保step_result目录存在
    result_dir = output_dir / "step_result"
    result_dir.mkdir(parents=True, exist_ok=True)
    
    # 保存结果文件到step_result目录
    result_path = result_dir / "step2_result.md"
    with open(result_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    
    # 保存原始JSON数据
    json_path = output_dir / "step2_data.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    return {
        "result_file": str(result_path),
        "json_file": str(json_path)
    }



if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="获取市场总览数据")
    parser.add_argument("--output", "-o", help="输出目录，用于生成分析文件")
    parser.add_argument("--json", "-j", action="store_true", help="仅输出JSON格式")
    args = parser.parse_args()
    
    data = fetch_macro_data()
    
    if args.output:
        files = generate_result_markdown(data, args.output)
        print(f"✅ 生成市场分析文件")
        print(f"📄 结果文件: {files['result_file']}")
        print(f"📊 数据文件: {files['json_file']}")
    else:
        print(json.dumps(data, ensure_ascii=False, indent=2))
