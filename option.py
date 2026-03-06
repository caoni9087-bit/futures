#!/usr/bin/env python3
import sys
import re
from auto.util.options_api_config import OPTIONS_API_CONFIG, get_api_config
from auto.util.optionchain import fetch_and_save_options

# Mapping Futures Code to Option Product Name
CODE_TO_NAME = {
    'AU': '沪金', 'AG': '沪银', 'CU': '沪铜', 'AL': '沪铝', 'ZN': '沪锌',
    'PB': '沪铅', 'NI': '沪镍', 'SN': '沪锡', 'RB': '螺纹钢', 'HC': '热卷',
    'SS': '不锈钢', 'SP': '纸浆', 'FU': '燃油', 'BU': '沥青', 'RU': '橡胶',
    'BR': '丁二烯胶', 'AO': '氧化铝', 
    'M': '豆粕', 'Y': '豆油', 'P': '棕榈油', 'C': '玉米', 'CS': '淀粉',
    'I': '铁矿石', 'JD': '鸡蛋', 'LH': '生猪', 'PG': 'LPG', 'PP': '聚丙烯',
    'V': 'PVC', 'L': '塑料', 'EG': '乙二醇', 'EB': '苯乙烯',
    'SR': '白糖', 'CF': '棉花', 'TA': 'PTA', 'MA': '甲醇', 'FG': '玻璃',
    'SA': '纯碱', 'UR': '尿素', 'SF': '硅铁', 'SM': '锰硅', 'AP': '苹果',
    'PK': '花生', 'PX': '对二甲苯', 'SH': '烧碱', 'PF': '短纤', 'CJ': '红枣',
    'SC': '原油',
    'SI': '工业硅', 'LC': '碳酸锂', 'PL': '铂', 'PA': '钯'
}

def main():
    print("=== 期权报价工具 (Interactive Option Tool) ===")
    print("请输入合约代码 (如 AG2604, NI2602)，或输入 'q' 退出。")
    
    while True:
        user_input = input("\n👉 输入合约: ").strip().upper()
        
        if user_input == 'Q':
            print("再见！")
            break
            
        if not user_input:
            continue
            
        # Extract product code (letters)
        match = re.match(r'([A-Z]+)(\d+)', user_input)
        if not match:
            print("❌ 输入格式错误，请使用如 AG2604 的格式。")
            continue
            
        product_code = match.group(1)
        product_name = CODE_TO_NAME.get(product_code)
        
        if not product_name:
            print(f"❌ 找不到合约代码 {product_code} 对应的品种。")
            continue
            
        config = get_api_config(product_name)
        if not config:
            print(f"❌ 找不到品种 {product_name} 的 API 配置。")
            continue
            
        try:
            fetch_and_save_options(
                target_contract=user_input,
                variety_id=config['variety'],
                base_url=config['base_url'],
                save_txt=True,
                output_dir="option_quotes"
            )
        except Exception as e:
            print(f"❌ 运行报错: {e}")

if __name__ == "__main__":
    main()
