#!/usr/bin/env python3
"""
Step 4 Main: 具体品种分析主控脚本
功能:
1. 读取 Step 3 合并结果 (step3_merge_data.json)
2. 筛选目标品种 (高+中优先级)
3. 循环调用子步骤脚本进行分析
4. 汇总生成 step4_summary.md
"""

import json
import os
import sys
import argparse
import subprocess
from pathlib import Path
from datetime import datetime

# Helper to run sub-scripts
def run_sub_step(script_name, args):
    """运行子步骤脚本"""
    cwd = os.getcwd()
    script_path = os.path.join(cwd, "scripts", script_name)
    
    if not os.path.exists(script_path):
        print(f"⚠️ Script not found: {script_name}", file=sys.stderr)
        return False
        
    cmd = [sys.executable, script_path] + args
    print(f"   ▶️ Running {script_name}...", file=sys.stderr)
    try:
        subprocess.run(cmd, check=True)
        return True
    except subprocess.CalledProcessError as e:
        print(f"   ❌ {script_name} failed: {e}", file=sys.stderr)
        return False

def main(output_dir):
    # 1. Load Step 3 Data
    merge_file = Path(output_dir) / "step3_merge_data.json"
    if not merge_file.exists():
        print(f"❌ Error: {merge_file} not found. Run Step 3 first.", file=sys.stderr)
        return

    try:
        with open(merge_file, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        print(f"❌ Error loading JSON: {e}", file=sys.stderr)
        return

    # 2. Extract Targets (High + Medium)
    priority = data.get("priority", {})
    high = priority.get("high", [])
    medium = priority.get("medium", [])
    
    # Combined target list
    targets = high + medium
    
    print(f"🚀 Step 4 Main: Analyze {len(targets)} contracts (High: {len(high)}, Medium: {len(medium)})", file=sys.stderr)
    
    step4_dir = Path(output_dir) / "step4"
    step4_dir.mkdir(parents=True, exist_ok=True)
    
    # 3. Loop Analysis
    for i, item in enumerate(targets):
        code = item.get("good_code")
        name = item.get("good_name", "")
        
        if not code:
            continue
            
        print(f"\n[{i+1}/{len(targets)}] 🔍 Analyzing {name} ({code})...", file=sys.stderr)
        
        # Contract specific dir
        contract_dir = step4_dir / code
        contract_dir.mkdir(exist_ok=True)
        
        # --- Sub Steps ---
        # 4a. News
        run_sub_step("step4a_news.py", ["--code", code, "--name", name, "--output", str(contract_dir), "--base-dir", str(output_dir)])
        
        # 4b. Tech
        run_sub_step("step4b_tech.py", ["--code", code, "--output", str(contract_dir), "--base-dir", str(output_dir)])
        
        # 4c. Option
        run_sub_step("step4c_option.py", ["--code", code, "--name", name, "--output", str(contract_dir), "--base-dir", str(output_dir)])
        
        # 4d. Polymarket
        run_sub_step("step4d_polymarket.py", ["--name", name, "--code", code, "--output", str(contract_dir), "--base-dir", str(output_dir)])
        
        # 4f. Chain Analysis
        run_sub_step("step4f_chain.py", ["--code", code, "--name", name, "--output", str(contract_dir), "--base-dir", str(output_dir)])
        
        # 4e. Generate Report
        run_sub_step("step4e_generate.py", ["--code", code, "--name", name, "--output", str(contract_dir), "--base-dir", str(output_dir)])

    # 4. Final Summary
    print("\n📝 Generating Step 4 Summary...", file=sys.stderr)
    run_sub_step("step4_summary.py", ["--dir", str(output_dir)])

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", default="output/20260210_review", help="Review output directory")
    args = parser.parse_args()
    
    main(args.dir)
