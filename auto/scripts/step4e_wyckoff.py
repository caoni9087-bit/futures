#!/usr/bin/env python3
"""
Step 4e: 威科夫技术分析 (Wyckoff Technical Analysis)
自动执行威科夫分析，识别市场结构、关键事件，生成专业标注图表和分析报告

核心功能:
1. 自动检测威科夫事件 (SC, ST, Spring, LPS, SOS, UTAD, BC, AR等)
2. 识别吸筹区(Accumulation)/派发区(Distribution)
3. 生成带中文标注的专业威科夫图表
4. 生成威科夫大师风格的分析报告
"""

import requests
import json
import argparse
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional, Tuple

try:
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    from matplotlib.patches import Rectangle
    import matplotlib.font_manager as fm
    import pandas as pd
    import numpy as np
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False
    print("警告: matplotlib/pandas未安装，无法生成图表", file=sys.stderr)

API_HOST = "http://127.0.0.1:8000"


def setup_chinese_font():
    """自动检测并设置中文字体"""
    chinese_fonts = [
        'Heiti TC', 'Heiti SC', 'PingFang SC', 'PingFang TC',
        'STHeiti', 'SimHei', 'Microsoft YaHei', 'WenQuanYi Micro Hei',
        'Noto Sans CJK SC', 'Source Han Sans SC', 'Arial Unicode MS'
    ]
    
    available_fonts = [f.name for f in fm.fontManager.ttflist]
    
    for font in chinese_fonts:
        if font in available_fonts:
            plt.rcParams['font.sans-serif'] = [font]
            plt.rcParams['axes.unicode_minus'] = False
            return font
    
    plt.rcParams['font.sans-serif'] = ['DejaVu Sans']
    plt.rcParams['axes.unicode_minus'] = False
    return None


def get_all_main_contracts():
    """获取所有主力合约"""
    try:
        resp = requests.get(f"{API_HOST}/polls/good/list", timeout=10)
        resp.raise_for_status()
        data = resp.json()
        
        contracts = []
        for item in data:
            code = item.get("code", "")
            main_no = item.get("main_no", "")
            name = item.get("name", "")
            
            if code and main_no:
                contracts.append({
                    "code": code.upper(),
                    "name": name,
                    "main_no": main_no
                })
        
        return contracts
    except Exception as e:
        print(f"获取合约列表失败: {e}", file=sys.stderr)
        return []


