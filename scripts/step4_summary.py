#!/usr/bin/env python3
"""
Step 4 Summary: 汇总生成
功能: 将所有单品种分析报告合并为一个总报告。
"""

import os
import argparse
from pathlib import Path
from datetime import datetime

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", required=True, help="Step 4 Directory or Review Dir")
    args = parser.parse_args()
    
    # Handle if passed review dir or step4 dir
    base_dir = Path(args.dir)
    if (base_dir / "step4").exists():
        step4_dir = base_dir / "step4"
    else:
        step4_dir = base_dir
        
    if not step4_dir.exists():
        print(f"❌ Step 4 directory not found: {step4_dir}")
        return

    # Collect reports
    reports = []
    for item in sorted(step4_dir.iterdir()):
        if item.is_dir():
            report_file = item / "report.md"
            if report_file.exists():
                with open(report_file, "r", encoding="utf-8") as f:
                    content = f.read()
                    reports.append(content)
            else:
                # Try to find prompt
                prompt_file = item / "prompt.md"
                if prompt_file.exists():
                    reports.append(f"# {item.name}: Report Pending\n\n[Prompt Available]({item.name}/prompt.md)")

    # Generate Summary
    summary_path = base_dir / "step_result" / "step4_summary.md"
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    
    lines = [
        "# Step 4: 具体品种深度分析汇总",
        "",
        f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
        f"**分析品种数**: {len(reports)}",
        "",
        "---",
        ""
    ]
    
    # Table of Contents
    lines.append("## 目录")
    for item in sorted(step4_dir.iterdir()):
        if item.is_dir():
             lines.append(f"- [{item.name}](#{item.name.lower()})")
    lines.append("")
    lines.append("---")
    lines.append("")
    
    # Content
    for report in reports:
        lines.append(report)
        lines.append("")
        lines.append("---")
        lines.append("")
        
    with open(summary_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
        
    print(f"✅ Summary generated: {summary_path}")

if __name__ == "__main__":
    main()
