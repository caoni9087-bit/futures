import os
import sys
import re
import shutil
from datetime import datetime
from util.optionchain import fetch_and_save_options

def main():
    if len(sys.argv) < 2:
        print("Usage: python get_option_quotes.py <contract_code> (e.g. fu2604)")
        sys.exit(1)

    contract_code = sys.argv[1].lower()
    
    # Extract symbol from contract code
    # CZCE uses 3-digit format (e.g., 'sa604'), other exchanges use 4-digit (e.g., 'fu2604')
    match = re.match(r'^([a-zA-Z]+)\d{3,4}$', contract_code)
    if not match:
        print(f"❌ Invalid contract code format: {contract_code}. Expected 'fu2604' (4-digit) or 'sa604' (3-digit for CZCE).")
        sys.exit(1)
        
    symbol = match.group(1)
    
    # Ensure output directory exists
    output_dir = "option_quotes"
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)
        print(f"📁 Created directory: {output_dir}")

    print(f"🔍 Fetching option quotes for {contract_code} (Symbol: {symbol})...")
    
    # util.optionchain.fetch_and_save_options saves the file in the current CWD
    # We will let it save, then move it to the target directory.
    fetch_and_save_options(symbol, contract_code)
    
    # The filename format used in optionchain.py is: {target_contract}_options_{today_str}.csv
    today_str = datetime.now().strftime("%Y%m%d")
    expected_filename = f"{contract_code}_options_{today_str}.csv"
    
    if os.path.exists(expected_filename):
        target_path = os.path.join(output_dir, expected_filename)
        # Move the file to the option_quotes folder
        shutil.move(expected_filename, target_path)
        print(f"\n✅ Success! File moved to: {os.path.abspath(target_path)}")
    else:
        # Check if maybe the script used a different naming convention or failed silently
        print(f"⚠️ Warning: Could not find expected output file {expected_filename} in the current directory.")

if __name__ == "__main__":
    main()
