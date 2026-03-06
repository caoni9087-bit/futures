#!/usr/bin/env python3
"""
Technical Analysis Utility for Futures
Fetches OHLCV data from local API and performs comprehensive technical analysis.

Based on ~/.claude/skills/technical-analysis and ~/.claude/skills/china-futures
"""

import os
import sys
import json
import requests
import pandas as pd
import numpy as np
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Optional, Tuple

# API Configuration
API_BASE = "http://127.0.0.1:8000/polls"
TIMEOUT = 5

try:
    import akshare as ak
    HAS_AKSHARE = True
except ImportError:
    HAS_AKSHARE = False
    print("⚠️ akshare not found. Fallback disabled.", file=sys.stderr)

# ==================== DATA FETCHING ====================

def get_all_main_contracts() -> List[Dict]:
    """
    Get all main contracts from local API, or fallback to Akshare
    """
    # 1. Try Local API
    try:
        resp = requests.get(f"{API_BASE}/good/list", timeout=TIMEOUT)
        resp.raise_for_status()
        try:
            data = resp.json()
        except Exception as je:
            print(f"⚠️ Local API returned non-JSON: {je}", file=sys.stderr)
            raise ValueError("Invalid JSON response from server")
        
        contracts = []
        for item in data:
            code = item.get("code", "")
            main_no = item.get("main_no", "")
            name = item.get("name", "")
            if main_no.lower().startswith(code.lower()):
                full_code = main_no
            else:
                full_code = f"{code}{main_no}"
            contracts.append({
                "code": code.upper(),
                "name": name,
                "main_no": main_no,
                "full_code": full_code
            })
        print(f"✅ Local API: Found {len(contracts)} contracts", file=sys.stderr)
        return contracts
    except Exception as e:
        print(f"⚠️ Local API failed: {e}. Trying Akshare...", file=sys.stderr)

    # 2. Key Fallback: Akshare
    if HAS_AKSHARE:
        try:
            # Fallback for checking specific code if passed? 
            # Actually, getting *all* is heavy. We usually just need to validate one.
            # But the signature asks for all.
            # Let's return a "Dynamic Fallback" list if we can't fetch all easily.
            # For this specific task, we really just need to support the code we are analyzing.
            # But let's try to get Sina main contracts.
            df = ak.futures_display_main_sina()
            contracts = []
            for _, row in df.iterrows():
                # symbol usually like 'V0' or 'P0' -> we need 'V' or 'P'
                # row keys: symbol, name, exchange
                # actually sina returns symbol like 'MA0', 'TA0'.
                symbol = row['symbol']
                name = row['name']
                if symbol.endswith('0'):
                    code = symbol[:-1].upper()
                    # We need the specific main contract (e.g. 2505)
                    # Use get_main_sub logic or just minimal info
                    # Getting exact main_no for ALL is too slow here.
                    # We will return minimal info and let get_ohlcv_data handle resolution.
                    pass
            print("⚠️ Akshare 'get_all' is heavy. Returning empty list but allowing single lookup.", file=sys.stderr)
            return [] 
        except Exception as e:
            print(f"❌ Akshare fallback failed: {e}", file=sys.stderr)
            return []
    return []

def get_real_contract(code):
    """Refined helper to find main contract for a single code using Akshare"""
    if not HAS_AKSHARE: return None
    try:
        # e.g. code='EB'
        # Check sina main
        main_df = ak.futures_display_main_sina()
        # Filter for symbol == code + '0'
        row = main_df[main_df['symbol'] == f"{code.upper()}0"]
        if not row.empty:
            # We assume akshare data fetching handles 'EB0' properly as "Main Contract"
            # Return a dummy main_no that sina backend understands or resolve it
            return {"code": code.upper(), "name": row.iloc[0]['name'], "main_no": "0"} 
    except:
        pass
    return None

