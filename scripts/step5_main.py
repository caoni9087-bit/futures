#!/usr/bin/env python3
"""
Step 5 Main: 具体品种分析主控脚本
功能:
1. 读取 Step 4 合并结果 (step4_merge_data.json) 或接受手动指定代码
2. 循环调用子步骤脚本进行分析
3. 汇总生成 Final Report
"""

import json
import os
import sys
import argparse
import subprocess
from pathlib import Path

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

def main():
    parser = argparse.ArgumentParser(description="Step 5 Main: Specific Contract Analysis")
    parser.add_argument("--dir", required=True, help="Review output directory (e.g. output/2026MMDD_review)")
    parser.add_argument("--codes", "--code", nargs="+", dest="codes", help="Specific contract codes to analyze (e.g. AU AG)")
    parser.add_argument("--steps", "--step", nargs="+", dest="steps", default=["5a", "5b", "5c", "5d", "5f", "5e"], help="Sub-steps to run (default: all)")
    args = parser.parse_args()
    
    output_dir = Path(args.dir)
    step5_dir = output_dir / "step5"
    step5_dir.mkdir(parents=True, exist_ok=True)
    
    targets = []
    
    # 1. Determine Targets
    if args.codes:
        # Manual codes
        print(f"🎯 Manual targets: {args.codes}", file=sys.stderr)
        for code in args.codes:
            # Try to guess name or use code
            targets.append({"good_code": code.upper(), "good_name": code.upper()}) 
    else:
        # Load from Step 4
        merge_file = output_dir / "step4_merge_data.json"
        if not merge_file.exists():
            print(f"❌ Error: {merge_file} not found. Use --codes to run specific contracts.", file=sys.stderr)
            return

        try:
            with open(merge_file, "r", encoding="utf-8") as f:
                data = json.load(f)
            priority = data.get("priority", {})
            targets = priority.get("high", []) + priority.get("medium", [])
            print(f"🚀 Loaded {len(targets)} targets from Step 4.", file=sys.stderr)
        except Exception as e:
            print(f"❌ Error loading JSON: {e}", file=sys.stderr)
            return

    # 2. Loop Analysis
    for i, item in enumerate(targets):
        code = item.get("good_code")
        name = item.get("good_name", code)
        
        if not code: continue
            
        print(f"\n[{i+1}/{len(targets)}] 🔍 Analyzing {name} ({code})...", file=sys.stderr)
        
        # Contract specific dir: output/review/step5/{CODE}
        contract_dir = step5_dir / code
        contract_dir.mkdir(exist_ok=True)
        
        base_args = ["--code", code, "--name", name, "--output", str(contract_dir), "--base-dir", str(output_dir)]
        
        # Helper to simplify calls
        def run(step_id, script_name, extra_args=[]):
            if step_id in args.steps:
                run_sub_step(script_name, base_args + extra_args)

        # 5a. News
        run("5a", "step5a_news.py")
        
        # 5b. Tech
        run("5b", "step5b_tech.py")
        
        # 5c. Option
        run("5c", "step5c_option.py")
        
        # 5d. Polymarket
        run("5d", "step5d_polymarket.py")
        
        # 5f. Chain Analysis
        run("5f", "step5f_chain.py")
        
        # 5e. Generate Report
        run("5e", "step5e_generate.py")

    print("\n✅ Step 5 Batch Analysis Complete.", file=sys.stderr)

if __name__ == "__main__":
    main()
