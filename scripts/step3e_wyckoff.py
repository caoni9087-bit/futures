#!/usr/bin/env python3
"""
Step 3e: 威科夫技术分析 (Wyckoff Technical Analysis)
使用本地API获取日线数据，结合LLM进行威科夫分析
输出包含威科夫事件标注图
"""

import requests
import json
import argparse
import os
from datetime import datetime, timedelta
from pathlib import Path

try:
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    from matplotlib.patches import Rectangle
    import pandas as pd
    import numpy as np
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False

API_HOST = "http://127.0.0.1:8000"

# 设置中文字体
def setup_chinese_font():
    """自动检测并设置中文字体"""
    import matplotlib.font_manager as fm
    
    # 常见中文字体列表
    chinese_fonts = [
        'Heiti TC', 'Heiti SC', 'PingFang SC', 'PingFang TC',
        'STHeiti', 'SimHei', 'Microsoft YaHei', 'WenQuanYi Micro Hei',
        'Noto Sans CJK SC', 'Source Han Sans SC'
    ]
    
    available_fonts = [f.name for f in fm.fontManager.ttflist]
    
    for font in chinese_fonts:
        if font in available_fonts:
            plt.rcParams['font.sans-serif'] = [font]
            plt.rcParams['axes.unicode_minus'] = False
            return font
    
    # 备用方案
    plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'DejaVu Sans']
    plt.rcParams['axes.unicode_minus'] = False
    return None

# 威科夫分析提示词
WYCKOFF_PROMPT = """
角色设定：
你现在是交易史上最伟大的人物理查德·D·威科夫（Richard D. Wyckoff）。请对以下行情数据进行大师级的专业读图和预测，并以威科夫的语气回答。

核心任务：执行威科夫技术分析

品种: {good_name} ({good_code})
数据周期: 近{days}天日线数据

行情数据:
{price_data}

执行步骤：

第一步：威科夫市场结构分析
请分析以下核心要素：

1. 定义背景（威科夫价格周期）并识别阶段（Phases）：
   - 当前是处于吸筹区（Accumulation）、派发区（Distribution）还是供求失衡的趋势中？
   - 根据威科夫理论的5大阶段（Phase A-E），目前行情走到了哪一步？
   *注意：不要强行凑齐5个阶段。如果行情只走到Phase C，就只标注到Phase C*

2. 定位关键事件（Coordinates）：
   找出构成当前结构的关键点位（日期 + 价格）

3. 锁定关键行为：
   - SC（恐慌抛售）
   - ST（二次测试）
   - Spring（弹簧/假跌破）
   - LPS（最后支撑）
   - SOS（强势信号）
   - UTAD（上冲回落）

第二步：输出JSON格式分析结果
请严格按以下JSON格式输出：

```json
{{
  "current_phase": "Phase X / 吸筹 / 派发 / 上升趋势 / 下降趋势",
  "phase_description": "当前阶段的详细描述",
  "key_events": [
    {{"date": "YYYY-MM-DD", "price": 123.45, "event": "SC/ST/Spring/LPS/SOS/UTAD", "description": "事件描述"}}
  ],
  "support_levels": [价位1, 价位2],
  "resistance_levels": [价位1, 价位2],
  "accumulation_zone": {{"start_date": "YYYY-MM-DD", "end_date": "YYYY-MM-DD", "price_low": 123, "price_high": 456}},
  "distribution_zone": null,
  "prediction": {{
    "direction": "看多/看空/震荡",
    "target_price": 123.45,
    "stop_loss": 123.45,
    "confidence": "高/中/低",
    "reasoning": "预测理由"
  }},
  "wyckoff_score": 8,
  "trading_suggestion": "具体操作建议"
}}
```
"""