def fetch_daily_data(good_code: str, main_no: str = None, days: int = 500) -> Tuple[Optional[pd.DataFrame], str]:
    """获取品种日线数据并转换为DataFrame (仅通过本地API获取数据)"""
    code = good_code.upper()
    contract = main_no
    
    if not contract:
        try:
            resp = requests.get(f"{API_HOST}/polls/good/list", timeout=10)
            if resp.status_code == 200:
                for item in resp.json():
                    if item.get("code", "").upper() == code:
                        contract = item.get("main_no", "")
                        break
        except requests.exceptions.ConnectionError:
            raise ConnectionError(f"❌ 无法连接本地API ({API_HOST})，请先启动本地服务！")
        except Exception as e:
            raise ConnectionError(f"❌ 本地API请求失败 ({API_HOST}): {e}，请确认本地服务已启动！")
    
    if not contract:
        contract = "2603"
    
    detail_url = f"{API_HOST}/polls/detail/{code}/{contract}"
    
    try:
        resp = requests.get(detail_url, timeout=10)
        if resp.status_code != 200:
            print(f"⚠️ 本地API返回状态码 {resp.status_code}: {detail_url}", file=sys.stderr)
            return None, contract
        
        data = resp.json()
        
        # 提取价格数据
        price_trend = data.get("data", [])
        if not price_trend:
            for key in ["price_trend", "main_contract", "records", "history"]:
                if key in data and isinstance(data[key], list):
                    price_trend = data[key]
                    break
        
        if not price_trend:
            return None, contract
        
        # 转换为DataFrame
        records = []
        for item in price_trend:
            if not isinstance(item, dict):
                continue
            records.append({
                'date': pd.to_datetime(str(item.get("date", item.get("time", "")))[:10]),
                'open': float(item.get("open_price", item.get("open", 0))),
                'high': float(item.get("highest_price", item.get("high", 0))),
                'low': float(item.get("lowest_price", item.get("low", 0))),
                'close': float(item.get("close_price", item.get("close", 0))),
                'volume': float(item.get("deal_vol", item.get("volume", 0)))
            })
        
        if not records:
            return None, contract
        
        df = pd.DataFrame(records)
        df = df.sort_values('date').reset_index(drop=True)
        
        # 只取最近N天
        if len(df) > days:
            df = df.tail(days).reset_index(drop=True)
        
        # 计算均线
        df['MA50'] = df['close'].rolling(window=min(50, len(df)//2)).mean()
        df['MA200'] = df['close'].rolling(window=min(200, len(df))).mean()
        
        return df, contract
        
    except requests.exceptions.ConnectionError:
        raise ConnectionError(f"❌ 无法连接本地API ({API_HOST})，请先启动本地服务！")
    except Exception as e:
        raise ConnectionError(f"❌ 本地API请求失败 ({API_HOST}): {e}，请确认本地服务已启动！")


def detect_wyckoff_events(df: pd.DataFrame) -> Dict:
    """
    自动检测威科夫关键事件
    
    返回:
        events: 检测到的事件列表
        accumulation_zone: 吸筹区信息
        distribution_zone: 派发区信息
        current_phase: 当前阶段判断
    """
    if df is None or len(df) < 20:
        return {"events": [], "accumulation_zone": None, "distribution_zone": None, "current_phase": "数据不足"}
    
    events = []
    
    # 计算关键指标
    df['vol_ma20'] = df['volume'].rolling(window=20).mean()
    df['price_change'] = df['close'].pct_change()
    df['vol_ratio'] = df['volume'] / df['vol_ma20']
    
    # 识别极值点
    price_min_idx = df['low'].idxmin()
    price_max_idx = df['high'].idxmax()
    
    # 找到最低点前后的放量下跌 (潜在SC)
    min_date = df.loc[price_min_idx, 'date']
    min_price = df.loc[price_min_idx, 'low']
    
    # 检测SC (Selling Climax) - 放量急跌后企稳
    for i in range(max(0, price_min_idx - 5), min(len(df), price_min_idx + 3)):
        row = df.iloc[i]
        if row['vol_ratio'] > 1.5 and row['price_change'] < -0.02:
            events.append({
                "date": row['date'].strftime('%Y-%m-%d'),
                "price": row['low'],
                "event": "SC",
                "event_cn": "恐慌抛售",
                "description": "放量急跌，主力开始进场"
            })
            break
    
    # 检测AR (Automatic Rally) - SC后的反弹
    sc_events = [e for e in events if e['event'] == 'SC']
    if sc_events:
        sc_date = pd.to_datetime(sc_events[0]['date'])
        sc_idx = df[df['date'] >= sc_date].index[0] if len(df[df['date'] >= sc_date]) > 0 else 0
        
        # 找SC后的高点
        for i in range(sc_idx, min(len(df), sc_idx + 20)):
            row = df.iloc[i]
            if i > sc_idx and row['close'] > df.iloc[sc_idx]['close'] * 1.03:
                events.append({
                    "date": row['date'].strftime('%Y-%m-%d'),
                    "price": row['high'],
                    "event": "AR",
                    "event_cn": "自动反弹",
                    "description": "恐慌后的技术性反弹"
                })
                break
    
    # 检测ST (Secondary Test) - 二次测试低点
    if sc_events:
        sc_price = sc_events[0]['price']
        sc_date = pd.to_datetime(sc_events[0]['date'])
        
        for i in range(len(df)):
            row = df.iloc[i]
            if row['date'] > sc_date and abs(row['low'] - sc_price) / sc_price < 0.05:
                if row['vol_ratio'] < 1.0:  # 缩量测试
                    events.append({
                        "date": row['date'].strftime('%Y-%m-%d'),
                        "price": row['low'],
                        "event": "ST",
                        "event_cn": "二次测试",
                        "description": "缩量回测低点，确认支撑"
                    })
                    break
    
    # 检测Spring (弹簧/假跌破) - 短暂跌破支撑后快速收回
    support_level = df['low'].tail(50).quantile(0.1) if len(df) > 50 else df['low'].min()
    for i in range(10, len(df)):
        row = df.iloc[i]
        if row['low'] < support_level and row['close'] > support_level:
            events.append({
                "date": row['date'].strftime('%Y-%m-%d'),
                "price": row['low'],
                "event": "Spring",
                "event_cn": "弹簧",
                "description": "假跌破支撑后快速收回"
            })
            break
    
    # 检测SOS (Sign of Strength) - 放量突破
    resistance = df['high'].tail(50).quantile(0.9) if len(df) > 50 else df['high'].max()
    for i in range(20, len(df)):
        row = df.iloc[i]
        if row['close'] > resistance and row['vol_ratio'] > 1.5:
            events.append({
                "date": row['date'].strftime('%Y-%m-%d'),
                "price": row['close'],
                "event": "SOS",
                "event_cn": "强势信号",
                "description": "放量突破阻力，主力意图明确"
            })
            break
    
    # 检测BC (Buying Climax) - 顶部放量
    for i in range(max(0, price_max_idx - 5), min(len(df), price_max_idx + 3)):
        row = df.iloc[i]
        if row['vol_ratio'] > 2.0 and abs(row['high'] - df['high'].max()) / df['high'].max() < 0.02:
            events.append({
                "date": row['date'].strftime('%Y-%m-%d'),
                "price": row['high'],
                "event": "BC",
                "event_cn": "抢购高潮",
                "description": "放量冲高，散户狂热接盘"
            })
            break
    
    # 检测LPS (Last Point of Support) - 回踩后的最后支撑
    for i in range(len(df) - 20, len(df)):
        if i < 0:
            continue
        row = df.iloc[i]
        if row['vol_ratio'] < 0.8 and row['close'] > row['MA50'] if 'MA50' in df.columns and pd.notna(row.get('MA50')) else True:
            if row['low'] <= df['close'].tail(30).mean() * 0.98:
                events.append({
                    "date": row['date'].strftime('%Y-%m-%d'),
                    "price": row['low'],
                    "event": "LPS",
                    "event_cn": "最后支撑",
                    "description": "缩量回踩，确认支撑上移"
                })
                break
    
    # 判断当前阶段和区域
    recent_trend = df['close'].tail(20).mean() - df['close'].tail(50).mean() if len(df) > 50 else 0
    volatility = df['close'].tail(50).std() / df['close'].tail(50).mean() if len(df) > 50 else 0
    
    accumulation_zone = None
    distribution_zone = None
    current_phase = "Phase A"
    
    # 判断吸筹区
    if recent_trend < 0 or (volatility < 0.05 and df['close'].iloc[-1] < df['close'].mean()):
        # 可能在吸筹区
        phase_b_data = df[df['vol_ratio'] > 0.8] if 'vol_ratio' in df.columns else df
        if len(phase_b_data) > 10:
            accumulation_zone = {
                "start_date": df['date'].iloc[max(0, len(df)-100)].strftime('%Y-%m-%d'),
                "end_date": df['date'].iloc[-1].strftime('%Y-%m-%d'),
                "price_low": float(phase_b_data['close'].quantile(0.1)),
                "price_high": float(phase_b_data['close'].quantile(0.9))
            }
        
        # 判断具体阶段
        if any(e['event'] == 'SC' for e in events):
            current_phase = "Phase A - 停止下跌"
        if any(e['event'] == 'ST' for e in events):
            current_phase = "Phase B - 建立因果"
        if any(e['event'] == 'Spring' for e in events):
            current_phase = "Phase C - 测试"
        if any(e['event'] == 'SOS' for e in events):
            current_phase = "Phase D - 趋势确立"
    
    # 判断派发区
    elif recent_trend > 0 or (volatility < 0.05 and df['close'].iloc[-1] > df['close'].mean()):
        if any(e['event'] == 'BC' for e in events):
            phase_b_data = df.tail(60)
            distribution_zone = {
                "start_date": df['date'].iloc[max(0, len(df)-60)].strftime('%Y-%m-%d'),
                "end_date": df['date'].iloc[-1].strftime('%Y-%m-%d'),
                "price_low": float(phase_b_data['close'].quantile(0.2)),
                "price_high": float(phase_b_data['close'].quantile(0.95))
            }
            current_phase = "派发区 Phase B - 构建派发"
    
    else:
        # 趋势中
        if recent_trend > 0:
            current_phase = "上升趋势 (Phase E)"
        else:
            current_phase = "下降趋势 (MODU)"
    
    return {
        "events": events,
        "accumulation_zone": accumulation_zone,
        "distribution_zone": distribution_zone,
        "current_phase": current_phase,
        "support_levels": [float(df['low'].tail(50).quantile(0.1))] if len(df) > 50 else [],
        "resistance_levels": [float(df['high'].tail(50).quantile(0.9))] if len(df) > 50 else []
    }


def generate_wyckoff_chart(df: pd.DataFrame, code: str, name: str, analysis: Dict, output_dir: Path) -> Optional[str]:
    """生成专业的威科夫事件标注图"""
    if not HAS_MATPLOTLIB or df is None or df.empty:
        return None
    
    setup_chinese_font()
    
    # 创建图表
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(16, 10), 
                                    gridspec_kw={'height_ratios': [3, 1]},
                                    sharex=True)
    
    fig.suptitle(f'{name} ({code}) 威科夫市场结构分析', fontsize=16, fontweight='bold')
    
    # 主图 - 价格走势
    ax1.plot(df['date'], df['close'], 'k-', linewidth=1.2, label='收盘价')
    ax1.plot(df['date'], df['MA50'], 'b--', linewidth=1, alpha=0.7, label='MA50')
    if df['MA200'].notna().any():
        ax1.plot(df['date'], df['MA200'], 'r--', linewidth=1, alpha=0.7, label='MA200')
    
    # 绘制吸筹区
    acc_zone = analysis.get("accumulation_zone")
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
    
    # 绘制派发区
    dist_zone = analysis.get("distribution_zone")
    if dist_zone:
        try:
            start = pd.to_datetime(dist_zone["start_date"])
            end = pd.to_datetime(dist_zone["end_date"])
            low = dist_zone["price_low"]
            high = dist_zone["price_high"]
            
            rect = Rectangle((mdates.date2num(start), low),
                             mdates.date2num(end) - mdates.date2num(start),
                             high - low,
                             facecolor='lightcoral', alpha=0.3, label='派发区/高位整理区')
            ax1.add_patch(rect)
        except Exception:
            pass
    
    # 标注威科夫事件
    colors = {
        'SC': 'red', 'AR': 'orange', 'ST': 'blue', 
        'Spring': 'green', 'LPS': 'purple', 'SOS': 'darkgreen',
        'BC': 'darkred', 'UTAD': 'brown', 'UT': 'maroon'
    }
    
    for event in analysis.get("events", []):
        try:
            event_date = pd.to_datetime(event["date"])
            event_price = event["price"]
            event_type = event["event"]
            event_cn = event.get("event_cn", event_type)
            color = colors.get(event_type, 'gray')
            
            ax1.scatter([event_date], [event_price], c=color, s=120, zorder=5, marker='o', edgecolors='black')
            
            # 添加标注
            offset_y = 0.02 * (ax1.get_ylim()[1] - ax1.get_ylim()[0]) if ax1.get_ylim()[1] > ax1.get_ylim()[0] else 10
            ax1.annotate(f'{event_type}: {event_cn}', 
                        (event_date, event_price),
                        textcoords="offset points", 
                        xytext=(0, 15),
                        ha='center', fontsize=9, color=color, fontweight='bold',
                        bbox=dict(boxstyle='round,pad=0.3', facecolor='white', alpha=0.7))
        except Exception:
            pass
    
    # 绘制支撑/阻力位
    for level in analysis.get("support_levels", []):
        ax1.axhline(y=level, color='green', linestyle=':', alpha=0.5, linewidth=1)
        ax1.text(df['date'].iloc[0], level, f'支撑: {level:.0f}', fontsize=8, color='green', va='bottom')
    
    for level in analysis.get("resistance_levels", []):
        ax1.axhline(y=level, color='red', linestyle=':', alpha=0.5, linewidth=1)
        ax1.text(df['date'].iloc[0], level, f'阻力: {level:.0f}', fontsize=8, color='red', va='top')
    
    # 标注当前阶段
    phase = analysis.get("current_phase", "")
    ax1.text(0.02, 0.98, f'当前阶段: {phase}', transform=ax1.transAxes,
             fontsize=11, verticalalignment='top', fontweight='bold',
             bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.8))
    
    ax1.set_ylabel('价格 (CNY)', fontsize=11)
    ax1.legend(loc='upper left', fontsize=9)
    ax1.grid(True, alpha=0.3)
    
    # 副图 - 成交量
    colors_vol = ['g' if df['close'].iloc[i] >= df['open'].iloc[i] else 'r' 
                  for i in range(len(df))]
    ax2.bar(df['date'], df['volume'], color=colors_vol, alpha=0.7, width=0.8)
    
    # 标注放量
    if 'vol_ma20' in df.columns:
        ax2.plot(df['date'], df['vol_ma20'], 'b-', linewidth=1, alpha=0.7, label='成交量MA20')
    
    ax2.set_ylabel('成交量', fontsize=11)
    ax2.set_xlabel('日期', fontsize=11)
    ax2.grid(True, alpha=0.3)
    ax2.legend(loc='upper left', fontsize=9)
    
    # 格式化日期
    ax2.xaxis.set_major_formatter(mdates.DateFormatter('%Y-%m'))
    ax2.xaxis.set_major_locator(mdates.MonthLocator(interval=2))
    plt.xticks(rotation=45)
    
    plt.tight_layout()
    
    # 保存图表
    output_path = output_dir / f"step4e_{code}_wyckoff.png"
    plt.savefig(output_path, dpi=150, bbox_inches='tight', facecolor='white')
    plt.close()
    
    return str(output_path)


