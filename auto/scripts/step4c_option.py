#!/usr/bin/env python3
"""
Step 4c: 期权数据筛选 (Options Screening)
使用 util/optionchain.py 和 util/options_api_config.py 获取期权数据

数据来源: 东方财富期权API
- 上期所 (SHFE): 铜、铝、锌、铅、镍、锡、黄金、白银、橡胶等
- 大商所 (DCE): 豆粕、豆油、棕榈油、玉米、铁矿石、生猪等
- 郑商所 (CZCE): 白糖、棉花、PTA、甲醇、玻璃、纯碱等
- 上期能源 (INE): 原油
- 广期所 (GFEX): 工业硅、碳酸锂、多晶硅
"""

import sys
import json
import argparse
import requests
import pandas as pd
import time
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

# 添加项目根目录到路径
SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# 导入util模块
from auto.util.options_api_config import OPTIONS_API_CONFIG, get_api_config

TIMEOUT = 10


def fetch_option_chain(base_url: str, variety: int, max_pages: int = 5) -> pd.DataFrame:
    """
    获取指定品种的期权链数据
    
    Args:
        base_url: API基础URL
        variety: 品种代码
        max_pages: 最大页数
    
    Returns:
        DataFrame with option chain data
    """
    all_data = []
    page_index = 0
    
    while page_index < max_pages:
        params = {
            "field": "dm,p,ccl,vol,xqj,yhbdl,delta,gamma,vega,theta",
            "orderBy": "dm",
            "sort": "asc",
            "pageSize": 100,
            "pageIndex": page_index,
            "variety": variety
        }
        
        try:
            resp = requests.get(base_url, params=params, timeout=TIMEOUT)
            if resp.status_code != 200:
                break
            
            data_list = resp.json().get('list', [])
            if not data_list:
                break
            
            all_data.extend(data_list)
            
            if len(data_list) < 100:
                break
            page_index += 1
            time.sleep(0.1)  # 限速
            
        except Exception as e:
            print(f"  获取失败: {e}", file=sys.stderr)
            break
    
    if not all_data:
        return pd.DataFrame()
    
    df = pd.DataFrame(all_data)
    
    # 重命名列
    col_map = {
        "dm": "code",
        "p": "price",
        "ccl": "open_interest",
        "vol": "volume",
        "xqj": "strike",
        "yhbdl": "iv",
        "delta": "delta",
        "gamma": "gamma",
        "vega": "vega",
        "theta": "theta"
    }
    df = df.rename(columns={k: v for k, v in col_map.items() if k in df.columns})
    
    # 数值转换
    numeric_cols = ["price", "strike", "open_interest", "volume", "iv", "delta"]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
    
    # IV转为百分比 (东方财富返回小数，需要乘以100)
    if 'iv' in df.columns:
        df['iv'] = df['iv'] * 100
    
    # 区分Call/Put
    if 'code' in df.columns:
        df['type'] = df['code'].apply(lambda x: 'Call' if 'C' in str(x).upper() else 'Put')
    
    return df


