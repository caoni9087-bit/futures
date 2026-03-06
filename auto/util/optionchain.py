import requests
import pandas as pd
import time
from datetime import datetime
import os

# --- 显示设置 ---
pd.set_option('display.max_rows', None)
pd.set_option('display.width', 2000)
pd.set_option('display.float_format', '{:.4f}'.format)


def fetch_and_save_options(target_contract, variety_id, base_url="https://futsseapi.eastmoney.com/list/option/151", save_txt=True, output_dir=None):
    """
    获取指定合约的完整期权链，展示 T型报价并保存。
    """
    # 请求所有核心字段 + Greeks + IV (yhbdl)
    extra_fields = "delta,gamma,vega,theta,rho,yhbdl"
    base_fields = "dm,p,ccl,vol,xqj"

    print(f"🚀 [1/4] 正在从数据源抓取 [{target_contract}] 全量数据...")

    all_data = []
    page_index = 0

    # 2. 分页抓取循环
    while True:
        params = {
            "field": f"{base_fields},{extra_fields}",
            "orderBy": "dm",
            "sort": "asc",
            "pageSize": 100,
            "pageIndex": page_index,
            "variety": variety_id
        }

        try:
            resp = requests.get(base_url, params=params, timeout=5)
            if resp.status_code != 200:
                print(f"❌ 请求失败: HTTP {resp.status_code}")
                break

            data_list = resp.json().get('list', [])
            if not data_list:
                break

            all_data.extend(data_list)

            # 如果不满100条，说明是最后一页
            if len(data_list) < 100:
                break
            page_index += 1
            time.sleep(0.1)  # 防封限速

        except Exception as e:
            print(f"❌ 网络异常: {e}")
            break

    if not all_data:
        print("❌ 未获取到任何数据，请检查网络。")
        return

    # 3. 数据清洗与过滤
    print(f"🔄 [2/4] 数据清洗与 T型重构...")
    df = pd.DataFrame(all_data)

    # 提取标的 (如从 ni2602C100000 提取 ni2602, 从 AG2604C5000 提取 AG2604)
    df['标的'] = df['dm'].str.extract(r'([a-zA-Z]+\d{4}|[a-zA-Z]+\d{3})')

    # 过滤掉非目标月份的数据
    df_target = df[df['标的'].str.upper() == target_contract.upper()].copy()

    if df_target.empty:
        print(f"⚠️ 警告: API 返回了数据，但没有找到 [{target_contract}]。")
        # 尝试模糊匹配，有些品种可能是 AG2406
        print(f"ℹ️ 可用合约包括: {df['标的'].unique()[:10]}...")
        return

    # 字段重命名 (API key -> Readable Name)
    col_map = {
        "dm": "Code",
        "p": "Price",
        "ccl": "OI",
        "vol": "Vol",
        "xqj": "Strike",
        "yhbdl": "IV",
        "delta": "Delta",
        "gamma": "Gamma",
        "vega": "Vega",
        "theta": "Theta",
        "rho": "Rho"
    }
    df_target = df_target.rename(columns=col_map)

    # 数值类型转换
    numeric_cols = ["Price", "Strike", "OI", "Vol", "IV", "Delta", "Gamma", "Vega", "Theta", "Rho"]
    for col in numeric_cols:
        if col in df_target.columns:
            df_target[col] = pd.to_numeric(df_target[col], errors='coerce')

    # 区分 Call 和 Put
    df_target['Type'] = df_target['Code'].apply(lambda x: 'Call' if 'C' in x.upper() else 'Put')

    # 4. 构建 T型报价
    metrics = ['Price', 'OI', 'Vol', 'IV', 'Delta']
    valid_metrics = [m for m in metrics if m in df_target.columns]

    calls = df_target[df_target['Type'] == 'Call'][['Strike'] + valid_metrics].copy()
    puts = df_target[df_target['Type'] == 'Put'][['Strike'] + valid_metrics].copy()

    calls.columns = ['Strike'] + [f"Call_{c}" for c in valid_metrics]
    puts.columns = ['Strike'] + [f"Put_{c}" for c in valid_metrics]

    df_t = pd.merge(calls, puts, on='Strike', how='outer')
    df_t = df_t.sort_values('Strike').reset_index(drop=True)
    df_final = df_t.fillna(0)

    # 排列列顺序
    left_side = [f"Call_{c}" for c in ['Delta', 'IV', 'Vol', 'OI', 'Price']]
    right_side = [f"Put_{c}" for c in ['Price', 'OI', 'Vol', 'IV', 'Delta']]

    left_exist = [c for c in left_side if c in df_final.columns]
    right_exist = [c for c in right_side if c in df_final.columns]

    final_cols = left_exist + ['Strike'] + right_exist
    df_final = df_final[final_cols]

    # --- 输出与保存 ---
    print(f"\n📊 [{target_contract}] T型报价预览 (中间10档):")
    mid = len(df_final) // 2
    print(df_final.iloc[max(0, mid - 5): min(len(df_final), mid + 5)].to_markdown(index=False, floatfmt=".4f"))

    today_str = datetime.now().strftime("%Y%m%d")
    
    # 构建保存路径
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)
        
    if save_txt:
        filename = f"{target_contract}_options_{today_str}.txt"
        file_path = os.path.join(output_dir, filename) if output_dir else filename
        print(f"\n💾 [3/4] 正在保存到 TXT 文件...")
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(f"[{target_contract}] Option Chain - {today_str}\n\n")
                f.write(df_final.to_markdown(index=False, floatfmt=".4f"))
            print(f"✅ [4/4] 成功！脚本已保存至:\n   👉 {os.path.abspath(file_path)}")
        except Exception as e:
            print(f"❌ 保存 TXT 失败: {e}")
    else:
        filename = f"{target_contract}_options_{today_str}.csv"
        file_path = os.path.join(output_dir, filename) if output_dir else filename
        print(f"\n💾 [3/4] 正在保存到 CSV 文件...")
        try:
            df_final.to_csv(file_path, index=False, encoding='utf-8-sig')
            print(f"✅ [4/4] 成功！文件已保存至:\n   👉 {os.path.abspath(file_path)}")
        except Exception as e:
            print(f"❌ 保存 CSV 失败: {e}")

def fetch_and_save_nickel_options(target_contract="ni2602"):
    """
    兼容性函数：获取指定镍合约的完整期权链。
    """
    fetch_and_save_options(target_contract, 10, save_txt=False)


if __name__ == "__main__":
    # 你可以在这里修改你想抓取的合约，比如 ni2603
    fetch_and_save_nickel_options("ni2602")