def generate_wyckoff_report(code: str, name: str, df: pd.DataFrame, analysis: Dict) -> str:
    """生成威科夫大师风格的分析报告"""
    events = analysis.get("events", [])
    phase = analysis.get("current_phase", "未知")
    acc_zone = analysis.get("accumulation_zone")
    dist_zone = analysis.get("distribution_zone")
    
    # 计算关键数据
    if df is not None and len(df) > 0:
        current_price = df['close'].iloc[-1]
        price_high = df['high'].max()
        price_low = df['low'].min()
        price_range = f"{price_low:.0f} - {price_high:.0f}"
        data_days = len(df)
    else:
        current_price = 0
        price_range = "N/A"
        data_days = 0
    
    # 生成报告
    report_lines = [
        f"# {name} ({code}) 威科夫分析报告",
        "",
        "---",
        "",
        "你好，我的朋友。我是理查德·D·威科夫（Richard D. Wyckoff）。",
        "",
        f"看到你提供的这份关于\"{name}\"的行情数据，我仿佛看到了在这个充满了波动与机遇的市场中，"
        "主力资金（Composite Man）留下的深沉足迹。在我们的行当里，价格和成交量永远不会撒谎。",
        "",
        "---",
        "",
        "## 威科夫市场结构深度分析",
        "",
        f"### 1. 数据概览",
        "",
        f"- **品种**: {name} ({code})",
        f"- **分析周期**: 近{data_days}天",
        f"- **价格区间**: {price_range}",
        f"- **当前价格**: {current_price:.0f}",
        "",
        f"### 2. 当前阶段判断",
        "",
        f"**{phase}**",
        "",
    ]
    
    # 添加区域说明
    if acc_zone:
        report_lines.extend([
            "### 3. 吸筹区分析",
            "",
            f"检测到吸筹区间（Accumulation Range）：",
            f"- **时间范围**: {acc_zone['start_date']} 至 {acc_zone['end_date']}",
            f"- **价格区间**: {acc_zone['price_low']:.0f} - {acc_zone['price_high']:.0f}",
            "",
            "这是主力耐心收集筹码的\"温床\"。在这个区间内，供应逐渐被吸收，",
            "为后续的上涨蓄积了充足的动能。",
            "",
        ])
    
    if dist_zone:
        report_lines.extend([
            "### 3. 派发区分析",
            "",
            f"检测到派发区间（Distribution Range）：",
            f"- **时间范围**: {dist_zone['start_date']} 至 {dist_zone['end_date']}",
            f"- **价格区间**: {dist_zone['price_low']:.0f} - {dist_zone['price_high']:.0f}",
            "",
            "这是多空博弈最激烈的\"绞肉机\"。主力可能正在高位派发筹码，",
            "需要密切关注量价关系的变化。",
            "",
        ])
    
    # 添加关键事件
    if events:
        report_lines.extend([
            "### 4. 关键威科夫事件",
            "",
            "| 日期 | 事件代码 | 中文名称 | 价格 | 说明 |",
            "|------|----------|----------|------|------|",
        ])
        
        for e in events:
            report_lines.append(
                f"| {e['date']} | {e['event']} | {e.get('event_cn', '')} | "
                f"{e['price']:.0f} | {e.get('description', '')} |"
            )
        
        report_lines.append("")
    
    # 交易建议
    report_lines.extend([
        "### 5. 操作建议",
        "",
    ])
    
    if "吸筹" in phase or "Phase D" in phase:
        report_lines.extend([
            "**看多倾向**: 吸筹结构完整，等待确认突破后可考虑做多。",
            "",
            "- **关注点位**: 关注前期阻力位的突破情况",
            "- **止损参考**: 吸筹区下沿",
            "",
        ])
    elif "派发" in phase:
        report_lines.extend([
            "**谨慎偏空**: 派发迹象明显，注意风险控制。",
            "",
            "- **关注点位**: 关注派发区下沿的支撑情况",
            "- **风险提示**: 如跌破关键支撑，可能加速下跌",
            "",
        ])
    else:
        report_lines.extend([
            "**观望等待**: 当前结构不够清晰，建议耐心等待更明确的信号。",
            "",
        ])
    
    report_lines.extend([
        "---",
        "",
        "*正如我常说的：\"在市场上获利，不是靠预测，而是靠对当前局势的正确解读。\"*",
        "",
        "理查德·D·威科夫 书",
        "",
        f"*分析时间: {datetime.now().strftime('%Y-%m-%d %H:%M')}*"
    ])
    
    return "\n".join(report_lines)