def analyze_all_options() -> Dict:
    """获取并分析所有期权品种"""
    result = {
        "timestamp": datetime.now().isoformat(),
        "step": "4c_option",
        "title": "期权数据筛选",
        "exchanges": [],
        "high_iv_products": [],
        "low_iv_products": [],
        "high_pcr_products": [],
        "signals": [],
        "summary": {}
    }
    
    total_products = 0
    total_options = 0
    
    for api_code, config in OPTIONS_API_CONFIG.items():
        exchange = config['exchange']
        base_url = config['base_url']
        products = config['products']
        
        print(f"📊 {exchange}...", file=sys.stderr)
        
        exchange_data = {
            "name": exchange,
            "products": []
        }
        
        for product_name, variety in products.items():
            print(f"  获取 {product_name}...", file=sys.stderr)
            
            df = fetch_option_chain(base_url, variety, max_pages=3)
            
            if df.empty:
                continue
            
            total_products += 1
            total_options += len(df)
            
            # 计算统计数据
            calls = df[df['type'] == 'Call'] if 'type' in df.columns else df
            puts = df[df['type'] == 'Put'] if 'type' in df.columns else df
            
            call_oi = calls['open_interest'].sum() if 'open_interest' in calls.columns else 0
            put_oi = puts['open_interest'].sum() if 'open_interest' in puts.columns else 0
            pcr = put_oi / call_oi if call_oi > 0 else 0
            
            avg_iv = df['iv'].mean() if 'iv' in df.columns else 0
            max_iv = df['iv'].max() if 'iv' in df.columns else 0
            
            product_info = {
                "name": product_name,
                "option_count": len(df),
                "call_oi": int(call_oi),
                "put_oi": int(put_oi),
                "pcr": round(pcr, 3),
                "avg_iv": round(avg_iv, 2) if pd.notna(avg_iv) else 0,
                "max_iv": round(max_iv, 2) if pd.notna(max_iv) else 0,
            }
            
            exchange_data["products"].append(product_info)
            
            # 信号检测
            if avg_iv > 50:
                result["high_iv_products"].append({
                    "name": product_name,
                    "exchange": exchange,
                    "avg_iv": round(avg_iv, 2),
                    "signal": "高波动-卖权优势"
                })
                result["signals"].append({
                    "product": product_name,
                    "signal": "高IV",
                    "value": round(avg_iv, 2),
                    "direction": "卖权策略"
                })
            
            if 0 < avg_iv < 20:
                result["low_iv_products"].append({
                    "name": product_name,
                    "exchange": exchange,
                    "avg_iv": round(avg_iv, 2),
                    "signal": "低波动-买权优势"
                })
                result["signals"].append({
                    "product": product_name,
                    "signal": "低IV",
                    "value": round(avg_iv, 2),
                    "direction": "买权策略"
                })
            
            if pcr > 1.5:
                result["high_pcr_products"].append({
                    "name": product_name,
                    "exchange": exchange,
                    "pcr": round(pcr, 3),
                    "signal": "极度看空-可能反弹"
                })
                result["signals"].append({
                    "product": product_name,
                    "signal": "高PCR",
                    "value": round(pcr, 3),
                    "direction": "可能见底"
                })
            elif pcr < 0.5 and pcr > 0:
                result["signals"].append({
                    "product": product_name,
                    "signal": "低PCR",
                    "value": round(pcr, 3),
                    "direction": "注意回调"
                })
            
            time.sleep(0.05)  # 避免请求过快
        
        result["exchanges"].append(exchange_data)
    
    result["summary"] = {
        "total_products": total_products,
        "total_options": total_options,
        "high_iv_count": len(result["high_iv_products"]),
        "low_iv_count": len(result["low_iv_products"]),
        "high_pcr_count": len(result["high_pcr_products"]),
        "signal_count": len(result["signals"])
    }
    
    return result