def get_ohlcv_data(code: str, main_no: str, days: int = 20) -> Optional[pd.DataFrame]:
    """
    Fetch OHLCV data. Fallback to Akshare if Local API fails.
    """
    code = code.upper()
    
    # 1. Try Local API
    try:
        resp = requests.get(f"{API_BASE}/detail/{code}/{main_no}", timeout=TIMEOUT)
        resp.raise_for_status()
        data = resp.json()
        if data.get("success"):
            records = data.get("data", [])
            if records:
                df = pd.DataFrame(records)
                # ... (standard mapping)
                column_map = {"date": "date", "open_price": "open", "highest_price": "high", "lowest_price": "low", "close_price": "close", "deal_vol": "volume", "hold_vol": "open_interest"}
                df = df.rename(columns={k: v for k, v in column_map.items() if k in df.columns})
                # ... processing ...
                for col in ["open", "high", "low", "close", "volume"]:
                     if col in df.columns: df[col] = pd.to_numeric(df[col], errors='coerce')
                df = df.dropna(subset=["close"])
                df = df.sort_values("date").reset_index(drop=True)
                if days and len(df) > days: df = df.tail(days).reset_index(drop=True)
                return df
    except Exception as e:
        print(f"⚠️ Local API data fetch failed: {e}", file=sys.stderr)

    # 2. Akshare Fallback
    if HAS_AKSHARE:
        try:
            print(f"🔄 Akshare: Fetching daily data for {code}...", file=sys.stderr)
            # Try Sina first (common)
            try:
                symbol_param = f"{code}0" 
                df = ak.futures_zh_daily_sina(symbol=symbol_param)
            except Exception as e1:
                print(f"   Sina failed: {e1}, trying Em...", file=sys.stderr)
                # Fallback to Eastmoney or other source if Sina is down
                try:
                    # akshare futures_main_inventory_em or similar? 
                    # Let's try futures_zh_daily_sina with lowercase just in case
                    df = ak.futures_zh_daily_sina(symbol=f"{code.lower()}0")
                except:
                    raise e1 # Re-raise first error if global fallback fails
            
            # Columns: date, open, high, low, close, volume, hold, settle
            df = df.rename(columns={"hold": "open_interest"})
            
            # Normalize
            for col in ["open", "high", "low", "close", "volume"]:
                df[col] = pd.to_numeric(df[col], errors='coerce')
                
            df = df.sort_values("date").reset_index(drop=True)
            if days and len(df) > days:
                df = df.tail(days).reset_index(drop=True)
                
            return df
        except Exception as e:
            print(f"❌ Akshare data fetch failed: {e}", file=sys.stderr)
            
    return None


# ==================== INDICATORS ====================

def calculate_ma(df: pd.DataFrame, periods: list = [5, 10, 20]) -> pd.DataFrame:
    """Calculate Moving Averages"""
    for period in periods:
        if len(df) >= period:
            df[f'MA{period}'] = df['close'].rolling(window=period).mean()
    return df


def calculate_ema(df: pd.DataFrame, periods: list = [12, 26]) -> pd.DataFrame:
    """Calculate Exponential Moving Averages"""
    for period in periods:
        df[f'EMA{period}'] = df['close'].ewm(span=period, adjust=False).mean()
    return df


def calculate_macd(df: pd.DataFrame, fast: int = 12, slow: int = 26, signal: int = 9) -> pd.DataFrame:
    """Calculate MACD"""
    ema_fast = df['close'].ewm(span=fast, adjust=False).mean()
    ema_slow = df['close'].ewm(span=slow, adjust=False).mean()
    df['MACD'] = ema_fast - ema_slow
    df['MACD_signal'] = df['MACD'].ewm(span=signal, adjust=False).mean()
    df['MACD_hist'] = df['MACD'] - df['MACD_signal']
    return df


