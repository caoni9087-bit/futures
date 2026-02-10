#!/usr/bin/env python3
"""
Step 0: 全球宏观数据 (Global Macro Data)
获取美元指数、黄金、原油、LME金属等全球宏观指标
- 混合使用 yfinance (美股) 和 AkShare (国内)
- 使用 SQLite 缓存历史数据，避免重复查询
- 获取最近20个交易日数据，包含OHLCV
"""

import json
import sqlite3
import pandas as pd
import sys
from datetime import datetime, timedelta
from pathlib import Path

# Add project root to sys.path
file_path = Path(__file__).resolve()
project_root = file_path.parent.parent
sys.path.append(str(project_root))

# yfinance 数据源
try:
    import yfinance as yf
    HAS_YFINANCE = True
except ImportError:
    HAS_YFINANCE = False

# akshare 数据源 (国内)
try:
    import akshare as ak
    HAS_AKSHARE = True
except ImportError:
    HAS_AKSHARE = False

# ============================================================
# 配置
# ============================================================

DB_PATH = Path(__file__).parent.parent / "data" / "global_macro.db"
LOOKBACK_DAYS = 20  # 获取最近20个交易日

# yfinance 数据源配置 - 全部使用yfinance
YFINANCE_SYMBOLS = {
    # 宏观指标
    "DXY": {"symbol": "DX-Y.NYB", "name": "美元指数", "impact": "美元强→商品弱"},
    "VIX": {"symbol": "^VIX", "name": "恐慌指数", "impact": "市场情绪"},
    "US10Y": {"symbol": "^TNX", "name": "美国10年期国债", "impact": "资金成本"},
    "SPX": {"symbol": "^GSPC", "name": "标普500", "impact": "风险偏好"},
    "USDCNY": {"symbol": "CNY=X", "name": "美元/人民币", "impact": "汇率"},
    
    # 贵金属
    "GOLD": {"symbol": "GC=F", "name": "COMEX黄金", "impact": "避险资产"},
    "SILVER": {"symbol": "SI=F", "name": "COMEX白银", "impact": "贵金属"},
    
    # 能源
    "WTI": {"symbol": "CL=F", "name": "WTI原油", "impact": "能源成本"},
    "BRENT": {"symbol": "BZ=F", "name": "布伦特原油", "impact": "国际油价"},
    "NG": {"symbol": "NG=F", "name": "天然气", "impact": "能源/化工"},
    
    # 有色金属 (COMEX替代LME)
    "COPPER": {"symbol": "HG=F", "name": "COMEX铜", "impact": "工业需求"},
    "COPX": {"symbol": "COPX", "name": "铜矿ETF", "impact": "铜产业链"},
    
    # 中国相关
    "A50_ETF": {"symbol": "2823.HK", "name": "A50 ETF (港股)", "impact": "A股预期"},
    "FXI": {"symbol": "FXI", "name": "中国大盘ETF", "impact": "中国资产"},
    "KWEB": {"symbol": "KWEB", "name": "中国科技ETF", "impact": "中概股"},
}

# 不再使用akshare (API不稳定)
AKSHARE_SYMBOLS = {}

# ============================================================
# 数据库操作
# ============================================================

def init_db():
    """初始化SQLite数据库"""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS global_macro (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            symbol TEXT NOT NULL,
            date TEXT NOT NULL,
            open REAL,
            high REAL,
            low REAL,
            close REAL,
            volume REAL,
            source TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(symbol, date)
        )
    """)
    
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_symbol_date ON global_macro(symbol, date)
    """)
    
    conn.commit()
    return conn

def get_latest_date(conn, symbol):
    """获取指定品种在数据库中的最新日期"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT MAX(date) FROM global_macro WHERE symbol = ?
    """, (symbol,))
    result = cursor.fetchone()
    return result[0] if result[0] else None

def get_history(conn, symbol, days=20):
    """从数据库获取历史数据"""
    cursor = conn.cursor()
    cursor.execute("""
        SELECT date, open, high, low, close, volume
        FROM global_macro 
        WHERE symbol = ?
        ORDER BY date DESC
        LIMIT ?
    """, (symbol, days))
    rows = cursor.fetchall()
    return [
        {"date": r[0], "open": r[1], "high": r[2], "low": r[3], "close": r[4], "volume": r[5]}
        for r in reversed(rows)
    ]

