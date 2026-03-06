import json, re, sys, argparse
from pathlib import Path

def extract_poly_insights(code, asset_key, base_dir):
    prompt_file = Path(base_dir) / "step5" / code / "poly_prompt.md"
    if not prompt_file.exists():
        return "暂无相关预测数据"
        
    try:
        text = prompt_file.read_text(encoding="utf-8")
        
        # Extract the JSON block
        json_match = re.search(r"Extracted Market Items:\n(\{.*?\n\})", text, re.DOTALL)
        if not json_match:
            return "暂无预测数据 (未找到JSON数据结构)"
            
        json_str = json_match.group(1)
        data = json.loads(json_str)
        
        if asset_key not in data:
            return "暂无预测数据 (未找到匹配资产)"
            
        raw_html_list = data[asset_key].get("raw_items", {}).get("raw_html", [])
        
        bullish_events = []
        macro_events = []
        other_events = []
        
        for html in raw_html_list:
            # Extract question
            q_match = re.search(r"(?:⚠️|🔴)\s*(.*?)\s*<span", html)
            question = q_match.group(1).strip() if q_match else "未知事件"
            
            # Extract Yes / No
            yes_match = re.search(r"Yes\s*(\d+%)", html)
            no_match = re.search(r"No\s*(\d+%)", html)
            yes_pct = yes_match.group(1) if yes_match else "N/A"
            no_pct = no_match.group(1) if no_match else "N/A"
            
            # Extract large order / imbalance
            large_order = re.search(r"大额(?:挂|卖|买)单:[^<]+", html)
            imbalance = re.search(r"订单失衡[^<]+", html)
            
            extras = []
            if large_order and "阈值" in large_order.group(0):
                extras.append(f"💰 {large_order.group(0).split('(')[0].strip()}")
            if imbalance:
                extras.append(f"⚖️ {imbalance.group(0).strip()}")
            if "高度疑似内幕交易" in html:
                extras.append("<span class='badge bg-danger text-white ms-1'>🚨 高度疑似内幕</span>")
                
            extra_str = f" <br><span class='small text-muted'>{' | '.join(extras)}</span>" if extras else ""
            
            # Determine sentiment / categorization roughly
            q_lower = question.lower()
            if "hit (high)" in q_lower or "settle over" in q_lower or "settle at >" in q_lower or "up" in q_lower:
                icon = "🔥"
                category = "bullish"
            elif "hit (low)" in q_lower or "settle under" in q_lower or "settle at <" in q_lower or "down" in q_lower:
                icon = "🧊"
                category = "bearish"
            elif "war" in q_lower or "election" in q_lower or "interest rate" in q_lower or "ceasefire" in q_lower:
                icon = "🌍"
                category = "macro"
            else:
                icon = "📊"
                category = "other"
                
            # translate basic terms for readability
            q_trans = question.replace("Will", "预测").replace("hit (HIGH)", "突破高点").replace("hit (LOW)", "跌破低点")
            q_trans = q_trans.replace("settle over", "结算价高于").replace("settle at <", "结算价低于").replace("by end of", "截至")
            
            import html as pyhtml
            q_trans = pyhtml.unescape(q_trans)

            entry = f"<li class='mb-2'>{icon} <strong>{q_trans}</strong>：<br> <span class='text-success fw-bold'>看涨(Yes) {yes_pct}</span> / <span class='text-danger fw-bold'>看跌(No) {no_pct}</span>{extra_str}</li>"
            
            if category == "bullish": bullish_events.append(entry)
            elif category == "macro": macro_events.append(entry)
            elif category == "bearish": other_events.append(entry)
            else: other_events.append(entry)
            
        # Format explicitly
        lines = []
        if bullish_events:
            lines.append("<div class='mb-2 text-primary fw-bold'><i class='bi bi-arrow-up-right-circle'></i> 向上突破预期 (Bullish Targets)</div>")
            lines.append("<ul class='list-unstyled ms-3'>" + "".join(bullish_events) + "</ul>")
        if other_events:
            lines.append("<div class='mb-2 text-danger fw-bold mt-2'><i class='bi bi-arrow-down-right-circle'></i> 向下突破或其他预测 (Bearish/Other)</div>")
            lines.append("<ul class='list-unstyled ms-3'>" + "".join(other_events) + "</ul>")
        if macro_events:
            lines.append("<div class='mb-2 text-warning fw-bold mt-2'><i class='bi bi-globe'></i> 宏观地缘事件 (Macro/Geopolitics)</div>")
            lines.append("<ul class='list-unstyled ms-3'>" + "".join(macro_events) + "</ul>")
            
        return "".join(lines) if lines else "<div class='text-muted'>没有提取到明确的置信度预测结论。</div>"

    except Exception as e:
        import traceback
        return f"数据解析异常: {e}\n\n{traceback.format_exc()}"

def generate_poly_markdown(code, content, base_dir):
    result_dir = Path(base_dir) / "step_result"
    result_dir.mkdir(parents=True, exist_ok=True)
    filename = result_dir / f"step5d_{code}_poly_result.md"
    md_content = f"<div class='poly-insights'>\n{content}\n</div>"
    filename.write_text(md_content, encoding="utf-8")
    print(f"Wrote {filename}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Parse Polymarket data for dashboard")
    parser.add_argument("--dir", required=True, help="Output directory (e.g. output/20260304_review)")
    args = parser.parse_args()

    goods_map = {
        'SC': 'CL',
        'AG': 'SI',
        'LC': 'HG',
        'PS': 'ZC',
        'FU': 'CL'  # FU might proxy CL in polymarket
    }
    
    for code, asset in goods_map.items():
        print(f"Parsing Poly for {code} ({asset})...")
        html_insight = extract_poly_insights(code, asset, args.dir)
        generate_poly_markdown(code, html_insight, args.dir)

