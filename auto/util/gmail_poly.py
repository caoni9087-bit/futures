#!/usr/bin/env python3
"""
Gmail Polmarket Fetcher
Fetches the latest email matching a query and returns its FULL body text.
Unlike util/gmail.py, this does NOT try to parse Google Alerts.
"""

import sys
import json
import base64
from datetime import datetime
from auto.util.gmail import get_valid_credentials, gmail_api_get, extract_text_from_payload

def fetch_latest_email_body(query: str):
    """
    Fetch the latest email body for a given query.
    """
    # 1. Authenticate
    # 1. Authenticate
    try:
        access_token = get_valid_credentials()
    except Exception as e:
        print(f"❌ Auth Failed: {e}", file=sys.stderr)
        return None

    # 2. Search (Max 1)
    try:
        messages_result = gmail_api_get('messages', access_token, {
            'q': query,
            'maxResults': 1
        })
    except Exception as e:
        print(f"❌ API Search Failed: {e}", file=sys.stderr)
        return None
        
    messages = messages_result.get('messages', [])
    if not messages:
        return None
        
    msg_id = messages[0]['id']
    
    # 3. Fetch Full Content
    try:
        raw_msg = gmail_api_get(f'messages/{msg_id}', access_token, {
            'format': 'full',
            'fields': 'id,internalDate,payload(headers,body,parts)'
        })
        
        headers = {h['name']: h['value'] for h in raw_msg['payload'].get('headers', [])}
        subject = headers.get('Subject', 'No Subject')
        date = headers.get('Date', '')
        
        # Extract full body text
        body_text = extract_text_from_payload(raw_msg['payload'])
        
        # Parse structured data
        analysis = parse_polymarket_content(body_text)
        
        return {
            "id": msg_id,
            "subject": subject,
            "date": date,
            "body": body_text,
            "analysis": analysis
        }
        
    except Exception as e:
        print(f"❌ Fetch Message Failed: {e}", file=sys.stderr)
        return None

def parse_polymarket_content(html_content):
    """
    Parse the HTML email body using BeautifulSoup.
    Target format: Table with rows for events.
    Key Columns: Event (0), Commodity (1), Analysis (3).
    Analysis cconteins styled divs for signals.
    """
    try:
        from bs4 import BeautifulSoup
    except ImportError:
        print("❌ BeautifulSoup not found, skipping HTML parse", file=sys.stderr)
        return {}
        
    soup = BeautifulSoup(html_content, 'html.parser')
    data = {}
    
    # Iterate over table rows
    rows = soup.find_all('tr')
    
    for row in rows:
        cols = row.find_all('td')
        if len(cols) < 4:
            continue
            
        # Column 0: Event Name (e.g. "🔴 What will Gold (GC)...")
        event_text = cols[0].get_text(strip=True)
        # Column 1: Commodity (e.g. "黄金")
        commodity_text = cols[1].get_text(strip=True)
        # Column 3: Analysis (contains divs)
        analysis_cell = cols[3]
        
        # Determine Code based on text in Event or Commodity
        code = None
        if "GC" in event_text or "黄金" in commodity_text:
            code = "GC"
        elif "SI" in event_text or "白银" in commodity_text:
            code = "SI"
        elif "CL" in event_text or "原油" in commodity_text:
            code = "CL"
        elif "HG" in event_text or "铜" in commodity_text:
            code = "HG"
        elif "BTC" in event_text or "Bitcoin" in event_text:
            code = "BTC"
            
        if not code:
            # If no code found, use a generic "Uncategorized" or the commodity name
            # But to be safe for LLM, let's keep it as None or a special key
            # logic: if we want to pass EVERYTHING to LLM, we should store it.
            # let's use the commodity name as key if code is missing, or just add to a "raw_items" list
            pass

        # Extract Signals
        # High Confidence: border-left color #d32f2f
        # Medium Confidence: border-left color #ff9800
        # We can also look for text "高度疑似内幕交易" or "存在异常信号"
        
        signals = []
        strategies = []
        raw_html_snippets = []
        
        divs = analysis_cell.find_all('div', recursive=False)
        for div in divs:
            style = div.get('style', '').lower()
            text = div.get_text(" ", strip=True)
            
            is_high = "#d32f2f" in style or "高度疑似" in text
            is_medium = "#ff9800" in style or "存在异常" in text
            
            if is_high or is_medium:
                # This is a signal block
                # Extract the title (first bold or div matches)
                title_div = div.find('div', style=lambda s: s and 'font-weight:600' in s)
                title = title_div.get_text(strip=True) if title_div else text[:50]
                
                confidence = "High" if is_high else "Medium"
                
                signals.append(f"[{confidence}] {title}")
                
                # Extract strategy/details from list items
                lis = div.find_all('li')
                for li in lis:
                    strategies.append(li.get_text(strip=True))
                    
                raw_html_snippets.append(str(div))
                
        if not signals:
            continue
            
        # Store in data
        # Use code if available, otherwise use commodity name as key (or a UUID)
        # To allow LLM to see everything, we might need a list structure in "data"
        # For backward compatibility, we keep `data` as dict keyed by code, 
        # but we also add an "all_items" list to the return if needed.
        # OR: we just use the name as key if code is missing.
        
        key = code if code else commodity_text
        
        if key not in data:
            data[key] = {
                "name": f"{commodity_text} ({code})" if code else commodity_text,
                "content": "",
                "signals": [],
                "strategies": [],
                "raw_html": []
            }
            
        item = data[key]
        item["signals"].extend(signals)
        item["strategies"].extend(strategies)
        item["raw_html"].extend(raw_html_snippets)
        
    # Format the output "content", "signal", "strategy" strings for the report
    final_data = {}
    for key, item in data.items():
        # Join unique signals
        sigs = "\n".join(set(item["signals"]))
        strats = "\n".join(set(item["strategies"]))
        
        final_data[key] = {
            "name": item["name"],
            "signal": sigs if sigs else "Normal",
            "strategy": strats if strats else "Monitor",
            "content": f"**Signals:**\n{sigs}\n\n**Details:**\n{strats}",
            "raw_items": item # Keep raw data for LLM
        }
        
    return final_data

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("query", help="Gmail search query")
    args = parser.parse_args()
    
    result = fetch_latest_email_body(args.query)
    if result:
        # Try parsing
        parsed = parse_polymarket_content(result.get("body", ""))
        if parsed:
            result["analysis"] = parsed
            
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print("{}", file=sys.stderr)