def save_data(conn, symbol, records, source):
    """保存数据到数据库"""
    cursor = conn.cursor()
    for r in records:
        try:
            cursor.execute("""
                INSERT OR REPLACE INTO global_macro (symbol, date, open, high, low, close, volume, source)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (symbol, r["date"], r.get("open"), r.get("high"), r.get("low"), r.get("close"), r.get("volume"), source))
        except Exception:
            pass
    conn.commit()

# ============================================================
# 数据获取
# ============================================================

def fetch_yfinance_data(conn, target_date):
    """从yfinance获取数据，使用缓存"""
    if not HAS_YFINANCE:
        return {"error": "yfinance未安装，请运行: pip install yfinance"}
    
    results = {}
    
    for key, config in YFINANCE_SYMBOLS.items():
        try:
            # 检查数据库是否有最新数据
            latest = get_latest_date(conn, key)
            need_fetch = True
            
            if latest:
                latest_dt = datetime.strptime(latest, "%Y-%m-%d").date()
                if latest_dt >= target_date:
                    need_fetch = False
            
            if need_fetch:
                # 获取30天数据以确保有足够交易日
                ticker = yf.Ticker(config["symbol"])
                hist = ticker.history(period="30d")
                
                if len(hist) > 0:
                    records = []
                    for idx, row in hist.iterrows():
                        records.append({
                            "date": idx.strftime("%Y-%m-%d"),
                            "open": round(float(row["Open"]), 4),
                            "high": round(float(row["High"]), 4),
                            "low": round(float(row["Low"]), 4),
                            "close": round(float(row["Close"]), 4),
                            "volume": int(row["Volume"]) if row["Volume"] > 0 else None
                        })
                    save_data(conn, key, records, "yfinance")
            
            # 从数据库获取历史数据
            history = get_history(conn, key, LOOKBACK_DAYS)
            
            if history:
                latest_data = history[-1]
                prev_data = history[-2] if len(history) >= 2 else None
                
                change_pct = 0
                if prev_data and prev_data["close"]:
                    change_pct = ((latest_data["close"] - prev_data["close"]) / prev_data["close"]) * 100
                
                # 计算20日涨跌幅
                first_data = history[0] if history else None
                change_20d = 0
                if first_data and first_data["close"]:
                    change_20d = ((latest_data["close"] - first_data["close"]) / first_data["close"]) * 100
                
                results[key] = {
                    "name": config["name"],
                    "symbol": config["symbol"],
                    "source": "yfinance",
                    "latest": latest_data,
                    "change_pct": round(change_pct, 2),
                    "change_20d_pct": round(change_20d, 2),
                    "history": history,
                    "impact": config["impact"]
                }
            else:
                results[key] = {"name": config["name"], "error": "无数据"}
                
        except Exception as e:
            results[key] = {"name": config["name"], "error": str(e)}
    
    return results

def fetch_akshare_data(conn, target_date):
    """从AkShare获取LME金属和A50数据"""
    if not HAS_AKSHARE:
        return {"error": "akshare未安装，请运行: pip install akshare"}
    
    results = {}
    
    for key, config in AKSHARE_SYMBOLS.items():
        try:
            # 检查数据库是否有最新数据
            latest = get_latest_date(conn, key)
            need_fetch = True
            
            if latest:
                latest_dt = datetime.strptime(latest, "%Y-%m-%d").date()
                # AkShare数据可能延迟一天
                if latest_dt >= target_date - timedelta(days=1):
                    need_fetch = False
            
            if need_fetch:
                df = ak.futures_foreign_hist(symbol=config["symbol"])
                
                if len(df) > 0:
                    records = []
                    for _, row in df.tail(30).iterrows():
                        date_str = str(row.get("日期", ""))[:10]
                        records.append({
                            "date": date_str,
                            "open": float(row.get("开盘", 0)),
                            "high": float(row.get("最高", 0)),
                            "low": float(row.get("最低", 0)),
                            "close": float(row.get("收盘", 0)),
                            "volume": int(row.get("成交量", 0)) if row.get("成交量") else None
                        })
                    save_data(conn, key, records, "akshare")
            
            # 从数据库获取历史数据
            history = get_history(conn, key, LOOKBACK_DAYS)
            
            if history:
                latest_data = history[-1]
                prev_data = history[-2] if len(history) >= 2 else None
                
                change_pct = 0
                if prev_data and prev_data["close"]:
                    change_pct = ((latest_data["close"] - prev_data["close"]) / prev_data["close"]) * 100
                
                first_data = history[0] if history else None
                change_20d = 0
                if first_data and first_data["close"]:
                    change_20d = ((latest_data["close"] - first_data["close"]) / first_data["close"]) * 100
                
                results[key] = {
                    "name": config["name"],
                    "symbol": config["symbol"],
                    "source": "akshare",
                    "latest": latest_data,
                    "change_pct": round(change_pct, 2),
                    "change_20d_pct": round(change_20d, 2),
                    "history": history,
                    "impact": config["impact"]
                }
            else:
                results[key] = {"name": config["name"], "error": "无数据"}
                
        except Exception as e:
            results[key] = {"name": config["name"], "error": str(e)}
    
    return results

# ============================================================
# 主函数
# ============================================================

def generate_summary(data):
    """生成市场环境摘要"""
    summary = []
    
    # 美元指数
    dxy = data.get("DXY", {})
    if dxy.get("change_pct"):
        if dxy["change_pct"] > 0.5:
            summary.append(f"⚠️ 美元走强 +{dxy['change_pct']:.2f}%")
        elif dxy["change_pct"] < -0.5:
            summary.append(f"✅ 美元走弱 {dxy['change_pct']:.2f}%")
    
    # VIX
    vix = data.get("VIX", {})
    if vix.get("latest", {}).get("close"):
        vix_val = vix["latest"]["close"]
        if vix_val > 25:
            summary.append(f"⚠️ VIX={vix_val:.1f} > 25，市场恐慌")
        elif vix_val < 15:
            summary.append(f"✅ VIX={vix_val:.1f} < 15，市场平稳")
    
    # 人民币汇率
    cny = data.get("USDCNY", {})
    if cny.get("change_pct"):
        if cny["change_pct"] > 0.3:
            summary.append(f"⚠️ 人民币贬值 +{cny['change_pct']:.2f}%")
        elif cny["change_pct"] < -0.3:
            summary.append(f"✅ 人民币升值 {cny['change_pct']:.2f}%")
    
    # A50 ETF
    a50 = data.get("A50_ETF", {})
    if a50.get("change_pct"):
        if a50["change_pct"] > 1:
            summary.append(f"✅ A50 ETF +{a50['change_pct']:.2f}%，A股预期向好")
        elif a50["change_pct"] < -1:
            summary.append(f"⚠️ A50 ETF {a50['change_pct']:.2f}%，A股可能承压")
    
    # 20日趋势
    for key in ["GOLD", "WTI", "COPPER"]:
        item = data.get(key, {})
        if item.get("change_20d_pct"):
            pct = item["change_20d_pct"]
            direction = "↑" if pct > 0 else "↓"
            if abs(pct) > 5:
                summary.append(f"{item['name']} 20日 {direction}{abs(pct):.1f}%")
    
    return summary

# ============================================================
# LLM 分析提示词模板
# ============================================================

INDEX_ANALYSIS_PROMPT = """
你是一位专业的全球宏观分析师。请分析以下指数的近20个交易日数据，给出专业的技术和基本面分析。

## 指数信息
- 名称: {name}
- 代码: {symbol}
- 影响: {impact}

## 近20日K线数据
| 日期 | 开盘 | 最高 | 最低 | 收盘 | 成交量 |
|------|------|------|------|------|--------|
{kline_data}

## 统计数据
- 最新收盘价: {latest_close}
- 日涨跌幅: {change_pct}%
- 20日涨跌幅: {change_20d_pct}%
- 20日最高: {high_20d}
- 20日最低: {low_20d}

## 请提供以下分析

### 1. 技术面分析
- 趋势判断 (上涨/下跌/震荡)
- 支撑位和阻力位
- 技术形态识别

### 2. 当前状态评估
- 当前处于什么阶段？
- 是否超买/超卖？

### 3. 对国内期货市场的影响
- 对哪些品种有影响？
- 影响方向和程度？

### 4. 关键结论
用1-2句话总结，给出明确的多空判断。

请用简洁专业的中文回答。
"""

def generate_index_prompt(key, data):
    """为单个指数生成LLM分析提示词"""
    if "error" in data:
        return None
    
    history = data.get("history", [])
    if not history:
        return None
    
    # 生成K线数据表格
    kline_rows = []
    for h in history:
        vol = f"{h['volume']:,.0f}" if h.get('volume') else "-"
        kline_rows.append(f"| {h['date']} | {h['open']:.4f} | {h['high']:.4f} | {h['low']:.4f} | {h['close']:.4f} | {vol} |")
    
    kline_data = "\n".join(kline_rows)
    
    # 计算20日最高最低
    highs = [h['high'] for h in history if h.get('high')]
    lows = [h['low'] for h in history if h.get('low')]
    high_20d = max(highs) if highs else 0
    low_20d = min(lows) if lows else 0
    
    prompt = INDEX_ANALYSIS_PROMPT.format(
        name=data.get("name", key),
        symbol=data.get("symbol", ""),
        impact=data.get("impact", ""),
        kline_data=kline_data,
        latest_close=data.get("latest", {}).get("close", 0),
        change_pct=data.get("change_pct", 0),
        change_20d_pct=data.get("change_20d_pct", 0),
        high_20d=high_20d,
        low_20d=low_20d
    )
    
    return prompt

def save_index_prompt(output_dir, key, name, prompt):
    """保存单个指数的LLM分析提示词到临时文件"""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    filename = f"index-{key}.temp.md"
    filepath = output_dir / filename
    
    content = f"""# {name} ({key}) 分析提示词

{prompt}

---
*此文件由 step0_global.py 自动生成，请将上述内容发送给LLM进行分析，并将分析结果写回此文件。*
"""
    
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(content)
    
    return str(filepath)

def generate_final_markdown(data, output_dir):
    """生成最终的step0分析结果markdown"""
    output_dir = Path(output_dir)
    
    lines = [
        "# Step 0: 全球宏观数据分析",
        "",
        f"**日期**: {data.get('target_date', '')}",
        f"**生成时间**: {data.get('timestamp', '')}",
        "",
        "---",
        "",
        "## 📊 数据总览",
        "",
        "| 类别 | 指标 | 最新价 | 日涨跌 | 20日涨跌 | 影响 |",
        "|------|------|--------|--------|----------|------|",
    ]
    
    # 按类别分组
    categories = {
        "宏观": ["DXY", "VIX", "US10Y", "SPX", "USDCNY"],
        "贵金属": ["GOLD", "SILVER"],
        "能源": ["WTI", "BRENT", "NG"],
        "有色金属": ["COPPER", "COPX"],
        "中国相关": ["A50_ETF", "FXI", "KWEB"]
    }
    
    for cat, keys in categories.items():
        for key in keys:
            item = data.get("data", {}).get(key, {})
            if "error" in item:
                continue
            latest = item.get("latest", {}).get("close", 0)
            change = item.get("change_pct", 0)
            change_20d = item.get("change_20d_pct", 0)
            
            # 添加涨跌颜色标记
            change_str = f"+{change:.2f}%" if change > 0 else f"{change:.2f}%"
            change_20d_str = f"+{change_20d:.2f}%" if change_20d > 0 else f"{change_20d:.2f}%"
            
            lines.append(f"| {cat} | {item.get('name', key)} | {latest:.4f} | {change_str} | {change_20d_str} | {item.get('impact', '')} |")
    
    lines.extend([
        "",
        "---",
        "",
        "## 📝 市场环境摘要",
        "",
    ])
    
    for s in data.get("summary", []):
        lines.append(f"- {s}")
    
    if not data.get("summary"):
        lines.append("- 暂无显著变化")
    
    lines.extend([
        "",
        "---",
        "",
        "## 🎯 综合分析 (待AI/人工填写)",
        "",
        "<!-- AGENT_ANALYSIS_START -->",
        "",
        "### 1. 全球宏观环境判断",
        "",
        "_请根据各指数分析结果填写_",
        "",
        "### 2. 对国内期货市场影响",
        "",
        "| 板块 | 影响方向 | 核心逻辑 |",
        "|------|----------|----------|",
        "| 有色金属 | | |",
        "| 能源化工 | | |",
        "| 贵金属 | | |",
        "| 农产品 | | |",
        "| 股指期货 | | |",
        "",
        "### 3. 今日关注要点",
        "",
        "1. ",
        "2. ",
        "3. ",
        "",
        "<!-- AGENT_ANALYSIS_END -->",
        "",
        "---",
        "",
        "## 📁 各指数分析文件",
        "",
        "以下临时文件包含各指数的LLM分析提示词，作为分析依据：",
        "",
    ])
    
    # 列出临时文件
    temp_files = list(output_dir.glob("index-*.temp.md"))
    for tf in sorted(temp_files):
        lines.append(f"- [{tf.name}]({tf.name})")
    
    # 确保step_result目录存在
    result_dir = output_dir / "step_result"
    result_dir.mkdir(parents=True, exist_ok=True)
    
    # 保存文件到step_result目录
    filepath = result_dir / "step0_result.md"
    with open(filepath, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    
    return str(filepath)

def fetch_global_data(target_date=None, output_dir=None):
    """获取全部全球宏观数据"""
    if target_date is None:
        target_date = datetime.now().date()
    elif isinstance(target_date, str):
        target_date = datetime.strptime(target_date, "%Y-%m-%d").date()
    
    # 初始化数据库
    conn = init_db()
    
    result = {
        "timestamp": datetime.now().isoformat(),
        "target_date": str(target_date),
        "step": "0_global",
        "title": "全球宏观数据",
        "lookback_days": LOOKBACK_DAYS,
        "data": {},
        "summary": [],
        "db_path": str(DB_PATH),
        "temp_files": [],
        "result_file": None
    }
    
    try:
        # 获取 yfinance 数据
        yf_data = fetch_yfinance_data(conn, target_date)
        if isinstance(yf_data, dict) and "error" not in yf_data:
            result["data"].update(yf_data)
        else:
            result["yfinance_error"] = yf_data.get("error", "未知错误")
        
        # 获取 AkShare 数据
        ak_data = fetch_akshare_data(conn, target_date)
        if isinstance(ak_data, dict) and "error" not in ak_data:
            result["data"].update(ak_data)
        else:
            result["akshare_error"] = ak_data.get("error", "未知错误")
        
        # 生成摘要
        result["summary"] = generate_summary(result["data"])
        
        # 如果指定了输出目录，生成LLM提示词文件
        if output_dir:
            for key, data in result["data"].items():
                prompt = generate_index_prompt(key, data)
                if prompt:
                    # 保存提示词
                    filepath = save_index_prompt(output_dir, key, data.get("name", key), prompt)
                    result["temp_files"].append(filepath)
            
            # 生成最终结果文件
            result["result_file"] = generate_final_markdown(result, output_dir)
        
    finally:
        conn.close()
    
    return result

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="获取全球宏观数据")
    parser.add_argument("--date", "-d", help="目标日期 YYYY-MM-DD，默认今天")
    parser.add_argument("--output", "-o", help="输出目录，用于生成LLM分析文件")
    parser.add_argument("--compact", "-c", action="store_true", help="精简输出，不含历史数据")
    args = parser.parse_args()
    
    data = fetch_global_data(args.date, args.output)
    
    if args.compact:
        # 精简输出
        for key, val in data.get("data", {}).items():
            if "history" in val:
                del val["history"]
    
    # 输出结果
    if args.output:
        print(f"✅ 生成 {len(data.get('temp_files', []))} 个指数分析文件")
        print(f"📄 结果文件: {data.get('result_file')}")
        for f in data.get("temp_files", []):
            print(f"   - {f}")
    else:
        print(json.dumps(data, ensure_ascii=False, indent=2))

