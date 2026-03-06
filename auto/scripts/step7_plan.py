#!/usr/bin/env python3
"""
Step 7: Trading Plan Generator
Synthesizes Step 5 Analysis and Step 6 Positions into a cohesive Trading Plan.

Input: 
- output/.../step5/{CODE}/analysis.json
- output/.../step6_positions.json

Output:
- output/.../step_result/step7_result.md
"""

import sys
import json
import argparse
from pathlib import Path
from datetime import datetime

# Add project root to path
SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

def load_json(path):
    if path.exists():
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return {}
    return {}

def main():
    parser = argparse.ArgumentParser(description="Step 7: Trading Plan")
    parser.add_argument("--dir", help="Review output directory", default="output/20260212_review")
    parser.add_argument("--code", help="Generate plan for specific code only")
    args = parser.parse_args()
    
    output_dir = PROJECT_ROOT / args.dir
    step_result_dir = output_dir / "step_result"
    step_result_dir.mkdir(parents=True, exist_ok=True)
    
    # 1. Load Positions (Step 6)
    positions = load_json(output_dir / "step6_positions.json")
    # Convert to dict for easy lookup
    pos_map = {p['code']: p for p in positions} if isinstance(positions, list) else {}
    
    # 2. Load Analyzed Contracts (Step 5)
    step5_dir = output_dir / "step5"
    analyzed_codes = []
    
    if args.code:
        # Single Code Mode
        code = args.code.upper()
        if (step5_dir / code / "analysis.json").exists():
            analyzed_codes.append(code)
    else:
        # Batch Mode
        if step5_dir.exists():
            for d in step5_dir.iterdir():
                if d.is_dir() and (d / "analysis.json").exists():
                    analyzed_codes.append(d.name)
                
    print(f"📋 Generating Plan for {len(analyzed_codes)} contracts...", file=sys.stderr)
    
    lines = [
        f"# Step 7: 交易计划 (Action Plan)",
        "",
        f"**日期**: {datetime.now().strftime('%Y-%m-%d')}",
        "",
        "---",
        ""
    ]
    
    for code in analyzed_codes:
        # Load Analysis
        analysis_path = step5_dir / code / "analysis.json"
        analysis = load_json(analysis_path)
        
        # Determine Status
        pos = None
        # Check if we have a position in this code (fuzzy match)
        # e.g. AU vs AU2604
        for p_code in pos_map:
            if code in p_code:
                pos = pos_map[p_code]
                break
                
        # Generate Section
        lines.append(f"## {code} ({(analysis.get('news', {}).get('name') or code)})")
        
        # 1. Position Status
        if pos:
            pnl = pos.get('profit_points', 0)
            status_icon = "🟢" if pnl > 0 else "🔴"
            lines.append(f"### 1. 持仓状态")
            lines.append(f"- **持有合约**: `{pos['code']}` ({pos['direction']})")
            lines.append(f"- **浮动盈亏**: {status_icon} {pnl:.2f} 点")
            
            if pnl < -100: # Threshold for stop loss warning
                lines.append(f"- **警示**: 🔴 亏损触及止损线，建议优先处理。")
        else:
            lines.append(f"### 1. 持仓状态")
            lines.append("- **无持仓**")

        # 2. Logic Summary (From Analysis)
        # We assume the analysis.json has some signal data, 
        # but the meaningful text is in the prompt/result. 
        # Here we just put a placeholder or basic stats.
        tech_score = analysis.get('tech', {}).get('score', 0)
        option_signal = analysis.get('option', {}).get('signal', 'N/A')
        
        lines.append(f"### 2. 信号摘要")
        lines.append(f"- **技术评分**: {tech_score}")
        lines.append(f"- **期权信号**: {option_signal}")
        lines.append(f"- **Polymarket**: (见 Step 5d)")

        # 3. Plan (Logic Based)
        lines.append(f"### 3. 明日计划")
        
        # Read the generated Step 5 Report for this code
        step5_report_path = step_result_dir / f"step5_{code}_result.md"
        if step5_report_path.exists():
            lines.append(f"已生成【{code}】的 Agent 深度分析报告。")
            lines.append("- **核心观点与操作建议**: 详见该品种终极报告 `step5_" + code + "_result.md` 的 [最终方向] 与 [交易计划] 章节。")
            
            # extract direction if possible
            try:
                with open(step5_report_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                    
                import re
                direction_match = re.search(r'## 3\. 最终方向\n\n\*\*(.*?)\*\*', content)
                if direction_match:
                    lines.append(f"- **Agent 判定方向**: **{direction_match.group(1)}**")
            except:
                pass
        else:
            lines.append("- _(未找到该品种的 Step 5 Agent 报告)_")
            
        lines.append("")
        lines.append("---")
        lines.append("")

    # Save
    if args.code:
        out_path = step_result_dir / f"step7_{args.code.upper()}_result.md"
    else:
        out_path = step_result_dir / "step7_result.md"
        
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
        
    print(f"✅ Trading Plan saved to {out_path}")

if __name__ == "__main__":
    main()