def generate_markdown_report(data: Dict, output_dir: Path) -> Path:
    """生成Markdown报告"""
    summary = data.get("summary", {})
    
    lines = [
        "# Step 4c: 期权数据筛选",
        "",
        f"**日期**: {datetime.now().strftime('%Y-%m-%d')}",
        f"**数据来源**: 东方财富期权API",
        "",
        "---",
        "",
        "## 📊 数据概览",
        "",
        f"- **分析品种**: {summary.get('total_products', 0)}个",
        f"- **期权合约**: {summary.get('total_options', 0):,}张",
        f"- **信号数量**: {summary.get('signal_count', 0)}个",
        "",
        "---",
        "",
        "## ⚡ 期权信号汇总",
        "",
    ]
    
    signals = data.get("signals", [])
    if signals:
        lines.extend([
            "| 品种 | 信号 | 数值 | 策略方向 |",
            "|------|------|------|----------|",
        ])
        for s in signals[:20]:
            lines.append(f"| {s.get('product', '')} | {s.get('signal', '')} | {s.get('value', '')} | {s.get('direction', '')} |")
    else:
        lines.append("无明显期权信号")
    
    # 高IV品种
    lines.extend([
        "",
        "---",
        "",
        "## 🔥 高波动品种 (IV > 50%)",
        "",
    ])
    high_iv = data.get("high_iv_products", [])
    if high_iv:
        lines.extend([
            "| 品种 | 交易所 | 平均IV | 信号 |",
            "|------|--------|--------|------|",
        ])
        for item in high_iv[:10]:
            lines.append(f"| {item.get('name', '')} | {item.get('exchange', '')} | {item.get('avg_iv', 0):.2f}% | {item.get('signal', '')} |")
    else:
        lines.append("无")
    
    # 低IV品种
    lines.extend([
        "",
        "## ❄️ 低波动品种 (IV < 20%)",
        "",
    ])
    low_iv = data.get("low_iv_products", [])
    if low_iv:
        lines.extend([
            "| 品种 | 交易所 | 平均IV | 信号 |",
            "|------|--------|--------|------|",
        ])
        for item in low_iv[:10]:
            lines.append(f"| {item.get('name', '')} | {item.get('exchange', '')} | {item.get('avg_iv', 0):.2f}% | {item.get('signal', '')} |")
    else:
        lines.append("无")
    
    # 高PCR品种
    lines.extend([
        "",
        "## ⚠️ PCR极端值 (> 1.5)",
        "",
    ])
    high_pcr = data.get("high_pcr_products", [])
    if high_pcr:
        lines.extend([
            "| 品种 | 交易所 | PCR | 信号 |",
            "|------|--------|-----|------|",
        ])
        for item in high_pcr:
            lines.append(f"| {item.get('name', '')} | {item.get('exchange', '')} | {item.get('pcr', 0):.3f} | {item.get('signal', '')} |")
    else:
        lines.append("无")
    
    # 各交易所明细
    lines.extend([
        "",
        "---",
        "",
        "## 📈 各交易所期权品种",
        "",
    ])
    for exchange in data.get("exchanges", []):
        lines.append(f"### {exchange.get('name', '')}")
        lines.append("")
        products = exchange.get("products", [])
        if products:
            lines.extend([
                "| 品种 | 期权数 | Call持仓 | Put持仓 | PCR | 平均IV |",
                "|------|--------|----------|---------|-----|--------|",
            ])
            for p in products:
                lines.append(
                    f"| {p.get('name', '')} | {p.get('option_count', 0)} | "
                    f"{p.get('call_oi', 0):,} | {p.get('put_oi', 0):,} | "
                    f"{p.get('pcr', 0):.3f} | {p.get('avg_iv', 0):.2f}% |"
                )
        lines.append("")
    
    # 分析指南
    lines.extend([
        "---",
        "",
        "## 📖 期权分析指南",
        "",
        "| 指标 | 条件 | 含义 | 策略建议 |",
        "|------|------|------|----------|",
        "| IV | > 50% | 高波动 | 卖权策略优势 |",
        "| IV | < 20% | 低波动 | 买权性价比高 |",
        "| PCR | > 1.5 | 极度看空 | 可能反弹 |",
        "| PCR | < 0.5 | 极度看多 | 注意回调 |",
        "",
        "---",
        "",
        f"*生成时间: {datetime.now().isoformat()}*",
        "*数据来源: 东方财富期权API*",
        "*工具脚本: scripts/step4c_option.py -> util/optionchain.py*"
    ])
    
    # 确保step_result目录存在
    result_dir = output_dir / "step_result"
    result_dir.mkdir(parents=True, exist_ok=True)
    
    # 保存结果文件到step_result目录
    result_file = result_dir / "step4c_result.md"
    with open(result_file, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    
    return result_file


def main():
    parser = argparse.ArgumentParser(description="Step 4c: 期权数据筛选")
    parser.add_argument("-o", "--output", required=True, help="输出目录")
    parser.add_argument("--json", action="store_true", help="输出JSON到stdout")
    
    args = parser.parse_args()
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print("📊 Step 4c: 期权数据筛选", file=sys.stderr)
    print("=" * 40, file=sys.stderr)
    print("数据来源: 东方财富期权API", file=sys.stderr)
    print("", file=sys.stderr)
    
    # 分析所有期权
    result = analyze_all_options()
    
    # 保存JSON
    json_file = output_dir / "step4c_data.json"
    with open(json_file, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False)
    print(f"\n📊 数据文件: {json_file}", file=sys.stderr)
    
    # 生成报告
    result_file = generate_markdown_report(result, output_dir)
    print(f"📄 结果文件: {result_file}", file=sys.stderr)
    
    # 输出JSON
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    
    # 统计
    summary = result.get("summary", {})
    print(f"\n✅ 期权分析完成", file=sys.stderr)
    print(f"   分析品种: {summary.get('total_products', 0)}个", file=sys.stderr)
    print(f"   期权合约: {summary.get('total_options', 0):,}张", file=sys.stderr)
    print(f"   信号数量: {summary.get('signal_count', 0)}个", file=sys.stderr)


if __name__ == "__main__":
    main()
