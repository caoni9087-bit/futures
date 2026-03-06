import argparse
import os
import sys
import subprocess
import json
import shutil
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Step 5a: Specific News Analysis")
    parser.add_argument("--code", required=True, help="Contract Code (e.g. AU)")
    parser.add_argument("--name", help="Contract Name (e.g. Gold)")
    parser.add_argument("--output", required=True, help="Output directory for this contract")
    parser.add_argument("--base-dir", help="Base output directory")
    args = parser.parse_args()
    
    code = args.code
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # External Scraper Path
    # /Users/daniel/Desktop/gy/website-scraper/other-task/eastmoney-task/scrape-eastmoney-futures.js
    external_scraper_path = "/Users/daniel/Desktop/gy/website-scraper/other-task/eastmoney-task/scrape-eastmoney-futures.js"
    
    if not os.path.exists(external_scraper_path):
        print(f"❌ Error: External scraper not found at {external_scraper_path}", file=sys.stderr)
        return

    print(f"🕷️  Running external scraper for {code}...")
    try:
        # The scraper takes symbols as args and --output-dir
        # It creates a subfolder {code} inside output-dir.
        # So we point output-dir to the PARENT of our target contract dir, or we let it create it and then move/flatten.
        # Actually, let's point it to a temp dir inside step5/{code} to avoid nesting confusion.
        temp_scrape_dir = output_dir / "scraped_raw"
        temp_scrape_dir.mkdir(exist_ok=True)
        
        cmd = ["node", external_scraper_path, code, "--output-dir", str(temp_scrape_dir.resolve())]
        # We need to run this from the scraper's directory so it finds its node_modules (patchright)
        scraper_cwd = os.path.dirname(external_scraper_path)
        
        print(f"   Command: {' '.join(cmd)}")
        subprocess.run(cmd, check=True, cwd=scraper_cwd)
        
        # The scraper outputs to: temp_scrape_dir/{code}/...
        # We need to move files to output_dir
        # Structure:
        #   temp_scrape_dir/{code}/news/*.md
        #   temp_scrape_dir/{code}/stock.md
        #   temp_scrape_dir/{code}/blog.md
        
        scraped_content_dir = temp_scrape_dir / code.lower() # External scraper usually uses lowercase
        
        if not scraped_content_dir.exists():
             # Try uppercase if lowercase failed
             scraped_content_dir = temp_scrape_dir / code.upper()
        
        if scraped_content_dir.exists():
            # Move news
            news_src = scraped_content_dir / "news"
            news_dst = output_dir / "news"
            if news_src.exists():
                if news_dst.exists(): shutil.rmtree(news_dst)
                shutil.move(str(news_src), str(news_dst))
                
            # Move stock.md
            stock_src = scraped_content_dir / "stock.md"
            if stock_src.exists():
                shutil.move(str(stock_src), str(output_dir / "stock.md"))
                
            # Move blog.md
            blog_src = scraped_content_dir / "blog.md"
            if blog_src.exists():
                shutil.move(str(blog_src), str(output_dir / "blog.md"))
                
            print(f"✅ Scraped data moved to {output_dir}")
        else:
            print(f"⚠️  Warning: Scraped content dir {scraped_content_dir} not found.")

        # Cleanup temp
        shutil.rmtree(temp_scrape_dir)

    except subprocess.CalledProcessError as e:
        print(f"❌ Scraper failed: {e}", file=sys.stderr)
        return

    # 2. Consolidate for Agent (Create news.json from the markdown files if needed)
    # The external scraper produces MD files. We might want to read them into a JSON for ease of Agent reading, 
    # or just let the Agent read string content.
    # For compatibility with previous logic, let's create a simple JSON summary if possible.
    
    news_dir_final = output_dir / "news"
    news_items = []
    if news_dir_final.exists():
        noisy_phrases = [
            "行情中心", "Source:", "在东方财富看", "专业金融数据", "每日期货龙虎榜",
            "市场一览：", "品种盈亏榜：", "今日商品期货上榜机构", "注：盈亏数据",
            "您可通过点击", "本信息来源于东方财富", "炒股第一步", "来自", "文章来源",
            "一站式开户交易", ">>", "【", "】", "---", "市场成交量为", "持仓量为",
            "市场成交量前十", "亏损第一", "盈利第一", "收盘", "2026-", "*"
        ]

        import re
        for md_file in news_dir_final.glob("*.md"):
            try:
                content = md_file.read_text()
                lines = content.split('\n')
                
                valid_lines = []
                for line in lines:
                    line = line.strip()
                    if not line:
                        continue
                        
                    is_noise = any(noise in line for noise in noisy_phrases)
                    if not is_noise and len(line) > 5:
                        valid_lines.append(line)
                
                if not valid_lines:
                    continue
                    
                core_text = valid_lines[0]
                if len(valid_lines) > 1:
                    core_text += " " + valid_lines[1]
                
                match = re.split(r'[，。！？；,:!?;]', core_text)
                if match and len(match[0]) > 5:
                    new_title = match[0][:30]
                else:
                    new_title = core_text[:30]
                    
                new_content = core_text[:150] + ("..." if len(core_text) > 150 else "")
                
                news_items.append({"title": new_title.strip(), "content": new_content.strip()})
            except Exception as e:
                print(f"Error parsing news {md_file}: {e}", file=sys.stderr)
    
    
    # Save combined JSON
    combined = {"news": news_items, "guba": []} # Guba is in blog.md
    with open(output_dir / "news.json", "w") as f:
        json.dump(combined, f, indent=2, ensure_ascii=False)
        
    print(f"✅ Step 5a News Analysis Prepared for {code}")

if __name__ == "__main__":
    main()