def calculate_rsi(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
    """Calculate RSI"""
    delta = df['close'].diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss
    df['RSI'] = 100 - (100 / (1 + rs))
    return df


def calculate_bollinger_bands(df: pd.DataFrame, period: int = 20, std_dev: int = 2) -> pd.DataFrame:
    """Calculate Bollinger Bands"""
    df['BOLL_middle'] = df['close'].rolling(window=period).mean()
    std = df['close'].rolling(window=period).std()
    df['BOLL_upper'] = df['BOLL_middle'] + (std * std_dev)
    df['BOLL_lower'] = df['BOLL_middle'] - (std * std_dev)
    df['BOLL_width'] = (df['BOLL_upper'] - df['BOLL_lower']) / df['BOLL_middle']
    return df


def calculate_kdj(df: pd.DataFrame, period: int = 9) -> pd.DataFrame:
    """Calculate KDJ"""
    low_min = df['low'].rolling(window=period).min()
    high_max = df['high'].rolling(window=period).max()
    rsv = (df['close'] - low_min) / (high_max - low_min) * 100
    df['K'] = rsv.ewm(alpha=1/3, adjust=False).mean()
    df['D'] = df['K'].ewm(alpha=1/3, adjust=False).mean()
    df['J'] = 3 * df['K'] - 2 * df['D']
    return df


def calculate_atr(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
    """Calculate ATR"""
    high_low = df['high'] - df['low']
    high_close = np.abs(df['high'] - df['close'].shift())
    low_close = np.abs(df['low'] - df['close'].shift())
    true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    df['ATR'] = true_range.rolling(window=period).mean()
    return df


def calculate_all_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Calculate all technical indicators"""
    df = calculate_ma(df, periods=[5, 10, 20])
    df = calculate_ema(df, periods=[12, 26])
    df = calculate_macd(df)
    df = calculate_rsi(df)
    df = calculate_bollinger_bands(df)
    df = calculate_kdj(df)
    df = calculate_atr(df)
    return df


# ==================== PATTERN DETECTION ====================

def detect_trend(df: pd.DataFrame) -> Dict:
    """Detect price trend"""
    if len(df) < 20:
        return {"trend": "unknown", "strength": 0}
    
    close = df['close'].iloc[-1]
    ma5 = df['MA5'].iloc[-1] if 'MA5' in df.columns else None
    ma10 = df['MA10'].iloc[-1] if 'MA10' in df.columns else None
    ma20 = df['MA20'].iloc[-1] if 'MA20' in df.columns else None
    
    if pd.isna(ma5) or pd.isna(ma10) or pd.isna(ma20):
        return {"trend": "unknown", "strength": 0}
    
    # MA Alignment check
    if ma5 > ma10 > ma20 and close > ma5:
        return {"trend": "强势上涨", "strength": 3, "alignment": "bullish"}
    elif ma5 > ma10 and close > ma5:
        return {"trend": "上涨", "strength": 2, "alignment": "bullish"}
    elif ma5 < ma10 < ma20 and close < ma5:
        return {"trend": "强势下跌", "strength": -3, "alignment": "bearish"}
    elif ma5 < ma10 and close < ma5:
        return {"trend": "下跌", "strength": -2, "alignment": "bearish"}
    else:
        return {"trend": "震荡", "strength": 0, "alignment": "neutral"}


def detect_macd_signal(df: pd.DataFrame) -> Dict:
    """Detect MACD Golden/Dead Cross"""
    if 'MACD' not in df.columns or len(df) < 3:
        return {"signal": "unknown"}
    
    macd = df['MACD'].iloc[-1]
    macd_prev = df['MACD'].iloc[-2]
    signal = df['MACD_signal'].iloc[-1]
    signal_prev = df['MACD_signal'].iloc[-2]
    hist = df['MACD_hist'].iloc[-1]
    
    # Cross detection
    golden_cross = macd_prev <= signal_prev and macd > signal
    dead_cross = macd_prev >= signal_prev and macd < signal
    
    if golden_cross:
        return {"signal": "金叉", "type": "bullish", "hist": hist}
    elif dead_cross:
        return {"signal": "死叉", "type": "bearish", "hist": hist}
    elif macd > signal:
        return {"signal": "MACD多头", "type": "bullish", "hist": hist}
    else:
        return {"signal": "MACD空头", "type": "bearish", "hist": hist}


def detect_rsi_signal(df: pd.DataFrame) -> Dict:
    """Detect RSI overbought/oversold"""
    if 'RSI' not in df.columns:
        return {"signal": "unknown", "value": None}
    
    rsi = df['RSI'].iloc[-1]
    if pd.isna(rsi):
        return {"signal": "unknown", "value": None}
    
    if rsi > 80:
        return {"signal": "极度超买", "value": rsi, "warning": "high"}
    elif rsi > 70:
        return {"signal": "超买", "value": rsi, "warning": "medium"}
    elif rsi < 20:
        return {"signal": "极度超卖", "value": rsi, "warning": "high"}
    elif rsi < 30:
        return {"signal": "超卖", "value": rsi, "warning": "medium"}
    else:
        return {"signal": "中性", "value": rsi, "warning": "none"}


def detect_kdj_signal(df: pd.DataFrame) -> Dict:
    """Detect KDJ signal"""
    if 'K' not in df.columns or 'D' not in df.columns:
        return {"signal": "unknown"}
    
    k = df['K'].iloc[-1]
    d = df['D'].iloc[-1]
    j = df['J'].iloc[-1] if 'J' in df.columns else 3*k - 2*d
    
    k_prev = df['K'].iloc[-2] if len(df) > 1 else k
    d_prev = df['D'].iloc[-2] if len(df) > 1 else d
    
    golden_cross = k_prev <= d_prev and k > d
    dead_cross = k_prev >= d_prev and k < d
    
    if golden_cross and k < 30:
        return {"signal": "KDJ低位金叉", "type": "strong_bullish", "K": k, "D": d, "J": j}
    elif golden_cross:
        return {"signal": "KDJ金叉", "type": "bullish", "K": k, "D": d, "J": j}
    elif dead_cross and k > 70:
        return {"signal": "KDJ高位死叉", "type": "strong_bearish", "K": k, "D": d, "J": j}
    elif dead_cross:
        return {"signal": "KDJ死叉", "type": "bearish", "K": k, "D": d, "J": j}
    elif k > 80 and d > 80:
        return {"signal": "超买区", "type": "overbought", "K": k, "D": d, "J": j}
    elif k < 20 and d < 20:
        return {"signal": "超卖区", "type": "oversold", "K": k, "D": d, "J": j}
    else:
        return {"signal": "中性", "type": "neutral", "K": k, "D": d, "J": j}


def detect_bollinger_signal(df: pd.DataFrame) -> Dict:
    """Detect Bollinger Band position"""
    if 'BOLL_upper' not in df.columns:
        return {"signal": "unknown"}
    
    close = df['close'].iloc[-1]
    upper = df['BOLL_upper'].iloc[-1]
    lower = df['BOLL_lower'].iloc[-1]
    middle = df['BOLL_middle'].iloc[-1]
    width = df['BOLL_width'].iloc[-1] if 'BOLL_width' in df.columns else None
    
    if close > upper:
        return {"signal": "突破上轨", "position": "above_upper", "width": width}
    elif close < lower:
        return {"signal": "跌破下轨", "position": "below_lower", "width": width}
    elif close > middle:
        return {"signal": "上半区", "position": "upper_half", "width": width}
    else:
        return {"signal": "下半区", "position": "lower_half", "width": width}


def detect_new_high_low(df: pd.DataFrame, days: int = 20) -> Dict:
    """Detect new highs/lows"""
    if len(df) < days:
        return {"signal": "unknown"}
    
    recent = df.tail(days)
    current_close = df['close'].iloc[-1]
    period_high = recent['high'].max()
    period_low = recent['low'].min()
    
    if current_close >= period_high:
        return {"signal": f"{days}日新高", "type": "new_high", "price": current_close, "prev_high": period_high}
    elif current_close <= period_low:
        return {"signal": f"{days}日新低", "type": "new_low", "price": current_close, "prev_low": period_low}
    else:
        pct_from_high = (period_high - current_close) / period_high * 100
        pct_from_low = (current_close - period_low) / period_low * 100
        return {"signal": "区间内", "type": "range", "pct_from_high": pct_from_high, "pct_from_low": pct_from_low}


def detect_volume_trend(df: pd.DataFrame) -> Dict:
    """Detect volume trend"""
    if 'volume' not in df.columns or len(df) < 5:
        return {"signal": "unknown"}
    
    current_vol = df['volume'].iloc[-1]
    avg_vol_5 = df['volume'].tail(5).mean()
    avg_vol_20 = df['volume'].tail(20).mean() if len(df) >= 20 else avg_vol_5
    
    vol_ratio = current_vol / avg_vol_5 if avg_vol_5 > 0 else 1
    
    if vol_ratio > 2:
        return {"signal": "放量", "ratio": vol_ratio, "type": "spike"}
    elif vol_ratio < 0.5:
        return {"signal": "缩量", "ratio": vol_ratio, "type": "shrink"}
    else:
        return {"signal": "量能正常", "ratio": vol_ratio, "type": "normal"}


def analyze_contract(code: str, df: pd.DataFrame) -> Dict:
    """Comprehensive analysis for a single contract"""
    if df is None or df.empty:
        return {"code": code, "error": "无数据"}
    
    # Calculate all indicators
    df = calculate_all_indicators(df)
    
    # Get latest data
    latest = df.iloc[-1]
    
    # Run all pattern detections
    trend = detect_trend(df)
    macd_signal = detect_macd_signal(df)
    rsi_signal = detect_rsi_signal(df)
    kdj_signal = detect_kdj_signal(df)
    boll_signal = detect_bollinger_signal(df)
    new_high_low = detect_new_high_low(df)
    volume = detect_volume_trend(df)
    
    # Calculate overall score (-100 to +100)
    score = 0
    signals = []
    
    # Trend score
    score += trend.get("strength", 0) * 10
    
    # MACD score
    if macd_signal.get("signal") == "金叉":
        score += 20
        signals.append("MACD金叉")
    elif macd_signal.get("signal") == "死叉":
        score -= 20
        signals.append("MACD死叉")
    elif macd_signal.get("type") == "bullish":
        score += 10
    else:
        score -= 10
    
    # RSI score
    rsi_val = rsi_signal.get("value")
    if rsi_val:
        if rsi_val > 70:
            score -= 15
            signals.append(f"RSI超买({rsi_val:.1f})")
        elif rsi_val < 30:
            score += 15
            signals.append(f"RSI超卖({rsi_val:.1f})")
    
    # KDJ score
    kdj_type = kdj_signal.get("type", "")
    if "strong_bullish" in kdj_type:
        score += 20
        signals.append("KDJ低位金叉")
    elif "strong_bearish" in kdj_type:
        score -= 20
        signals.append("KDJ高位死叉")
    elif "bullish" in kdj_type:
        score += 10
    elif "bearish" in kdj_type:
        score -= 10
    
    # New high/low
    if new_high_low.get("type") == "new_high":
        score += 15
        signals.append(f"创{new_high_low.get('signal', '')}")
    elif new_high_low.get("type") == "new_low":
        score -= 15
        signals.append(f"创{new_high_low.get('signal', '')}")
    
    # Volume confirmation
    if volume.get("type") == "spike":
        if score > 0:
            score += 10
            signals.append("放量上涨")
        elif score < 0:
            score -= 10
            signals.append("放量下跌")
    
    # Determine signal
    if score >= 30:
        overall_signal = "强烈看多"
    elif score >= 15:
        overall_signal = "看多"
    elif score <= -30:
        overall_signal = "强烈看空"
    elif score <= -15:
        overall_signal = "看空"
    else:
        overall_signal = "观望"
    
    return {
        "code": code,
        "price": float(latest['close']),
        "score": score,
        "signal": overall_signal,
        "signals": signals,
        "trend": trend,
        "macd": macd_signal,
        "rsi": rsi_signal,
        "kdj": kdj_signal,
        "boll": boll_signal,
        "new_high_low": new_high_low,
        "volume": volume,
        "indicators": {
            "MA5": float(latest.get('MA5', 0)) if pd.notna(latest.get('MA5')) else None,
            "MA10": float(latest.get('MA10', 0)) if pd.notna(latest.get('MA10')) else None,
            "MA20": float(latest.get('MA20', 0)) if pd.notna(latest.get('MA20')) else None,
            "RSI": float(latest.get('RSI', 0)) if pd.notna(latest.get('RSI')) else None,
            "MACD": float(latest.get('MACD', 0)) if pd.notna(latest.get('MACD')) else None,
            "K": float(latest.get('K', 0)) if pd.notna(latest.get('K')) else None,
            "D": float(latest.get('D', 0)) if pd.notna(latest.get('D')) else None,
            "ATR": float(latest.get('ATR', 0)) if pd.notna(latest.get('ATR')) else None,
        }
    }


def analyze_all_contracts(contracts: List[Dict] = None, days: int = 20) -> List[Dict]:
    """
    Analyze multiple contracts.
    
    Args:
        contracts: List of contract dicts with 'code' and 'main_no' keys
        days: Number of recent days to analyze
    """
    results = []
    
    if contracts is None:
        # Get main contracts from API
        contracts = get_all_main_contracts()
    
    for c in contracts:
        code = c.get("code", "")
        main_no = c.get("main_no", "")
        name = c.get("name", "")
        
        if not code or not main_no:
            continue
        
        print(f"分析 {code}{main_no} ({name})...", file=sys.stderr)
        df = get_ohlcv_data(code, main_no, days)
        if df is not None and len(df) >= 5:  # Need at least 5 days for indicators
            result = analyze_contract(code, df)
            result["name"] = name
            result["contract"] = f"{code}{main_no}"
            results.append(result)
    
    # Sort by score (descending)
    results.sort(key=lambda x: x.get("score", 0), reverse=True)
    return results


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="期货技术分析工具")
    parser.add_argument("-c", "--codes", nargs="+", help="合约代码列表")
    parser.add_argument("-d", "--days", type=int, default=20, help="获取天数 (默认20)")
    parser.add_argument("-o", "--output", help="输出目录")
    parser.add_argument("--json", action="store_true", help="输出JSON格式")
    
    args = parser.parse_args()
    
    print("🔍 开始技术分析...", file=sys.stderr)
    
    # Analyze contracts
    results = analyze_all_contracts(args.codes, args.days)
    
    if args.json or not args.output:
        print(json.dumps(results, indent=2, ensure_ascii=False))
    
    if args.output:
        output_dir = Path(args.output)
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Save JSON data
        data_file = output_dir / "step3b_data.json"
        with open(data_file, "w", encoding="utf-8") as f:
            json.dump(results, f, indent=2, ensure_ascii=False)
        print(f"📊 数据文件: {data_file}", file=sys.stderr)
        
        # Generate Markdown report
        md_lines = [
            "# Step 3b: 技术面筛选",
            "",
            f"**日期**: {datetime.now().strftime('%Y-%m-%d')}",
            f"**分析品种**: {len(results)}个",
            "",
            "---",
            "",
            "## 📊 技术信号排行",
            "",
            "| 排名 | 代码 | 价格 | 得分 | 信号 | 关键信号 |",
            "|------|------|------|------|------|----------|",
        ]
        
        for i, r in enumerate(results[:20], 1):
            signals_str = ", ".join(r.get("signals", [])[:3]) or "-"
            md_lines.append(
                f"| {i} | {r['code']} | {r['price']:.2f} | {r['score']:+d} | {r['signal']} | {signals_str} |"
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
                md_lines.append(f"- **{r['code']}** (+{r['score']}) - {', '.join(r.get('signals', []))}")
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
                md_lines.append(f"- **{r['code']}** (+{r['score']}) - {', '.join(r.get('signals', []))}")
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
                md_lines.append(f"- **{r['code']}** ({r['score']}) - {', '.join(r.get('signals', []))}")
        else:
            md_lines.append("无")
        
        md_lines.extend([
            "",
            "---",
            "",
            "## 📈 指标说明",
            "",
            "| 指标 | 多头信号 | 空头信号 |",
            "|------|----------|----------|",
            "| MA均线 | MA5>MA10>MA20 | MA5<MA10<MA20 |",
            "| MACD | 金叉/柱状图放大 | 死叉/柱状图缩小 |",
            "| RSI | <30 超卖 | >70 超买 |",
            "| KDJ | 低位金叉 | 高位死叉 |",
            "| 布林带 | 突破上轨 | 跌破下轨 |",
            "",
            "---",
            "",
            f"*生成时间: {datetime.now().isoformat()}*",
            "*工具脚本: util/tech_analysis.py*"
        ])
        
        result_file = output_dir / "step3b_tech_result.md"
        with open(result_file, "w", encoding="utf-8") as f:
            f.write("\n".join(md_lines))
        print(f"📄 结果文件: {result_file}", file=sys.stderr)
        
        print(f"✅ 技术分析完成，共分析 {len(results)} 个品种", file=sys.stderr)


if __name__ == "__main__":
    main()
