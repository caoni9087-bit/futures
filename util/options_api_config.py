# 期权 API 配置 (Options API Configuration)
# Generated from eastmoney.com options market page

# Symbol to Chinese name mapping (symbol is case-insensitive)
SYMBOL_TO_NAME = {
    # SHFE
    'cu': '沪铜', 'ru': '橡胶', 'au': '沪金', 'al': '沪铝', 'zn': '沪锌',
    'rb': '螺纹钢', 'ag': '沪银', 'br': '丁二烯胶', 'pb': '沪铅', 'ni': '沪镍',
    'sn': '沪锡', 'ao': '氧化铝', 'zal': '铸造铝', 'gpp': '胶版纸',
    'fu': '燃油', 'bu': '沥青', 'sp': '纸浆',
    # DCE
    'm': '豆粕', 'c': '玉米', 'i': '铁矿石', 'pg': 'LPG', 'pp': '聚丙烯',
    'v': 'PVC', 'l': '塑料', 'p': '棕榈油', 'a': '豆一', 'b': '豆二',
    'y': '豆油', 'eg': '乙二醇', 'eb': '苯乙烯', 'jd': '鸡蛋',
    'cs': '淀粉', 'lh': '生猪', 'lg': '原木', 'cb': '纯苯', 'jm': '焦煤',
    # CZCE
    'sr': '白糖', 'cf': '棉花', 'ma': '甲醇', 'ta': 'PTA', 'rm': '菜粕',
    'zc': '动力煤', 'oi': '菜油', 'pk': '花生', 'px': '对二甲苯', 'sh': '烧碱',
    'sf': '硅铁', 'sm': '锰硅', 'ap': '苹果', 'ur': '尿素', 'sa': '纯碱',
    'pf': '短纤', 'fg': '玻璃', 'cj': '红枣', 'pr': '瓶片', 'prp': '丙烯',
    # INE
    'sc': '原油',
    # GFEX
    'si': '工业硅', 'lc': '碳酸锂', 'pc': '多晶硅', 'pt': '铂', 'pd': '钯',
    # CFFEX
    'if': '沪深300', 'im': '中证1000', 'ih': '上证50',
}

OPTIONS_API_CONFIG = {
    # 上期所 (SHFE)
    151: {
        'exchange': '上期所 (SHFE)',
        'base_url': 'https://futsseapi.eastmoney.com/list/option/151',
        'products': {
            '沪铜': 1,
            '橡胶': 2,
            '沪金': 3,
            '沪铝': 4,
            '沪锌': 5,
            '螺纹钢': 6,
            '沪银': 7,
            '丁二烯胶': 8,
            '沪铅': 9,
            '沪镍': 10,
            '沪锡': 11,
            '氧化铝': 12,
            '铸造铝': 13,
            '胶版纸': 14,
            '燃油': 15,
            '沥青': 16,
            '纸浆': 17,
        }
    },
    # 大商所 (DCE)
    140: {
        'exchange': '大商所 (DCE)',
        'base_url': 'https://futsseapi.eastmoney.com/list/option/140',
        'products': {
            '豆粕': 1,
            '玉米': 2,
            '铁矿石': 3,
            'LPG': 4,
            '聚丙烯': 5,
            'PVC': 6,
            '塑料': 7,
            '棕榈油': 8,
            '豆一': 9,
            '豆二': 10,
            '豆油': 11,
            '乙二醇': 12,
            '苯乙烯': 13,
            '鸡蛋': 14,
            '淀粉': 15,
            '生猪': 16,
            '原木': 17,
            '纯苯': 18,
            '焦煤': 19,
        }
    },
    # 郑商所 (CZCE)
    141: {
        'exchange': '郑商所 (CZCE)',
        'base_url': 'https://futsseapi.eastmoney.com/list/option/141',
        'products': {
            '白糖': 1,
            '棉花': 2,
            '甲醇': 3,
            'PTA': 4,
            '菜粕': 5,
            '动力煤': 6,
            '菜油': 7,
            '花生': 8,
            '对二甲苯': 9,
            '烧碱': 10,
            '硅铁': 11,
            '锰硅': 12,
            '苹果': 13,
            '尿素': 14,
            '纯碱': 15,
            '短纤': 16,
            '玻璃': 17,
            '红枣': 18,
            '瓶片': 19,
            '丙烯': 20,
        }
    },
    # 上期能源 (INE)
    163: {
        'exchange': '上期能源 (INE)',
        'base_url': 'https://futsseapi.eastmoney.com/list/option/163',
        'products': {
            '原油': 1,
        }
    },
    # 广期所 (GFEX)
    226: {
        'exchange': '广期所 (GFEX)',
        'base_url': 'https://futsseapi.eastmoney.com/list/option/226',
        'products': {
            '工业硅': 1,
            '碳酸锂': 2,
            '多晶硅': 3,
            '铂': 4,
            '钯': 5,
        }
    },
    # 中金所 (CFFEX)
    221: {
        'exchange': '中金所 (CFFEX)',
        'base_url': 'https://futsseapi.eastmoney.com/list/option/221',
        'products': {
            '沪深300': 1,
            '中证1000': 2,
            '上证50': 3,
        }
    },
}

def get_api_config(product_or_symbol):
    """
    Get API configuration for a product by name or symbol.

    Args:
        product_or_symbol: Product name (e.g. '沪镍') or symbol (e.g. 'ni', 'NI')

    Returns:
        dict with base_url, variety, exchange, or None if not found
    """
    # Normalize to lowercase for symbol lookup
    key_lower = product_or_symbol.lower()

    # Try symbol mapping first
    if key_lower in SYMBOL_TO_NAME:
        product_name = SYMBOL_TO_NAME[key_lower]
    else:
        product_name = product_or_symbol

    # Look up in config
    for api_code, config in OPTIONS_API_CONFIG.items():
        if product_name in config['products']:
            return {
                'base_url': config['base_url'],
                'variety': config['products'][product_name],
                'exchange': config['exchange'],
                'product_name': product_name,
            }
    return None

def list_products():
    """List all available products (Chinese names)."""
    products = []
    for config in OPTIONS_API_CONFIG.values():
        products.extend(config['products'].keys())
    return products

def list_symbols():
    """List all available symbols."""
    return list(SYMBOL_TO_NAME.keys())

# Example usage:
# config = get_api_config('ni')  # Using symbol
# config = get_api_config('沪镍')  # Using Chinese name
# print(config)  # {'base_url': '...', 'variety': 10, 'exchange': '上期所 (SHFE)', 'product_name': '沪镍'}
