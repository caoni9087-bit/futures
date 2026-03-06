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

    # 2. Consolidate for Agent (Create news.json from the markdown files)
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
                    if not clean or clean in GENERIC_HEADERS:
                        continue
                    if clean.startswith("> Source:") or clean.startswith("http"):
                        continue
                    if clean.startswith("来自 ") or clean.startswith("202"):
                        continue
                    if clean == "---":
                        continue
                    title = clean[:80]
                    content_start = i + 1
                    break
                
                # Build a content snippet from lines after the title
                snippet_lines = [l.strip() for l in lines[content_start:] if l.strip() and not l.strip().startswith(">") and l.strip() != "---"]
                snippet = "\n".join(snippet_lines[:15])
                if len(snippet) > 800:
                    snippet = snippet[:800]
                
                news_items.append({"title": title, "content": snippet + "..."})
            except:
                pass
    
    # 3. LLM Post-Processing: Generate clean titles and summaries
    if news_items:
        news_items = _llm_clean_news(news_items, code)

    # Save combined JSON
    combined = {"news": news_items, "guba": []}
    with open(output_dir / "news.json", "w") as f:
        json.dump(combined, f, indent=2, ensure_ascii=False)
        
    print(f"✅ Step 5a News Analysis Prepared for {code}")


def _llm_clean_news(raw_items, code):
    """
    Use LLM to generate clean titles and summaries from raw scraped news.
    Filters out ads and promotional content.
    """
    try:
        # Add project root to path for imports
        project_root = Path(__file__).parent.parent.parent
        sys.path.insert(0, str(project_root))
        from util.llm_client import LLMClient
        
        llm = LLMClient()
    except Exception as e:
        print(f"⚠️ LLM client not available, using raw data: {e}", file=sys.stderr)
        return raw_items

    # Build input for LLM — include index so we can match back
    articles = []
    for i, item in enumerate(raw_items):
        articles.append(f"--- Article {i+1} ---\nRaw Title: {item['title']}\nContent: {item['content'][:600]}")

    prompt = f"""以下是关于期货品种 {code} 的多篇新闻原始数据。原始标题可能是广告或无关文字（如"炒股第一步，先开个股票账户"），请根据实际内容重新生成。

要求：
1. 为每篇文章生成一个准确、简洁的标题（基于文章实际内容）
2. 为每篇文章生成1-2句话的摘要
3. 过滤掉纯广告或与期货市场完全无关的文章
4. 返回 JSON 数组格式

返回格式（严格JSON，不要markdown代码块）:
[{{"title": "新标题", "content": "摘要内容"}}]

原始文章:
{chr(10).join(articles)}"""

    try:
        print(f"🤖 Using LLM to clean {len(raw_items)} news items...", file=sys.stderr)
        response = llm.one_chat(prompt, system_prompt="你是一个金融新闻编辑。只输出JSON数组，不要任何其他文字。")
        
        # Parse JSON from response
        # Strip markdown code block if present
        cleaned = response.strip()
        if cleaned.startswith("```"):
            cleaned = cleaned.split("\n", 1)[1]  # Remove first line
            if cleaned.endswith("```"):
                cleaned = cleaned[:-3]
            cleaned = cleaned.strip()

        result = json.loads(cleaned)
        
        if isinstance(result, list) and len(result) > 0:
            print(f"✅ LLM cleaned news: {len(raw_items)} -> {len(result)} items", file=sys.stderr)
            return result
        else:
            print(f"⚠️ LLM returned unexpected format, using raw data", file=sys.stderr)
            return raw_items
            
    except json.JSONDecodeError as e:
        print(f"⚠️ LLM response not valid JSON, using raw data: {e}", file=sys.stderr)
        return raw_items
    except Exception as e:
        print(f"⚠️ LLM cleaning failed, using raw data: {e}", file=sys.stderr)
        return raw_items


if __name__ == "__main__":
    main()
