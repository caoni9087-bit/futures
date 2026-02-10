#!/usr/bin/env python3
"""
Step 4b: 专项技术分析
功能: 从 Step 3b 的技术分析数据中，提取特定品种的详细指标。
"""

import json
import argparse
import sys
from pathlib import Path
from datetime import datetime

def load_tech_data(base_dir):
    """加载Step 3b数据"""
    tech_file = Path(base_dir) / "step3b_data.json"
    if not tech_file.exists():
        return []
        
    try:
        with open(tech_file, "r", encoding="utf-8") as f:
            data = json.load(f)
            # Handle list or dict format
            if isinstance(data, list):
                return data
            return data.get("picks", [])
    except Exception as e:
        print(f"❌ Error loading tech data: {e}", file=sys.stderr)
        return []

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--code", required=True, help="Contract Code")
    parser.add_argument("--output", required=True, help="Output Directory")
    parser.add_argument("--base-dir", required=True, help="Base Review Output Directory")
    args = parser.parse_args()
    
    # 1. Load All Tech Data
    all_tech = load_tech_data(args.base_dir)
    
    # 2. Find Specific Contract
    target_data = {}
    for item in all_tech:
        if item.get("code") == args.code:
            target_data = item
            break
            
    # 3. Save
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Add timestamp
    target_data["timestamp"] = datetime.now().isoformat()
    target_data["step"] = "4b_tech"
    
    json_path = output_dir / "tech.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(target_data, f, ensure_ascii=False, indent=2)

    if target_data:
        print(f"   ✅ Tech data extracted for {args.code}", file=sys.stderr)
    else:
        print(f"   ⚠️ Tech data NOT FOUND for {args.code}", file=sys.stderr)

if __name__ == "__main__":
    main()
