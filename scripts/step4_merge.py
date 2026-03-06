#!/usr/bin/env python3
"""
Step 4 Merge: 品种筛选合并 (Picks Merger)
合并 4a/4b/4c/4d/4e 的筛选结果，计算权重
逻辑更新:
- 高优先级 (>=3维度): 全部保留
- 中优先级 (2维度): 按IV或成交量排序，取前5个
- 低优先级 (1维度): 忽略
"""

import json
import os
import argparse
from datetime import datetime
from pathlib import Path

# 别名映射 (Option Name -> Tech Name/Code)
ALIAS_MAP = {
    "沪铜": "铜",
    "沪金": "黄金", 
    "沪银": "白银",
    "沪铝": "铝",
    "沪锌": "锌",
    "沪铅": "铅",
    "沪镍": "镍",
    "沪锡": "锡",
    "燃油": "燃料油",
    "塑料": "聚乙烯", # L
    "PVC": "聚氯乙烯", # V
    "PP": "聚丙烯",
    "EB": "苯乙烯",
    "EG": "乙二醇",
    "PG": "液化石油气", # LPG
    "LPG": "液化石油气",
    "SS": "不锈钢",
    "BU": "石油沥青", # 沥青
    "沥青": "石油沥青",
    "HC": "热轧卷板",
    "RB": "螺纹钢",
    "I": "铁矿石",
    "JM": "焦煤",
    "J": "焦炭",
    "ZC": "动力煤",
    "SF": "硅铁",
    "SM": "锰硅",
    "FG": "玻璃",
    "SA": "纯碱",
    "MA": "甲醇",
    "UR": "尿素",
    "SR": "白糖",
    "CF": "棉花",
    "TA": "PTA",
    "OI": "菜籽油", # 菜油
    "菜油": "菜籽油",
    "RM": "菜籽粕", # 菜粕
    "菜粕": "菜籽粕",
    "M": "豆粕",
    "Y": "豆油",
    "A": "豆一",
    "B": "豆二",
    "P": "棕榈油",
    "C": "玉米",
    "CS": "玉米淀粉", # 淀粉
    "淀粉": "玉米淀粉",
    "JD": "鸡蛋",
    "LH": "生猪",
    "AP": "苹果",
    "CJ": "红枣",
    "PK": "花生",
    "SI": "工业硅",
    "LC": "碳酸锂",
    "EC": "欧线" 
}

def normalize_name(name):
    """标准化名称"""
    return ALIAS_MAP.get(name, name)