def analyze_single_contract(code: str, name: str, main_no: str, days: int, output_dir: Path) -> Dict:
    """分析单个合约"""
    result = {
        "code": code,
        "name": name,
        "contract": main_no,
        "analysis": None,
        "chart_path": None,
        "report_path": None,
        "error": None
    }
    
    # 获取数据
    df, contract = fetch_daily_data(code, main_no, days)
    result["contract"] = contract
    
    if df is None or df.empty:
        result["error"] = "无法获取数据"
        return result
    
    # 执行威科夫分析
    analysis = detect_wyckoff_events(df)
    result["analysis"] = analysis
    
    # 生成图表
    chart_path = generate_wyckoff_chart(df, code, name, analysis, output_dir)
    result["chart_path"] = chart_path
    
    # 生成报告
    report = generate_wyckoff_report(code, name, df, analysis)
    report_path = output_dir / f"step4e_{code}_report.md"
    with open(report_path, "w", encoding="utf-8") as f:
        f.write(report)
    result["report_path"] = str(report_path)
    
    # 数据摘要
    result["data_summary"] = {
        "total_days": len(df),
        "price_range": f"{df['low'].min():.0f} - {df['high'].max():.0f}",
        "current_price": f"{df['close'].iloc[-1]:.0f}",
        "current_phase": analysis.get("current_phase", ""),
        "events_count": len(analysis.get("events", []))
    }
    
    return result


