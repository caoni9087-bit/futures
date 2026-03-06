#!/usr/bin/env python3
"""
Single Goods Review Orchestrator
Executes Step 0-3 (Macro/Sector) -> Step 5 (Analysis) -> Step 7 (Plan) -> Step 8 (Report)
for a specific contract code.

Usage:
    python scripts/run_single.py --code BU
"""

import argparse
import subprocess
import sys
import shutil
from pathlib import Path
from datetime import datetime

# Add project root to path
SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

def run_command(cmd, cwd=PROJECT_ROOT):
    """Run a shell command and return True if successful"""
    print(f"🚀 Running: {cmd}")
    try:
        result = subprocess.run(
            cmd, 
            shell=True, 
            cwd=cwd, 
            check=True,
            stdout=sys.stdout,
            stderr=sys.stderr
        )
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Error running command: {cmd}")
        return False

def main():
    parser = argparse.ArgumentParser(description="Run Single Goods Review Workflow")
    parser.add_argument("--code", required=True, help="Target contract code (e.g., BU, RB)")
    parser.add_argument("--output", default=None, help="Output directory (default: output/YYYYMMDD_review_CODE)")
    args = parser.parse_args()
    
    code = args.code.upper()
    if args.output:
        output_dir = Path(args.output)
    else:
        output_dir = Path(f"output/{datetime.now().strftime('%Y%m%d')}_review_{code}")
    
    print(f"🔥 Starting Single Goods Review for [{code}]...")
    print(f"📂 Output Directory: {output_dir}")
    
    # Ensure output directory exists
    output_dir.mkdir(parents=True, exist_ok=True)
    step_result_dir = output_dir / "step_result"
    step_result_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "data").mkdir(parents=True, exist_ok=True)
    
    # Step 0-3: Macro & Sector (Run only if results don't exist)
    print("\n--- Step 0-3: Checking Macro Environment ---")
    if not (step_result_dir / "step0_result.md").exists():
        if not run_command(f"{sys.executable} auto/scripts/step0_global.py -o {output_dir}"): return
    else:
        print("✅ Step 0 (Global) already exists.")
    
    if not (step_result_dir / "step1_result.md").exists():
        if not run_command(f"{sys.executable} auto/scripts/step1_polymarket.py -o {output_dir}"): return
    else:
        print("✅ Step 1 (Polymarket) already exists.")
        
    if not (step_result_dir / "step2_result.md").exists():
        if not run_command(f"{sys.executable} auto/scripts/step2_macro.py -o {output_dir}"): return
    else:
        print("✅ Step 2 (Macro) already exists.")
        
    # Step 3: Sector Analysis
    if not (step_result_dir / "step3_result.md").exists():
        print("\n--- Step 3: Sector Analysis ---")
        if not run_command(f"{sys.executable} auto/scripts/step3_sector.py --output {output_dir}"):
            print("⚠️ Step 3 Failed, but continuing...")
    else:
        print("✅ Step 3 (Sector) already exists.")

    # Step 4: Social Sentiment
    # Always run Social Sentiment to get fresh data (Twitter/Weibo is real-time)
    print("\n--- Step 4: Social Sentiment ---")
    if not run_command(f"{sys.executable} auto/scripts/step4_social.py --output {output_dir}"):
        print("⚠️ Step 4 Failed, but continuing...")

    # Step 4e: Wyckoff Analysis
    # Analyzes price action structure and generates charts
    print(f"\n--- Step 4e: Wyckoff Technical Analysis for {code} ---")
    if not run_command(f"{sys.executable} auto/scripts/step4e_wyckoff.py {code} --output {output_dir}"):
        print("⚠️ Step 4e Wyckoff Analysis Failed, but continuing...")
    
    # Step 5: Specific Analysis
    print(f"\n--- Step 5: Deep Analysis for {code} ---")
    
    # Run all Step 5 substeps via step5_main.py
    if not run_command(f"{sys.executable} auto/scripts/step5_main.py --dir {output_dir} --codes {code}"):
        print("❌ Step 5 Analysis Failed")
        return

    # Step 6: LLM Deep Analysis (Core Intelligence)
    print(f"\n--- Step 6: LLM Deep Analysis for {code} ---")
    if not run_command(f"{sys.executable} auto/scripts/step6_llm_analyst.py --dir {output_dir} --code {code}"):
        print("⚠️ Step 6 LLM Generation Failed (Check OpenAI Key?), continuing with partial data...")

    # Step 7: Dashboard (Single Code)
    print(f"\n--- Step 7: Dashboard Report for {code} ---")
    run_command(f"{sys.executable} auto/scripts/step7_dashboard.py --dir {output_dir} --code {code}")
    
    print(f"\n✅ Single Goods Review for [{code}] Complete!")
    print(f"👉 Report: {output_dir}/step_result/{code}_detailed_report.html")

if __name__ == "__main__":
    main()
