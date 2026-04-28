import sys
import os
import shutil
import argparse
import subprocess
import glob
import json
from pathlib import Path
from datetime import datetime

# Add project root to sys.path
SCRIPT_DIR = Path(__file__).parent
PROJECT_ROOT = SCRIPT_DIR.parent
sys.path.insert(0, str(PROJECT_ROOT))

def run_node_script(script_path, since_arg="today"):
    # Ensure cwd is the script's directory so it finds node_modules
    cwd = os.path.dirname(script_path)
    cmd = ["node", os.path.basename(script_path), "--since", since_arg]
    print(f"Executing: {' '.join(cmd)} in {cwd}")
    subprocess.run(cmd, check=True, cwd=cwd)

def find_latest_folder(base_dir, prefix):
    # Find all prefix-YYYY-MM-DD folders
    folders = glob.glob(os.path.join(base_dir, f"{prefix}-*"))
    if not folders:
        return None
    # Sort by modification time (newest first)
    folders.sort(key=os.path.getmtime, reverse=True)
    return folders[0]

def read_content(source_dir):
    # Read all blog-*/content.md
    contents = []
    # Try to sort by blog number
    blog_dirs = glob.glob(os.path.join(source_dir, "blog-*"))
    try:
        blog_dirs.sort(key=lambda x: int(os.path.basename(x).split('-')[1]))
    except:
        blog_dirs.sort()
        
    for blog_dir in blog_dirs:
        content_path = os.path.join(blog_dir, "content.md")
        if os.path.exists(content_path):
            with open(content_path, "r", encoding="utf-8") as f:
                contents.append(f.read())
    return contents

def generate_report(twitter_data, weibo_data, output_file):
    # Create the report with tweets and a placeholder/instruction for Agent Analysis
    content = [
        "# Step 4d: 社交媒体情绪分析",
        "",
        f"**日期**: {datetime.now().strftime('%Y-%m-%d')}",
        f"**推文数量**: {len(twitter_data)}",
        f"**微博数量**: {len(weibo_data)}",
        "",
        "## 🐦 Twitter 推文汇总",
        ""
    ]
    
    if twitter_data:
        for i, text in enumerate(twitter_data, 1):
            content.append(f"### Tweet {i}")
            content.append(text)
            content.append("\n---\n")
    else:
        content.append("(无数据)")

    content.extend([
        "",
        "## 🐉 Weibo 微博汇总",
        ""
    ])

    if weibo_data:
        for i, text in enumerate(weibo_data, 1):
            content.append(f"### Weibo {i}")
            content.append(text)
            content.append("\n---\n")
    else:
        content.append("(无数据)")

    content.append("## 🎯 综合分析 (Agent 分析)")
    content.append("")
    content.append("### 1. 核心观点提取")
    content.append("- ")
    content.append("")
    content.append("### 2. 市场情绪倾向 (Twitter vs Weibo)")
    content.append("- ")
    content.append("")
    content.append("### 3. 潜在交易机会")
    content.append("- ")
    
    with open(output_file, "w", encoding="utf-8") as f:
        f.write("\n".join(content))

def main():
    parser = argparse.ArgumentParser(description="Step 4d: 社交媒体筛选 (Twitter/Weibo)")
    parser.add_argument("-o", "--output", required=True, help="输出目录 (e.g. output/2026MMDD_review)")
    parser.add_argument("--since", default="today", help="抓取起始时间 (默认: today)")
    args = parser.parse_args()
    
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Paths
    twitter_script = "/Users/daniel/Desktop/gy/website-scraper/other-task/twitter-task/scrape-twitter-list.js"
    weibo_script = "/Users/daniel/Desktop/gy/website-scraper/other-task/weibo-task/scrape-weibo-list.js"
    
    twitter_task_dir = os.path.dirname(twitter_script)
    weibo_task_dir = os.path.dirname(weibo_script)
    
    # 1. Run Twitter Scraper
    print("🚀 启动Twitter抓取脚本...", file=sys.stderr)
    try:
        run_node_script(twitter_script, args.since)
    except Exception as e:
        print(f"❌ Twitter抓取失败: {e}", file=sys.stderr)

    # 2. Run Weibo Scraper
    print("🚀 启动Weibo抓取脚本...", file=sys.stderr)
    try:
        run_node_script(weibo_script, args.since)
    except Exception as e:
        print(f"❌ Weibo抓取失败: {e}", file=sys.stderr)

    # 3. Process Data
    twitter_folder = find_latest_folder(twitter_task_dir, "twitter")
    weibo_folder = find_latest_folder(weibo_task_dir, "weibo")
    
    twitter_contents = []
    weibo_contents = []
    
    # Copy Twitter
    if twitter_folder:
        print(f"📂 发现Twitter数据: {twitter_folder}", file=sys.stderr)
        dest = output_dir / "twitter_data"
        if dest.exists(): shutil.rmtree(dest)
        shutil.copytree(twitter_folder, dest)
        twitter_contents = read_content(dest)
    else:
        print("❌ 未找到Twitter数据", file=sys.stderr)

    # Copy Weibo
    if weibo_folder:
        print(f"📂 发现Weibo数据: {weibo_folder}", file=sys.stderr)
        dest = output_dir / "weibo_data"
        if dest.exists(): shutil.rmtree(dest)
        shutil.copytree(weibo_folder, dest)
        weibo_contents = read_content(dest)
    else:
        print("❌ 未找到Weibo数据", file=sys.stderr)

    # 4. Generate Report
    result_file = output_dir / "step_result" / "step4d_result.md"
    result_file.parent.mkdir(parents=True, exist_ok=True)
    
    generate_report(twitter_contents, weibo_contents, result_file)
    print(f"📄 生成报告模板: {result_file}", file=sys.stderr)

    # 5. Save JSON Data (for merge step)
    json_data = {
        "timestamp": datetime.now().isoformat(),
        "step": "4d_social",
        "twitter_count": len(twitter_contents),
        "weibo_count": len(weibo_contents),
        "twitter_data": twitter_contents,
        "weibo_data": weibo_contents,
        "picks": [] # Placeholder for now, or could implement keyword sentiment extraction
    }
    
    # Simple Keyword Extraction for Picks (Optional/Basic)
    keywords = {
        "Bullish": ["看多", "做多", "上涨", "Bullish", "Long"],
        "Bearish": ["看空", "做空", "下跌", "Bearish", "Short"]
    }
    # (Skipping complex extraction to avoid noise, leaving picks empty for manual review integration or future LLM extraction)
    
    json_path = output_dir / "step4d_data.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(json_data, f, indent=2, ensure_ascii=False)
    print(f"📄 生成数据文件: {json_path}", file=sys.stderr)
    
if __name__ == "__main__":
    main()