def generate_summary_md(result: Dict, output_dir: Path) -> Path:
    """生成汇总Markdown报告 (保存到step_result目录)"""
    
    # 确保step_result目录存在
    result_dir = output_dir / "step_result"
    result_dir.mkdir(parents=True, exist_ok=True)
    
    lines = [
        "# Step 4e: 威科夫技术分析汇总",
        "",
        f"**日期**: {datetime.now().strftime('%Y-%m-%d')}",
        f"**分析品种**: {result.get('total_contracts', 0)}个",
        f"**数据来源**: 本地API",
        "",
        "---",
        "",
        "## 📊 分析概览",
        "",
        f"- **成功分析**: {len([a for a in result.get('analyses', []) if not a.get('error')])}个",
        f"- **生成图表**: {len(result.get('charts', []))}张",
        f"- **生成报告**: {len(result.get('reports', []))}个",
        "",
        "---",
        "",
        "## 📈 各品种分析明细",
        "",
        "| 品种 | 名称 | 合约 | 当前阶段 | 事件数 | 价格区间 |",
        "|------|------|------|----------|--------|----------|",
    ]
    
    for a in result.get("analyses", []):
        summary = a.get("data_summary", {})
        error = a.get("error", "")
        
        if error:
            lines.append(f"| {a.get('code', '')} | {a.get('name', '')} | - | ⚠️ {error} | - | - |")
        else:
            phase = summary.get('current_phase', '')[:20]
            lines.append(
                f"| {a.get('code', '')} | {a.get('name', '')} | "
                f"{a.get('contract', '')} | {phase} | "
                f"{summary.get('events_count', 0)} | {summary.get('price_range', '')} |"
            )
    
    # 高信号品种
    high_signal = [a for a in result.get("analyses", []) 
                   if a.get("data_summary", {}).get("events_count", 0) >= 3]
    
    if high_signal:
        lines.extend([
            "",
            "---",
            "",
            "## ⭐ 重点关注品种 (事件≥3)",
            "",
        ])
        for a in high_signal:
            summary = a.get("data_summary", {})
            lines.append(f"- **{a['name']}** ({a['code']}): {summary.get('current_phase', '')}")
    
    lines.extend([
        "",
        "---",
        "",
        "## 📖 威科夫事件代码说明",
        "",
        "| 代码 | 中文名称 | 含义 |",
        "|------|----------|------|",
        "| SC | 恐慌抛售 | 放量急跌，供应枯竭的信号 |",
        "| AR | 自动反弹 | 恐慌后的技术性反弹 |",
        "| ST | 二次测试 | 缩量回测低点，确认支撑 |",
        "| Spring | 弹簧 | 假跌破支撑后快速收回 |",
        "| LPS | 最后支撑 | 上涨前的最后回踩 |",
        "| SOS | 强势信号 | 放量突破阻力 |",
        "| BC | 抢购高潮 | 顶部放量，散户狂热 |",
        "| UT | 上冲测试 | 高位测试供应 |",
        "",
        "---",
        "",
        f"*生成时间: {datetime.now().isoformat()}*",
        "*工具脚本: scripts/step4e_wyckoff.py*"
    ])
    
    # 保存到step_result目录
    result_file = result_dir / "step4e_result.md"
    with open(result_file, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    
    return result_file


def main():
    parser = argparse.ArgumentParser(description="威科夫技术分析 - 自动检测事件并生成专业图表")
    parser.add_argument("codes", nargs="*", help="品种代码列表，如 NI CU AU")
    parser.add_argument("--all", action="store_true", help="分析所有主力合约")
    parser.add_argument("--days", type=int, default=500, help="分析天数 (默认500天)")
    parser.add_argument("--output", "-o", required=True, help="输出目录")
    parser.add_argument("--limit", type=int, default=0, help="限制分析品种数量 (0=全部)")
    args = parser.parse_args()
    
    # 确保输出目录存在
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 获取要分析的品种列表
    contracts_to_analyze = []
    
    if args.all:
        print("📊 获取所有主力合约...", file=sys.stderr)
        all_contracts = get_all_main_contracts()
        for c in all_contracts:
            contracts_to_analyze.append({
                "code": c["code"],
                "name": c["name"],
                "main_no": c["main_no"]
            })
        if args.limit > 0:
            contracts_to_analyze = contracts_to_analyze[:args.limit]
        print(f"📈 准备分析 {len(contracts_to_analyze)} 个品种", file=sys.stderr)
    elif args.codes:
        for code in args.codes:
            contracts_to_analyze.append({"code": code.upper(), "name": code.upper(), "main_no": None})
    else:
        print("请指定品种代码或使用 --all 分析所有主力合约", file=sys.stderr)
        return
    
    result = {
        "timestamp": datetime.now().isoformat(),
        "step": "4e_wyckoff",
        "title": "威科夫技术分析",
        "total_contracts": len(contracts_to_analyze),
        "analyses": [],
        "charts": [],
        "reports": []
    }
    
    for i, contract in enumerate(contracts_to_analyze):
        code = contract["code"]
        name = contract["name"]
        main_no = contract.get("main_no")
        
        print(f"🔍 分析 [{i+1}/{len(contracts_to_analyze)}] {code} ({name})...", file=sys.stderr)
        
        analysis = analyze_single_contract(code, name, main_no, args.days, output_dir)
        result["analyses"].append(analysis)
        
        if analysis.get("chart_path"):
            result["charts"].append(analysis["chart_path"])
        if analysis.get("report_path"):
            result["reports"].append(analysis["report_path"])
    
    # 保存JSON结果
    json_file = output_dir / "step4e_data.json"
    with open(json_file, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2, ensure_ascii=False, default=str)
    
    # 生成汇总Markdown
    generate_summary_md(result, output_dir)
    
    # 统计
    success_count = len([a for a in result["analyses"] if not a.get("error")])
    event_rich = len([a for a in result["analyses"] 
                      if a.get("data_summary", {}).get("events_count", 0) >= 3])
    
    print(f"\n✅ 威科夫分析完成", file=sys.stderr)
    print(f"   成功分析: {success_count}/{len(result['analyses'])}个", file=sys.stderr)
    print(f"   高信号品种: {event_rich}个 (事件≥3)", file=sys.stderr)
    print(f"   生成图表: {len(result['charts'])}张", file=sys.stderr)
    print(f"   生成报告: {len(result['reports'])}个", file=sys.stderr)
    print(f"   数据文件: {json_file}", file=sys.stderr)


if __name__ == "__main__":
    main()
