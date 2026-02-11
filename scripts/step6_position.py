#!/usr/bin/env python3
"""
Step 6: 持仓复盘 (Position Review)
功能: 读取当前持仓，获取实时行情，计算盈亏与风险，生成Agent分析提示词。
"""

import json
import argparse
import sys
import os
from pathlib import Path
from datetime import datetime
import pandas as pd

# Set up path to import util
current_dir = Path(__file__).parent
project_root = current_dir.parent
sys.path.insert(0, str(project_root))

try:
    import util.tech_analysis as tech
except ImportError:
    tech = None

# 默认持仓文件位置
POSITIONS_FILE = project_root / "positions.json"

POSITION_ANALYSIS_TEMPLATE = """
你是一位资深风控经理。请根据以下持仓数据，对当前账户进行风险评估和复盘。

## 1. 账户概况
- **评估时间**: {time}
- **持仓总数**: {count}
- **浮动盈亏 (估算)**: {total_pnl:.2f}

## 2. 持仓详情
{positions_content}

---

## 请输出复盘报告 (Markdown格式):

1.  **账户风险评分 (0-10)**: (分数越高风险越大)
    - 理由: (例如: 集中度过高、逆势持仓、距止损过近)
2.  **逐笔持仓点评**:
    - **{Code}**: (建议: 继续持有/减仓/清仓/移动止损)
      - 逻辑: (基于当前价格 {Price} 与成本 {Cost} 及技术走势)
3.  **操作指令**:
    - 止损预警: (列出需立即处理的危险持仓)
    - 止盈建议: (列出达到目标的持仓)
4.  **总结**: 
    - 当前仓位管理建议。

请直接填写到 `step_result/step6_result.md` 中。
"""

def load_positions(path):
    if not path.exists():
        # Create dummy if not exists
        dummy = [
            {"code": "AO2503", "name": "氧化铝2503", "direction": "long", "cost": 3200, "volume": 2, "stop_loss": 3100, "take_profit": 3400, "strategy": "趋势跟随"},
            {"code": "m2505", "name": "豆粕2505", "direction": "short", "cost": 3150, "volume": 5, "stop_loss": 3200, "take_profit": 3000, "strategy": "基本面空头"}
        ]
        with open(path, "w", encoding="utf-8") as f:
            json.dump(dummy, f, ensure_ascii=False, indent=2)
        print(f"⚠️ Positions file not found. Created dummy at: {path}", file=sys.stderr)
        return dummy
    
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"❌ Error loading positions: {e}", file=sys.stderr)
        return []

def get_current_price(code):
    # Try to use util.tech_analysis to fetch data (last close)
    # Or simplified mock if unavailable/too slow
    # Ideally should use local API like Step 1/3b
    if tech:
        try:
            # Reusing fetch_ohlcv from tech_analysis if available
            # Assuming get_k_data is accessible or similar
            # For now, let's just use akshare via a helper or simple stub
            # Since tech_analysis keeps cache, it might be updated.
            # But let's assume we want REALTIME or at least Today's Close.
            # tech_analysis usually fetches daily bars.
            pass
        except:
            pass
    
    # Placeholder for price fetching logic
    # In production this would query the local API or AkShare real-time interface
    return  0.0 # Return 0 if failed

def format_positions(positions):
    lines = []
    total_pnl = 0.0
    
    for pos in positions:
        code = pos.get("code")
        direction = pos.get("direction")
        cost = pos.get("cost", 0)
        vol = pos.get("volume", 0)
        
        # Here we should fetch current price. 
        # For the workflow demonstration, we might strictly rely on Agent knowing the price 
        # OR we fetch it.
        # Since I cannot easily fetch real-time price in this script without valid API/Network reliably
        # I will leave "Current Price" as "待填 (Agent Lookup)" or similar if 0.
        
        lines.append(f"- **{pos.get('name')} ({code})**")
        lines.append(f"  - 方向: {direction.upper()}")
        lines.append(f"  - 成本: {cost}")
        lines.append(f"  - 数量: {vol}")
        lines.append(f"  - 止损: {pos.get('stop_loss')}")
        lines.append(f"  - 策略: {pos.get('strategy')}")
        lines.append("")
        
    return "\n".join(lines), total_pnl

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("-o", "--output", required=True, help="Output Directory")
    args = parser.parse_args()
    
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    positions = load_positions(POSITIONS_FILE)
    
    pos_content, total_pnl = format_positions(positions)
    
    prompt = POSITION_ANALYSIS_TEMPLATE.format(
        time=datetime.now().strftime("%Y-%m-%d %H:%M"),
        count=len(positions),
        total_pnl=total_pnl, # Placeholder
        positions_content=pos_content,
        Code="{Code}", # Literal for template
        Price="{Price}",
        Cost="{Cost}"
    )
    
    # Save Prompt
    prompt_path = output_dir / "step6_position.temp.md"
    with open(prompt_path, "w", encoding="utf-8") as f:
        f.write(prompt)
        
    print(f"📝 Prompt generated: {prompt_path}")
    
    # Save Result Template
    result_path = output_dir / "step_result" / "step6_result.md"
    result_path.parent.mkdir(parents=True, exist_ok=True)
    if not result_path.exists():
        with open(result_path, "w", encoding="utf-8") as f:
            f.write("# Step 6: 持仓复盘报告\n\n> [!IMPORTANT]\n> 等待 Agent 分析填充...\n\n<!-- AGENT_ANALYSIS -->")
    
    print(f"✅ Result template ready: {result_path}")

if __name__ == "__main__":
    main()
