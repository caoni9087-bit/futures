#!/usr/bin/env python3
"""
Start Script for Futures Analysis
Accepts a commodity code as argument, runs the analysis workflow,
and uploads the resulting report to the remote server.
"""

import sys
import argparse
import subprocess
from pathlib import Path
from datetime import datetime

# Add project root to path
PROJECT_ROOT = Path(__file__).parent
sys.path.insert(0, str(PROJECT_ROOT.parent))

from auto.util.scp_upload import upload_report


def main():
    parser = argparse.ArgumentParser(description="Futures Analysis Start Script")
    parser.add_argument("code", help="Commodity code (e.g., BU, RB, EB)")
    parser.add_argument("--no-upload", action="store_true", help="Skip upload to remote server")
    args = parser.parse_args()
    
    code = args.code.upper()
    print(f"🚀 Starting analysis for {code}...")
    
    # Determine python executable
    venv_python = None
    for venv_name in ["venv", ".venv", "env"]:
         venv_path = Path(venv_name) / "bin" / "python"
         if venv_path.exists():
             venv_python = venv_path
             break
    
    if sys.prefix != sys.base_prefix:
        python_exe = sys.executable
    elif venv_python:
        python_exe = str(venv_python)
        print(f"🐍 Using virtual environment: {python_exe}")
    else:
        python_exe = sys.executable
        print(f"⚠️ Warning: No virtual environment detected.")

    # Construct command
    script_path = PROJECT_ROOT / "scripts" / "run_single.py"
    if not script_path.exists():
        print(f"❌ Error: {script_path} not found.")
        return

    # Calculate expected output directory (matches run_single.py default)
    output_dir = PROJECT_ROOT.parent / f"output/{datetime.now().strftime('%Y%m%d')}_review_{code}"

    cmd = [python_exe, str(script_path), "--code", code]
    
    try:
        subprocess.run(cmd, check=True)
        print(f"\n✅ Workflow for {code} completed successfully.")
        
        # Upload report to remote server
        if not args.no_upload:
            report_path = output_dir / "step_result" / f"{code}_detailed_report.html"
            if report_path.exists():
                upload_report(str(report_path), code)
            else:
                print(f"⚠️ Report not found at {report_path}, skipping upload.")
                
    except subprocess.CalledProcessError:
        print(f"\n❌ Workflow for {code} failed.")
    except KeyboardInterrupt:
        print("\n⚠️ Operation cancelled by user.")
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")

if __name__ == "__main__":
    main()
