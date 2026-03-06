pub struct ApiConfig {
    pub base_url: String,
    pub variety: u32,
    pub exchange: String,
    pub product_name: String,
    /// 合约乘数 (吨/手 or 桶/手 etc.) — option price * multiplier = real cost per contract
    pub multiplier: f64,
}

struct ExchangeConfig {
    code: u32,
    exchange: &'static str,
    /// (product_name, variety_code, contract_multiplier)
    products: &'static [(&'static str, u32, f64)],
}

const EXCHANGES: &[ExchangeConfig] = &[
    // 上期所 (SHFE) - 151
    ExchangeConfig {
        code: 151,
        exchange: "上期所 (SHFE)",
        products: &[
            ("沪铜", 1, 5.0), ("橡胶", 2, 10.0), ("沪金", 3, 1000.0), ("沪铝", 4, 5.0), ("沪锌", 5, 5.0),
            ("螺纹钢", 6, 10.0), ("沪银", 7, 15.0), ("丁二烯胶", 8, 5.0), ("沪铅", 9, 5.0), ("沪镍", 10, 1.0),
            ("沪锡", 11, 1.0), ("氧化铝", 12, 20.0), ("铸造铝", 13, 5.0), ("胶版纸", 14, 10.0),
            ("燃油", 15, 10.0), ("沥青", 16, 10.0), ("纸浆", 17, 10.0),
        ],
    },
    // 大商所 (DCE) - 140
    ExchangeConfig {
        code: 140,
        exchange: "大商所 (DCE)",
        products: &[
            ("豆粕", 1, 10.0), ("玉米", 2, 10.0), ("铁矿石", 3, 100.0), ("LPG", 4, 20.0), ("聚丙烯", 5, 5.0),
            ("PVC", 6, 5.0), ("塑料", 7, 5.0), ("棕榈油", 8, 10.0), ("豆一", 9, 10.0), ("豆二", 10, 10.0),
            ("豆油", 11, 10.0), ("乙二醇", 12, 10.0), ("苯乙烯", 13, 5.0), ("鸡蛋", 14, 5.0),
            ("淀粉", 15, 10.0), ("生猪", 16, 16.0), ("原木", 17, 10.0), ("纯苯", 18, 5.0), ("焦煤", 19, 60.0),
        ],
    },
    // 郑商所 (CZCE) - 141
    ExchangeConfig {
        code: 141,
        exchange: "郑商所 (CZCE)",
        products: &[
            ("白糖", 1, 10.0), ("棉花", 2, 5.0), ("甲醇", 3, 10.0), ("PTA", 4, 5.0), ("菜粕", 5, 10.0),
            ("动力煤", 6, 100.0), ("菜油", 7, 10.0), ("花生", 8, 5.0), ("对二甲苯", 9, 5.0), ("烧碱", 10, 20.0),
            ("硅铁", 11, 5.0), ("锰硅", 12, 5.0), ("苹果", 13, 10.0), ("尿素", 14, 20.0), ("纯碱", 15, 20.0),
            ("短纤", 16, 5.0), ("玻璃", 17, 20.0), ("红枣", 18, 5.0), ("瓶片", 19, 5.0), ("丙烯", 20, 5.0),
        ],
    },
    // 上期能源 (INE) - 163
    ExchangeConfig {
        code: 163,
        exchange: "上期能源 (INE)",
        products: &[("原油", 1, 1000.0)],
    },
    // 广期所 (GFEX) - 226
    ExchangeConfig {
        code: 226,
        exchange: "广期所 (GFEX)",
        products: &[
            ("工业硅", 1, 5.0), ("碳酸锂", 2, 1.0), ("多晶硅", 3, 3.0), ("铂", 4, 1.0), ("钯", 5, 1.0),
        ],
    },
    // 中金所 (CFFEX) - 221
    ExchangeConfig {
        code: 221,
        exchange: "中金所 (CFFEX)",
        products: &[
            ("沪深300", 1, 300.0), ("中证1000", 2, 1000.0), ("上证50", 3, 50.0),
        ],
    },
];