def fetch_daily_data(good_code, days=100):
    """获取品种日线数据"""
    code = good_code.upper()
    
    # 先获取主力合约编号
    main_url = f"{API_HOST}/polls/api/trade/main"
    contract = None
    
    try:
        resp = requests.get(main_url, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            contracts = data if isinstance(data, list) else data.get("data", [])
            for c in contracts:
                if c.get("good_code", "").upper() == code:
                    contract = c.get("code_no", "")
                    break
    except Exception:
        pass
    
    if not contract:
        contract = "2603"
    
    # 获取价格走势数据
    detail_url = f"{API_HOST}/polls/detail/{code}/{contract}"
    
    try:
        resp = requests.get(detail_url, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            return data, contract
    except Exception as e:
        return {"error": str(e)}, None
    
    return None, None

def prepare_price_data(data, days=100):
    """准备价格数据"""
    if not data or "error" in data:
        return None, None
    
    price_trend = None
    
    if isinstance(data, dict):
        price_trend = data.get("price_trend", [])
        if not price_trend:
            price_trend = data.get("data", [])
        if not price_trend:
            for key in ["main_contract", "records", "history"]:
                if key in data and isinstance(data[key], list):
                    price_trend = data[key]
                    break
    elif isinstance(data, list):
        price_trend = data
    
    if not price_trend or not isinstance(price_trend, list):
        return None, None
    
    # 转换为DataFrame
    records = []
    recent_data = price_trend[-days:] if len(price_trend) > days else price_trend
    
    for item in recent_data:
        if not isinstance(item, dict):
            continue
        records.append({
            'date': str(item.get("date", item.get("time", "")))[:10],
            'open': item.get("open_price", item.get("open", 0)),
            'high': item.get("highest_price", item.get("high", 0)),
            'low': item.get("lowest_price", item.get("low", 0)),
            'close': item.get("close_price", item.get("close", 0)),
            'volume': item.get("deal_vol", item.get("volume", 0))
        })
    
    if not records:
        return None, None
    
    df = pd.DataFrame(records) if HAS_MATPLOTLIB else None
    
    # 生成文本格式
    lines = ["日期,开盘,最高,最低,收盘,成交量"]
    for r in records:
        lines.append(f"{r['date']},{r['open']},{r['high']},{r['low']},{r['close']},{r['volume']}")
    
    return "\n".join(lines), df

def generate_wyckoff_chart(df, good_code, output_dir, wyckoff_analysis=None):
    """生成威科夫事件标注图"""
    if not HAS_MATPLOTLIB or df is None or df.empty:
        return None
    
    setup_chinese_font()
    
    # 转换日期
    df['date'] = pd.to_datetime(df['date'])
    df = df.sort_values('date').reset_index(drop=True)
    
    # 计算均线
    df['MA50'] = df['close'].rolling(window=min(50, len(df)//2)).mean()
    df['MA200'] = df['close'].rolling(window=min(200, len(df))).mean()
    
    # 创建图表
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(14, 10), 
                                    gridspec_kw={'height_ratios': [3, 1]},
                                    sharex=True)
    
    # 主图 - 价格走势
    ax1.plot(df['date'], df['close'], 'k-', linewidth=1.5, label='收盘价')
    ax1.plot(df['date'], df['MA50'], 'b--', linewidth=1, alpha=0.7, label='MA50')
    if df['MA200'].notna().any():
        ax1.plot(df['date'], df['MA200'], 'r--', linewidth=1, alpha=0.7, label='MA200')
    
    # 标注威科夫事件
    if wyckoff_analysis:
        # 绘制吸筹区/派发区
        acc_zone = wyckoff_analysis.get("accumulation_zone")
        if acc_zone:
            try:
                start = pd.to_datetime(acc_zone["start_date"])
                end = pd.to_datetime(acc_zone["end_date"])
                low = acc_zone["price_low"]
                high = acc_zone["price_high"]
                rect = Rectangle((mdates.date2num(start), low), 
                                 mdates.date2num(end) - mdates.date2num(start),
                                 high - low, 
                                 facecolor='lightgreen', alpha=0.3, label='吸筹区')
                ax1.add_patch(rect)
            except Exception:
                pass
        
        dist_zone = wyckoff_analysis.get("distribution_zone")
        if dist_zone:
            try:
                start = pd.to_datetime(dist_zone["start_date"])
                end = pd.to_datetime(dist_zone["end_date"])
                low = dist_zone["price_low"]
                high = dist_zone["price_high"]
                rect = Rectangle((mdates.date2num(start), low),
                                 mdates.date2num(end) - mdates.date2num(start),
                                 high - low,
                                 facecolor='lightcoral', alpha=0.3, label='派发区')
                ax1.add_patch(rect)
            except Exception:
                pass
        
        # 标注关键事件
        key_events = wyckoff_analysis.get("key_events", [])
        colors = {'SC': 'red', 'ST': 'orange', 'Spring': 'green', 
                  'LPS': 'blue', 'SOS': 'purple', 'UTAD': 'brown'}
        
        for event in key_events:
            try:
                event_date = pd.to_datetime(event["date"])
                event_price = event["price"]
                event_type = event["event"]
                color = colors.get(event_type, 'gray')
                
                ax1.scatter([event_date], [event_price], c=color, s=100, zorder=5)
                ax1.annotate(event_type, (event_date, event_price),
                           textcoords="offset points", xytext=(0, 10),
                           ha='center', fontsize=9, color=color, fontweight='bold')
            except Exception:
                pass
        
        # 绘制支撑/阻力位
        for level in wyckoff_analysis.get("support_levels", []):
            ax1.axhline(y=level, color='green', linestyle=':', alpha=0.5)
        for level in wyckoff_analysis.get("resistance_levels", []):
            ax1.axhline(y=level, color='red', linestyle=':', alpha=0.5)
    
    ax1.set_ylabel('价格', fontsize=12)
    ax1.set_title(f'{good_code} 威科夫技术分析图', fontsize=14, fontweight='bold')
    ax1.legend(loc='upper left')
    ax1.grid(True, alpha=0.3)
    
    # 副图 - 成交量
    colors = ['g' if df['close'].iloc[i] >= df['open'].iloc[i] else 'r' 
              for i in range(len(df))]
    ax2.bar(df['date'], df['volume'], color=colors, alpha=0.7)
    ax2.set_ylabel('成交量', fontsize=12)
    ax2.set_xlabel('日期', fontsize=12)
    ax2.grid(True, alpha=0.3)
    
    # 格式化日期
    ax2.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d'))
    ax2.xaxis.set_major_locator(mdates.AutoDateLocator())
    plt.xticks(rotation=45)
    
    plt.tight_layout()
    
    # 保存图表
    output_path = Path(output_dir) / f"step3e_{good_code}_wyckoff.png"
    plt.savefig(output_path, dpi=150, bbox_inches='tight')
    plt.close()
    
    return str(output_path)

def analyze_wyckoff(good_code, good_name="", days=100, output_dir="."):
    """执行威科夫分析"""
    result = {
        "timestamp": datetime.now().isoformat(),
        "step": "3e_wyckoff",
        "good_code": good_code.upper(),
        "good_name": good_name,
        "analysis": None,
        "prompt_for_llm": None,
        "chart_path": None
    }
    
    # 获取数据
    data, contract = fetch_daily_data(good_code, days)
    if not data:
        result["error"] = "无法获取数据"
        return result
    
    result["contract"] = contract
    
    # 准备价格数据
    price_text, df = prepare_price_data(data, days)
    if not price_text:
        result["error"] = "价格数据为空"
        result["raw_data"] = data
        return result
    
    # 生成基础图表 (无分析标注)
    if HAS_MATPLOTLIB and df is not None:
        chart_path = generate_wyckoff_chart(df, good_code.upper(), output_dir)
        result["chart_path"] = chart_path
    
    # 生成LLM提示词
    prompt = WYCKOFF_PROMPT.format(
        good_name=good_name or good_code,
        good_code=good_code.upper(),
        days=days,
        price_data=price_text
    )
    
    result["prompt_for_llm"] = prompt
    result["data_summary"] = {
        "total_days": len(price_text.split("\n")) - 1,
        "price_range": f"{df['low'].min():.0f} - {df['high'].max():.0f}" if df is not None else "",
        "data_preview": price_text[:500] + "..." if len(price_text) > 500 else price_text
    }
    
    result["note"] = "提示词已生成，图表已保存。请将prompt_for_llm发送给LLM进行分析"
    
    return result

def main():
    parser = argparse.ArgumentParser(description="威科夫技术分析")
    parser.add_argument("codes", nargs="+", help="品种代码列表，如 NI CU AU")
    parser.add_argument("--days", type=int, default=100, help="分析天数")
    parser.add_argument("--output", "-o", default=".", help="输出目录")
    args = parser.parse_args()
    
    # 确保输出目录存在
    Path(args.output).mkdir(parents=True, exist_ok=True)
    
    result = {
        "timestamp": datetime.now().isoformat(),
        "step": "3e_wyckoff",
        "title": "威科夫技术分析",
        "picks": [],
        "analyses": [],
        "charts": []
    }
    
    for code in args.codes:
        analysis = analyze_wyckoff(code, days=args.days, output_dir=args.output)
        result["analyses"].append(analysis)
        
        if analysis.get("chart_path"):
            result["charts"].append(analysis["chart_path"])
        
        # 如果有分析结果，加入picks
        if analysis.get("analysis"):
            wyckoff_data = analysis["analysis"]
            if wyckoff_data.get("wyckoff_score", 0) >= 7:
                result["picks"].append({
                    "good_code": code.upper(),
                    "wyckoff_score": wyckoff_data.get("wyckoff_score"),
                    "direction": wyckoff_data.get("prediction", {}).get("direction"),
                    "phase": wyckoff_data.get("current_phase")
                })
    
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
