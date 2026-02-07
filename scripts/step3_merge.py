#!/usr/bin/env python3
"""
Step 3 Merge: 品种筛选合并 (Picks Merger)
合并3a/3b/3c/3d的筛选结果，计算权重
"""

import json
import os
import argparse
from datetime import datetime
from pathlib import Path

def merge_picks(output_dir):
    """合并各维度筛选结果"""
    result = {
        "timestamp": datetime.now().isoformat(),
        "step": "3_merge",
        "title": "品种筛选合并",
        "dimension_picks": {},
        "merged_picks": [],
        "weights": {}
    }
    
    # 读取各步骤的筛选结果
    step_files = {
        "news": "step3a_data.json",
        "tech": "step3b_data.json", 
        "option": "step3c_data.json",
        "social": "step3d_data.json"
    }
    
    goods_dimensions = {}  # {good_code: [dimension1, dimension2, ...]}
    
    for dimension, filename in step_files.items():
        filepath = Path(output_dir) / filename
        if filepath.exists():
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                picks = data.get("picks", [])
                result["dimension_picks"][dimension] = picks
                
                for pick in picks:
                    code = pick.get("good_code", "")
                    if code:
                        if code not in goods_dimensions:
                            goods_dimensions[code] = []
                        goods_dimensions[code].append(dimension)
                        
            except Exception as e:
                result["dimension_picks"][dimension] = {"error": str(e)}
        else:
            result["dimension_picks"][dimension] = {"note": f"文件不存在: {filename}"}
    
    # 计算权重
    for code, dimensions in goods_dimensions.items():
        weight = len(dimensions)
        stars = "⭐" * weight
        result["weights"][code] = {
            "dimensions": dimensions,
            "weight": weight,
            "stars": stars
        }
    
    # 按权重排序
    sorted_goods = sorted(
        result["weights"].items(),
        key=lambda x: x[1]["weight"],
        reverse=True
    )
    
    for code, info in sorted_goods:
        result["merged_picks"].append({
            "good_code": code,
            "weight": info["weight"],
            "stars": info["stars"],
            "dimensions": info["dimensions"]
        })
    
    # 分类输出
    result["priority"] = {
        "high": [p for p in result["merged_picks"] if p["weight"] >= 3],
        "medium": [p for p in result["merged_picks"] if p["weight"] == 2],
        "low": [p for p in result["merged_picks"] if p["weight"] == 1]
    }
    
    return result

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="合并品种筛选结果")
    parser.add_argument("--dir", default=".", help="筛选结果目录")
    args = parser.parse_args()
    
    data = merge_picks(args.dir)
    print(json.dumps(data, ensure_ascii=False, indent=2))
