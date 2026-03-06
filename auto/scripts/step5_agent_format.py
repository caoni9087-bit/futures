#!/usr/bin/env python3
import json
import os
import argparse
from pathlib import Path

def format_report_for_dir(contract_dir):
    code = contract_dir.name
    
    # Load JSON files
    tech = {}
    if (contract_dir / "tech.json").exists():
        with open(contract_dir / "tech.json", "r", encoding="utf-8") as f:
            try: tech = json.load(f)
            except: pass
            
    option = {}
    if (contract_dir / "option.json").exists():
        with open(contract_dir / "option.json", "r", encoding="utf-8") as f:
            try: option = json.load(f)
            except: pass
            
    poly = {}
    if (contract_dir / "poly.json").exists():
        with open(contract_dir / "poly.json", "r", encoding="utf-8") as f:
            try: poly = json.load(f)
            except: pass
            
    chain = {}
    if (contract_dir / "chain.json").exists():
        with open(contract_dir / "chain.json", "r", encoding="utf-8") as f:
            try: chain = json.load(f)
            except: pass

    name = tech.get("name", option.get("name", code))
    
    lines = [
        f"# {name} ({code}) 深度分析",
        ""
    ]
    
    # 1. Tech
    lines.append("## 📈 技术面分析 (Tech)")
    if tech:
        lines.append(f"- **信号**: {tech.get('signal', 'N/A')} (得分: {tech.get('score', 0)})")
        lines.append(f"- **当前价**: {tech.get('price', 'N/A')}")
        patterns = tech.get("patterns", {})
        if patterns:
            if "trend" in patterns:
                lines.append(f"- **趋势**: {patterns['trend'].get('trend', 'N/A')}")
            if "rsi" in patterns:
                lines.append(f"- **RSI (超买超卖)**: {patterns['rsi'].get('signal', 'N/A')} ({patterns['rsi'].get('value', 0):.2f})")
            if "macd" in patterns:
                 lines.append(f"- **MACD**: {patterns['macd'].get('signal', 'N/A')}")
    else:
        lines.append("*暂无数据*")
    lines.append("")
    
    # 2. Option
    lines.append("## 🎲 期权面分析 (Option)")
    if option:
        lines.append(f"- **信号**: {option.get('signal', 'N/A')} (得分: {option.get('score', 0)})")
        lines.append(f"- **PCR (OI)**: {option.get('pcr_oi', 0):.2f}")
        lines.append(f"- **Avg IV**: {option.get('avg_iv', 0):.2f}%")
    else:
        lines.append("*暂无期权数据*")
    lines.append("")
    
    # 3. Polymarket
    lines.append("## 🔮 预测市场 (Polymarket)")
    if poly and poly.get("found_content"):
        lines.append(poly.get("raw_content", "*信号已记录但无法提取细节*").strip())
    else:
        lines.append("*暂无特定监控信号*")
    lines.append("")
    
    # 4. Chain (Correlation)
    lines.append("## 🔗 产业链共振 (Correlation)")
    if chain:
         corr_pairs = chain.get("high_corr_pairs", [])
         if corr_pairs:
             lines.append(f"- **高相关品种**: {', '.join(corr_pairs)}")
         else:
             lines.append("- 未发现显著的高相关品种")
    else:
        lines.append("*暂无相关性数据*")
    lines.append("")
    
    # Write to report.md
    report_file = contract_dir / "report.md"
    with open(report_file, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print(f"✅ Generated report for {code}: {report_file}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", required=True, help="Base Review Output Directory")
    args = parser.parse_args()
    
    base_dir = Path(args.dir)
    step5_dir = base_dir / "step5"
    
    if not step5_dir.exists():
        print(f"❌ Step 5 directory not found: {step5_dir}")
        return
        
    for item in sorted(step5_dir.iterdir()):
        if item.is_dir():
            format_report_for_dir(item)

if __name__ == "__main__":
    main()