def load_tech_data(output_dir):
    """
    加载Step 3b数据，构建:
    1. Code -> Info Map (包含Volume Ratio等)
    2. Name -> Code Map (用于Option数据映射)
    """
    tech_file = Path(output_dir) / "step4b_data.json"
    code_info = {}
    name_to_code = {}
    
    if tech_file.exists():
        try:
            with open(tech_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            items = data
            if isinstance(data, dict):
                items = data.get("picks", [])
            
            for item in items:
                code = item.get("code")
                name = item.get("name", code)
                vol_ratio = 0
                if "volume" in item and isinstance(item["volume"], dict):
                    vol_ratio = item["volume"].get("ratio", 0)
                
                if code:
                    code_info[code] = {
                        "name": name,
                        "vol_ratio": vol_ratio,
                        "trend": item.get("trend", {}).get("trend", ""),
                        "signal": item.get("signal", "")
                    }
                    name_to_code[normalize_name(name)] = code
                    name_to_code[name] = code # Keep original too
                    
        except Exception as e:
            print(f"Error loading step4b: {e}", file=__import__('sys').stderr)
            
    return code_info, name_to_code

def load_option_data(output_dir, name_to_code):
    """
    加载Step 3c数据，构建:
    Code -> IV Map
    """
    option_file = Path(output_dir) / "step4c_data.json"
    code_iv = {}
    
    if option_file.exists():
        try:
            with open(option_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            exchanges = data.get("exchanges", [])
            for exc in exchanges:
                products = exc.get("products", [])
                for prod in products:
                    name = prod.get("name")
                    iv = prod.get("avg_iv", 0)
                    
                    # Try to map name to code
                    norm_name = normalize_name(name)
                    code = name_to_code.get(norm_name)
                    
                    if code:
                        code_iv[code] = iv
                    
        except Exception as e:
             print(f"Error loading step4c: {e}", file=__import__('sys').stderr)
             
    return code_iv

def merge_picks(output_dir):
    """合并各维度筛选结果"""
    result = {
        "timestamp": datetime.now().isoformat(),
        "step": "4_merge",
        "title": "品种筛选合并",
        "dimension_picks": {},
        "merged_picks": [],
        "weights": {}
    }
    
    # 0. Load Helper Data
    tech_info, name_to_code = load_tech_data(output_dir)
    option_iv = load_option_data(output_dir, name_to_code)
    
    # 读取各步骤的筛选结果
    step_files = {
        "news": "step4a_data.json",
        "tech": "step4b_data.json", 
        "option": "step4c_data.json",
        "social": "step4d_data.json",
        "wyckoff": "step4e_data.json"
    }
    
    goods_dimensions = {}  # {good_code: {"dimensions": [...], "info": {...}}}
    
    for dimension, filename in step_files.items():
        filepath = Path(output_dir) / filename
        if filepath.exists():
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                picks = []
                
                # --- PARSER LOGIC ---
                if dimension == "wyckoff":
                    analyses = data.get("analyses", [])
                    for a in analyses:
                        if a.get("error"): continue
                        summary = a.get("data_summary", {})
                        if summary.get("events_count", 0) >= 3:
                            picks.append({
                                "good_code": a.get("code", ""),
                                "good_name": a.get("name", ""),
                                "phase": summary.get("current_phase", ""),
                            })
                            
                elif dimension == "tech":
                    items = data if isinstance(data, list) else data.get("picks", [])
                    for item in items:
                        picks.append({
                            "good_code": item.get("code", ""),
                            "good_name": item.get("name", item.get("code", "")),
                        })

                elif dimension == "option":
                    # Use signals as picks source
                    raw_signals = data.get("signals", [])
                    unique_products = set()
                    for s in raw_signals:
                        unique_products.add(s.get("product", ""))
                    
                    for name in unique_products:
                        norm_name = normalize_name(name)
                        code = name_to_code.get(norm_name, name) # Prefer Code
                        picks.append({
                            "good_code": code,
                            "good_name": name, 
                        })

                else:
                    # news, social
                    picks = data.get("picks", [])

                result["dimension_picks"][dimension] = picks
                
                # --- AGGREGATION LOGIC ---
                for pick in picks:
                    code = pick.get("good_code", "")
                    # 如果 Option 步骤只给了中文名且无法转化为 Code，则忽略 (无法合并)
                    # 除非我们建立临时 Code
                    if not code: continue
                        
                    # 标准化 Code如果可能 (Option raw name case)
                    if code in name_to_code: # means code is actually a name
                        code = name_to_code[code]
                        
                    # Init entry
                    if code not in goods_dimensions:
                        # 尝试获取Tech info
                        t_info = tech_info.get(code, {})
                        goods_dimensions[code] = {
                            "dimensions": [],
                            "info": {
                                "name": pick.get("good_name", t_info.get("name", code)),
                                "wyckoff_phase": "",
                            },
                             # 附加数据用于排序
                            "sort_data": {
                                "iv": option_iv.get(code, 0),
                                "vol_ratio": t_info.get("vol_ratio", 0)
                            }
                        }
                    
                    goods_dimensions[code]["dimensions"].append(dimension)
                    
                    # 特殊字段更新
                    if dimension == "wyckoff":
                        goods_dimensions[code]["info"]["wyckoff_phase"] = pick.get("phase", "")

            except Exception as e:
                result["dimension_picks"][dimension] = {"error": f"Parse error: {str(e)}"}
        else:
            result["dimension_picks"][dimension] = {"note": f"文件不存在: {filename}"}
    
    # 计算权重并构建列表
    high_priority = []
    medium_priority = []
    
    for code, data in goods_dimensions.items():
        dims = list(set(data["dimensions"])) # Unique dimensions
        weight = len(dims)
        info = data["info"]
        sort_data = data["sort_data"]
        
        item = {
            "good_code": code,
            "good_name": info.get("name", ""),
            "weight": weight,
            "stars": "⭐" * weight,
            "dimensions": dims,
            "wyckoff_phase": info.get("wyckoff_phase", ""),
            "iv": sort_data["iv"],
            "vol_ratio": sort_data["vol_ratio"]
        }
        
        if weight >= 3:
            high_priority.append(item)
        elif weight == 2:
            medium_priority.append(item)
        # Low priority (weight 1) ignored
        
    # --- Filter & Sort Logic ---
    
    # 1. High Priority: Sort by IV DESC, then Vol Ratio DESC. Keep Top 3.
    high_priority.sort(key=lambda x: (x["iv"], x["vol_ratio"]), reverse=True)
    high_priority = high_priority[:3]

    # 2. Medium Priority: Sort by IV DESC, then Vol Ratio DESC. Keep Top 5.
    medium_priority.sort(key=lambda x: (x["iv"], x["vol_ratio"]), reverse=True)
    medium_priority = medium_priority[:5]
    
    result["priority"] = {
        "high": high_priority,
        "medium": medium_priority,
        "low": [] # Ignored
    }
    
    return result


def generate_report(result, output_dir):
    """生成Markdown报告"""
    result_dir = Path(output_dir) / "step_result"
    result_dir.mkdir(parents=True, exist_ok=True)
    
    lines = [
        "# Step 4: 品种筛选合并报告",
        "",
        f"**日期**: {datetime.now().strftime('%Y-%m-%d')}",
        "",
        "---",
        "",
        "## 📊 数据来源",
        "",
    ]
    
    for dim, picks in result["dimension_picks"].items():
        if isinstance(picks, list):
            lines.append(f"- **{dim}**: {len(picks)}个品种")
        elif isinstance(picks, dict) and "note" in picks:
            lines.append(f"- **{dim}**: ⚠️ {picks['note']}")
        else:
            lines.append(f"- **{dim}**: ⚠️ Error")
    
    lines.extend([
        "",
        "---",
        "",
        "## ⭐ 高优先级品种 (≥3个维度命中)",
        "仅保留前3个 (按 Option IV 或 Vol Ratio 排序)。",
        "",
    ])
    
    high = result["priority"]["high"]
    if high:
        lines.append("| 品种 | 名称 | 权重 | IV | Vol比 | 命中维度 | 威科夫阶段 |")
        lines.append("|------|------|------|----|-------|----------|------------|")
        for p in high:
            dims = ", ".join(p["dimensions"])
            lines.append(f"| {p['good_code']} | {p['good_name']} | {p['stars']} | {p['iv']} | {p['vol_ratio']:.2f} | {dims} | {p.get('wyckoff_phase', '')} |")
    else:
        lines.append("*无*")
    
    lines.extend([
        "",
        "---",
        "",
        "## 🔸 中优先级品种 (2个维度命中)",
        "仅保留前5个 (按 Option IV 或 Daily Vol 排序)。",
        "",
    ])
    
    medium = result["priority"]["medium"]
    if medium:
        lines.append("| 品种 | 名称 | 权重 | IV | Vol比 | 命中维度 | 威科夫阶段 |")
        lines.append("|------|------|------|----|-------|----------|------------|")
        for p in medium:
            dims = ", ".join(p["dimensions"])
            lines.append(f"| {p['good_code']} | {p['good_name']} | {p['stars']} | {p['iv']} | {p['vol_ratio']:.2f} | {dims} | {p.get('wyckoff_phase', '')} |")
    else:
        lines.append("*无*")
    
    lines.extend([
        "",
        "---",
        "",
        "## 🔹 低优先级品种",
        "*(已忽略)*",
        "",
        "---",
        "",
        f"*生成时间: {datetime.now().isoformat()}*"
    ])
    
    report_path = result_dir / "step4_result.md"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    
    return report_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="合并品种筛选结果")
    parser.add_argument("--dir", default=".", help="筛选结果目录")
    args = parser.parse_args()
    
    data = merge_picks(args.dir)
    
    json_path = Path(args.dir) / "step4_merge_data.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    
    report_path = generate_report(data, args.dir)
    
    print(f"✅ 合并完成", file=__import__('sys').stderr)
    print(f"   高优先级: {len(data['priority']['high'])}个", file=__import__('sys').stderr)
    print(f"   中优先级: {len(data['priority']['medium'])}个 (Top 5)", file=__import__('sys').stderr)
    print(f"   低优先级: 忽略", file=__import__('sys').stderr)
    print(f"   数据文件: {json_path}", file=__import__('sys').stderr)
    print(f"   报告文件: {report_path}", file=__import__('sys').stderr)
