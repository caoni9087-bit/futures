#!/usr/bin/env python3
"""
Step 5e: Generate Final Analysis Prompt
Aggregates all JSON data (News, Tech, Option, Poly, Chain) and generates a prompt for the Agent.

Output: prompt.md, analysis.json
"""

import sys
import json
import argparse
from pathlib import Path
from datetime import datetime

def load_json(path):
    if path.exists():
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return {}
    return {}

def main():
    parser = argparse.ArgumentParser(description="Step 5e: Generate Prompt")
    parser.add_argument("--code", required=True, help="Contract Code")
    parser.add_argument("--output", required=True, help="Output directory")
    # Compatibility
    parser.add_argument("--name", help="Ignored")
    parser.add_argument("--base-dir", help="Ignored")
    
    args = parser.parse_args()
    code = args.code.upper()
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"📝 Generating Prompt for {code}...", file=sys.stderr)
    
    # 1. Load Data
    news_data = load_json(output_dir / "news.json")
    tech_data = load_json(output_dir / "tech.json")
    option_data = load_json(output_dir / "option.json")
    poly_data = load_json(output_dir / "poly.json") # Often missing or manual
    chain_data = load_json(output_dir / "chain.json")
    
    # 2. Aggregate
    analysis = {
        "code": code,
        "timestamp": datetime.now().isoformat(),
        "news": news_data,
        "tech": tech_data,
        "option": option_data,
        "chain": chain_data,
    }
    
    # Formatted Chain Data
    global_macro_text = "\n".join([f"- {g['symbol']}: {g['change_percent']}% ({g.get('impact', 'Neutral')})" for g in chain_data.get('global_macro', [])])
    poly_text = "\n".join([f"- {p['title']}: {p['outcome']} ({int(p['probability']*100)}%)" for p in chain_data.get('polymarket', [])])
    
    social = chain_data.get('social', {})
    social_text = "Twitter:\n" + "\n".join([f"  - {t}" for t in social.get('twitter', [])[:3]]) + "\nWeibo:\n" + "\n".join([f"  - {w}" for w in social.get('weibo', [])[:3]])

    lines = [
        f"# {code} Final Analysis Prompt",
        "",
        f"**Date**: {datetime.now().strftime('%Y-%m-%d')}",
        "",
        "## 1. Fundamentals (News & Macro)",
        f"- **Inventory**: {news_data.get('inventory', 'N/A')}",
        f"- **Sentiment**: {news_data.get('sentiment', 'N/A')}",
        "",
        "## 2. Technicals",
        f"- **Price**: {tech_data.get('price', 'N/A')}",
        f"- **Signal**: {tech_data.get('signal', 'N/A')} (Score: {tech_data.get('score', 0)})",
        f"- **Trend**: {tech_data.get('patterns', {}).get('trend', {}).get('trend', 'N/A')}",
        f"- **MACD**: {tech_data.get('patterns', {}).get('macd', {}).get('signal', 'N/A')}",
        "",
        "## 3. Options",
        f"- **IV**: {option_data.get('avg_iv', 'N/A')}%",
        f"- **PCR**: {option_data.get('pcr_oi', 'N/A')}",
        f"- **Signal**: {option_data.get('signal', 'N/A')}",
        "",
        "## 4. Chain & Sector",
        f"- **Resonance**: {chain_data.get('resonance', 'N/A')}",
        f"- **Sectors**: {[s['name'] for s in chain_data.get('sectors', [])]}",
        f"- **Summary**: {chain_data.get('summary_text', 'N/A')}",
        "",
        "## 5. Global Macro Correlation",
        global_macro_text if global_macro_text else "(No significant correlation found)",
        "",
        "## 6. Prediction Market (Polymarket)",
        poly_text if poly_text else "(No direct relevant markets found)",
        "",
        "## 7. Social Sentiment",
        social_text,
        "",
        "---",
        "",
        "## Agent Task",
        "Based on the above data, write the final analysis report `step5_{CODE}_result.md` in Chinese.",
        "Include:",
        "1. **Core Logic**: Synthesize News, Tech, and Option signals.",
        "2. **Conflict Resolution**: How to handle conflicting signals (e.g. Bullish News vs Bearish Tech)?",
        "3. **Final Direction**: Bullish / Bearish / Neutral.",
        "4. **Action Plan**: Entry, Stop Loss, Take Profit targets.",
    ]
    
    # 4. Save
    prompt_path = output_dir / "prompt.md"
    with open(prompt_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
        
    analysis_path = output_dir / "analysis.json"
    with open(analysis_path, "w", encoding="utf-8") as f:
        json.dump(analysis, f, indent=2, ensure_ascii=False)
        
    print(f"✅ Prompt Saved to {prompt_path}")

if __name__ == "__main__":
    main()