/// Symbol to Chinese name mapping (lowercase symbol -> Chinese name)
const SYMBOL_MAP: &[(&str, &str)] = &[
    // SHFE
    ("cu", "沪铜"), ("ru", "橡胶"), ("au", "沪金"), ("al", "沪铝"), ("zn", "沪锌"),
    ("rb", "螺纹钢"), ("ag", "沪银"), ("br", "丁二烯胶"), ("pb", "沪铅"), ("ni", "沪镍"),
    ("sn", "沪锡"), ("ao", "氧化铝"), ("zal", "铸造铝"), ("gpp", "胶版纸"),
    ("fu", "燃油"), ("bu", "沥青"), ("sp", "纸浆"),
    // DCE
    ("m", "豆粕"), ("c", "玉米"), ("i", "铁矿石"), ("pg", "LPG"), ("pp", "聚丙烯"),
    ("v", "PVC"), ("l", "塑料"), ("p", "棕榈油"), ("a", "豆一"), ("b", "豆二"),
    ("y", "豆油"), ("eg", "乙二醇"), ("eb", "苯乙烯"), ("jd", "鸡蛋"),
    ("cs", "淀粉"), ("lh", "生猪"), ("lg", "原木"), ("cb", "纯苯"), ("jm", "焦煤"),
    // CZCE
    ("sr", "白糖"), ("cf", "棉花"), ("ma", "甲醇"), ("ta", "PTA"), ("rm", "菜粕"),
    ("zc", "动力煤"), ("oi", "菜油"), ("pk", "花生"), ("px", "对二甲苯"), ("sh", "烧碱"),
    ("sf", "硅铁"), ("sm", "锰硅"), ("ap", "苹果"), ("ur", "尿素"), ("sa", "纯碱"),
    ("pf", "短纤"), ("fg", "玻璃"), ("cj", "红枣"), ("pr", "瓶片"), ("prp", "丙烯"),
    // INE
    ("sc", "原油"),
    // GFEX
    ("si", "工业硅"), ("lc", "碳酸锂"), ("pc", "多晶硅"), ("pt", "铂"), ("pd", "钯"),
    // CFFEX
    ("if", "沪深300"), ("im", "中证1000"), ("ih", "上证50"),
];

/// Resolve a symbol or Chinese name to the canonical Chinese name
fn resolve_name(input: &str) -> Option<&'static str> {
    let lower = input.to_lowercase();

    // Try symbol mapping first
    for &(symbol, name) in SYMBOL_MAP {
        if symbol == lower {
            return Some(name);
        }
    }

    // Try direct Chinese name match
    for ex in EXCHANGES {
        for &(name, _, _) in ex.products {
            if name == input {
                return Some(name);
            }
        }
    }

    None
}

pub fn get_api_config(input: &str) -> Option<ApiConfig> {
    let product_name = resolve_name(input)?;

    for ex in EXCHANGES {
        for &(name, variety, multiplier) in ex.products {
            if name == product_name {
                return Some(ApiConfig {
                    base_url: format!("https://futsseapi.eastmoney.com/list/option/{}", ex.code),
                    variety,
                    exchange: ex.exchange.to_string(),
                    product_name: product_name.to_string(),
                    multiplier,
                });
            }
        }
    }
    None
}

pub fn list_products() -> Vec<&'static str> {
    let mut out = Vec::new();
    for ex in EXCHANGES {
        for &(name, _, _) in ex.products {
            out.push(name);
        }
    }
    out
}

pub fn list_symbols() -> Vec<&'static str> {
    SYMBOL_MAP.iter().map(|(s, _)| *s).collect()
}

/// Get all product names for scanning all products
pub fn get_all_products() -> Vec<&'static str> {
    let mut products = Vec::new();
    for ex in EXCHANGES {
        for &(name, _, _) in ex.products {
            products.push(name);
        }
    }
    products
}
