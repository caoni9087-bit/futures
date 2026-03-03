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
    # /Users/daniel/Desktop/gy/article-generator/other-task/eastmoney-task/scrape-eastmoney-futures.js
    external_scraper_path = "/Users/daniel/Desktop/gy/article-generator/other-task/eastmoney-task/scrape-eastmoney-futures.js"
    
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
    # Generic headers to skip when looking for a real title
    GENERIC_HEADERS = {"行情中心", "行情", "资讯", "新闻", "首页", ""}
    
    if news_dir_final.exists():
        for md_file in news_dir_final.glob("*.md"):
            try:
                content = md_file.read_text()
                lines = content.split('\n')
                
                # Find a meaningful title: skip generic page headers
                title = "Unknown"
                content_start = 0
                for i, line in enumerate(lines):
                    clean = line.lstrip("#").strip().strip("*").strip()
                    # Skip empty lines, generic headers, source/date metadata
                    if not clean or clean in GENERIC_HEADERS:
                        continue
                    if clean.startswith("> Source:") or clean.startswith("http"):
                        continue
                    if clean.startswith("来自 ") or clean.startswith("202"):
                        continue
                    if clean == "---":
                        continue
                    # Found a meaningful title
                    title = clean[:80]
                    content_start = i + 1
                    break
                
                # Build a content snippet from lines after the title
                snippet_lines = [l.strip() for l in lines[content_start:] if l.strip() and not l.strip().startswith(">") and l.strip() != "---"]
                snippet = "\n".join(snippet_lines[:10])
                if len(snippet) > 500:
                    snippet = snippet[:500]
                
                news_items.append({"title": title, "content": snippet + "..."})
            except:
                pass
    
    # Save combined JSON
    combined = {"news": news_items, "guba": []} # Guba is in blog.md
    with open(output_dir / "news.json", "w") as f:
        json.dump(combined, f, indent=2, ensure_ascii=False)
        
    print(f"✅ Step 5a News Analysis Prepared for {code}")

if __name__ == "__main__":
    main()
