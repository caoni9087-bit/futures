#!/usr/bin/env python3
"""
Step 4b: 技术面筛选 (Technical Screening)
使用util/tech_analysis.py进行多维度技术分析

数据流程:
1. /polls/good/list -> 获取所有主力合约号
2. /polls/detail/{code}/{main_no} -> 获取每个合约OHLCV数据
3. 计算技术指标 (MA, MACD, RSI, KDJ, BOLL, ATR)
4. 生成技术信号评分
"""

import sys
import json
import argparse
from pathlib import Path
from datetime import datetime

# 添加项目根目录到路径
SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

# 导入util模块
from auto.util.tech_analysis import (
    get_all_main_contracts,
    get_ohlcv_data,
    calculate_all_indicators,
    analyze_contract,
    analyze_all_contracts
)


def generate_markdown_report(results: list, output_dir: Path) -> Path:
    """生成Markdown分析报告"""
    
    md_lines = [
        "# Step 4b: 技术面筛选",
        "",
        f"**日期**: {datetime.now().strftime('%Y-%m-%d')}",
        f"**分析品种**: {len(results)}个",
        "",
        "---",
        "",
        "## 📊 技术信号排行",
        "",
        "| 排名 | 代码 | 品种 | 价格 | 得分 | 信号 | 关键信号 |",
        "|------|------|------|------|------|------|----------|",
    ]
    
    for i, r in enumerate(results[:20], 1):
        signals_str = ", ".join(r.get("signals", [])[:3]) or "-"
        name = r.get("name", "-")
        md_lines.append(
            f"| {i} | {r['code']} | {name} | {r['price']:.2f} | {r['score']:+d} | {r['signal']} | {signals_str} |"
        )
    
    md_lines.extend([
        "",
        "---",
        "",
        "## 🔴 强烈看多 (得分 ≥ 30)",
        ""
    ])
    
    bullish = [r for r in results if r.get("score", 0) >= 30]
    if bullish:
        for r in bullish:
            md_lines.append(f"- **{r['code']}** ({r.get('name', '')}) +{r['score']} - {', '.join(r.get('signals', []))}")
    else:
        md_lines.append("无")
    
    md_lines.extend([
        "",
        "## 🟢 看多 (得分 15-29)",
        ""
    ])
    
    mild_bullish = [r for r in results if 15 <= r.get("score", 0) < 30]
    if mild_bullish:
        for r in mild_bullish[:10]:
            md_lines.append(f"- **{r['code']}** ({r.get('name', '')}) +{r['score']} - {', '.join(r.get('signals', []))}")
    else:
        md_lines.append("无")
    
    md_lines.extend([
        "",
        "## 🔴 强烈看空 (得分 ≤ -30)",
        ""
    ])
    
    bearish = [r for r in results if r.get("score", 0) <= -30]
    if bearish:
        for r in bearish:
            md_lines.append(f"- **{r['code']}** ({r.get('name', '')}) {r['score']} - {', '.join(r.get('signals', []))}")
    else:
        md_lines.append("无")
    
    md_lines.extend([
        "",
        "## 🟠 看空 (得分 -15 to -29)",
        ""
    ])
    
    mild_bearish = [r for r in results if -30 < r.get("score", 0) <= -15]
    if mild_bearish:
        for r in mild_bearish[:10]:
            md_lines.append(f"- **{r['code']}** ({r.get('name', '')}) {r['score']} - {', '.join(r.get('signals', []))}")
    else:
        md_lines.append("无")
    
    md_lines.extend([
        "",
        "---",
        "",
        "## 📈 技术分析方法",
        "",
        "| 指标 | 多头信号 | 空头信号 | 分值 |",
        "|------|----------|----------|------|",
        "| 趋势 | MA5>MA10>MA20 | MA5<MA10<MA20 | ±30 |",
        "| MACD | 金叉 | 死叉 | ±20 |",
        "| RSI | <30 超卖 | >70 超买 | ±15 |",
        "| KDJ | 低位金叉 | 高位死叉 | ±20 |",
        "| 新高低 | 创20日新高 | 创20日新低 | ±15 |",
        "| 量能 | 放量上涨 | 放量下跌 | ±10 |",
        "",
        "---",
        "",
        f"*生成时间: {datetime.now().isoformat()}*",
        "*工具脚本: scripts/step4b_tech.py -> util/tech_analysis.py*"
    ])
    
    # 确保step_result目录存在
    result_dir = output_dir / "step_result"
    result_dir.mkdir(parents=True, exist_ok=True)
    
    # 保存结果文件到step_result目录
    result_file = result_dir / "step4b_result.md"
    with open(result_file, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines))
    
    return result_file


def main():
    parser = argparse.ArgumentParser(description="Step 4b: 技术面筛选")
    parser.add_argument("-o", "--output", required=True, help="输出目录")
    parser.add_argument("-d", "--days", type=int, default=20, help="分析天数 (默认20)")
    parser.add_argument("--json", action="store_true", help="输出JSON到stdout")
    
    args = parser.parse_args()
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print("🔍 Step 4b: 技术面筛选", file=sys.stderr)
    print("=" * 40, file=sys.stderr)
    
    # 获取主力合约并分析
    print("📊 获取主力合约列表...", file=sys.stderr)
    contracts = get_all_main_contracts()
    
    if not contracts:
        print("❌ 无法获取合约列表", file=sys.stderr)
        sys.exit(1)
    
    print(f"📈 分析 {len(contracts)} 个品种...", file=sys.stderr)
    results = analyze_all_contracts(contracts, args.days)
    
    # 保存JSON数据
    data_file = output_dir / "step4b_data.json"
    with open(data_file, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"📊 数据文件: {data_file}", file=sys.stderr)
    
    # 生成Markdown报告
    result_file = generate_markdown_report(results, output_dir)
    print(f"📄 结果文件: {result_file}", file=sys.stderr)
    
    # 输出JSON到stdout
    if args.json:
        print(json.dumps(results, indent=2, ensure_ascii=False))
    
    # 统计
    bullish = len([r for r in results if r.get("score", 0) >= 30])
    bearish = len([r for r in results if r.get("score", 0) <= -30])
    print(f"\n✅ 技术分析完成", file=sys.stderr)
    print(f"   强烈看多: {bullish}个", file=sys.stderr)
    print(f"   强烈看空: {bearish}个", file=sys.stderr)
    print(f"   总计分析: {len(results)}个品种", file=sys.stderr)


if __name__ == "__main__":
    main()
