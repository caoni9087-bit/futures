# 期权 API 配置 (Options API Configuration)
# Generated from eastmoney.com options market page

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
}

def get_api_config(product_name):
    """Get API configuration for a product by name."""
    for api_code, config in OPTIONS_API_CONFIG.items():
        if product_name in config['products']:
            return {
                'base_url': config['base_url'],
                'variety': config['products'][product_name],
                'exchange': config['exchange']
            }
    return None

# Example usage:
# config = get_api_config('沪镍')
# print(config)  # {'base_url': 'https://futsseapi.eastmoney.com/list/option/151', 'variety': 10, 'exchange': '上期所 (SHFE)'}
