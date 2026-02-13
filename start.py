#!/usr/bin/env python3
"""
Interactive Start Script for Futures Analysis
Prompts the user for a commodity code and initiates the Single Goods Review workflow.
"""

import sys
import subprocess
from pathlib import Path

def main():
    print("🚀 Futures Analysis Interactive Mode")
    print("===================================")
    
    while True:
        try:
            code = input("\nEnter commodity code (e.g., BU, RB, EB) or 'q' to quit: ").strip().upper()
            
            if code == 'Q':
                print("Exiting...")
                sys.exit(0)
                
            if not code:
                print("⚠️ Please enter a valid code.")
                continue
                
            print(f"\n🔥 Starting analysis for {code}...")
            
            # Determine python executable
            # valid venv paths: venv, .venv, env
            venv_python = None
            for venv_name in ["venv", ".venv", "env"]:
                 venv_path = Path(venv_name) / "bin" / "python"
                 if venv_path.exists():
                     venv_python = venv_path
                     break
            
            # If we are already in a venv, sys.executable is the way
            if sys.prefix != sys.base_prefix:
                python_exe = sys.executable
            elif venv_python:
                # We are not in venv, but one exists, use it
                python_exe = str(venv_python)
                print(f"🐍 Using virtual environment: {python_exe}")
            else:
                # Fallback to current executable (system)
                python_exe = sys.executable
                print(f"⚠️ Warning: No virtual environment detected. Ensure dependencies are installed.")

            # Construct command: python scripts/run_single.py --code {code}
            script_path = Path("scripts/run_single.py")
            if not script_path.exists():
                print(f"❌ Error: {script_path} not found. Are you in the project root?")
                return

            cmd = [python_exe, str(script_path), "--code", code]
            
            try:
                subprocess.run(cmd, check=True)
                print(f"\n✅ Workflow for {code} completed successfully.")
            except subprocess.CalledProcessError:
                print(f"\n❌ Workflow for {code} failed.")
            except KeyboardInterrupt:
                print("\n⚠️ Operation cancelled by user.")
                
        except KeyboardInterrupt:
            print("\nExiting...")
            sys.exit(0)
        except Exception as e:
            print(f"\n❌ Unexpected error: {e}")

if __name__ == "__main__":
    main()
