pub struct ApiConfig {
    pub base_url: String,
    pub variety: u32,
    pub exchange: String,
    pub product_name: String,
}

struct ExchangeConfig {
    code: u32,
    exchange: &'static str,
    products: &'static [(&'static str, u32)],
}

const EXCHANGES: &[ExchangeConfig] = &[
    // 上期所 (SHFE) - 151
    ExchangeConfig {
        code: 151,
        exchange: "上期所 (SHFE)",
        products: &[
            ("沪铜", 1), ("橡胶", 2), ("沪金", 3), ("沪铝", 4), ("沪锌", 5),
            ("螺纹钢", 6), ("沪银", 7), ("丁二烯胶", 8), ("沪铅", 9), ("沪镍", 10),
            ("沪锡", 11), ("氧化铝", 12), ("铸造铝", 13), ("胶版纸", 14),
            ("燃油", 15), ("沥青", 16), ("纸浆", 17),
        ],
    },
    // 大商所 (DCE) - 140
    ExchangeConfig {
        code: 140,
        exchange: "大商所 (DCE)",
        products: &[
            ("豆粕", 1), ("玉米", 2), ("铁矿石", 3), ("LPG", 4), ("聚丙烯", 5),
            ("PVC", 6), ("塑料", 7), ("棕榈油", 8), ("豆一", 9), ("豆二", 10),
            ("豆油", 11), ("乙二醇", 12), ("苯乙烯", 13), ("鸡蛋", 14),
            ("淀粉", 15), ("生猪", 16), ("原木", 17), ("纯苯", 18), ("焦煤", 19),
        ],
    },
    // 郑商所 (CZCE) - 141
    ExchangeConfig {
        code: 141,
        exchange: "郑商所 (CZCE)",
        products: &[
            ("白糖", 1), ("棉花", 2), ("甲醇", 3), ("PTA", 4), ("菜粕", 5),
            ("动力煤", 6), ("菜油", 7), ("花生", 8), ("对二甲苯", 9), ("烧碱", 10),
            ("硅铁", 11), ("锰硅", 12), ("苹果", 13), ("尿素", 14), ("纯碱", 15),
            ("短纤", 16), ("玻璃", 17), ("红枣", 18), ("瓶片", 19), ("丙烯", 20),
        ],
    },
    // 上期能源 (INE) - 163
    ExchangeConfig {
        code: 163,
        exchange: "上期能源 (INE)",
        products: &[("原油", 1)],
    },
    // 广期所 (GFEX) - 226
    ExchangeConfig {
        code: 226,
        exchange: "广期所 (GFEX)",
        products: &[
            ("工业硅", 1), ("碳酸锂", 2), ("多晶硅", 3), ("铂", 4), ("钯", 5),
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
        for &(name, _) in ex.products {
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
        for &(name, variety) in ex.products {
            if name == product_name {
                return Some(ApiConfig {
                    base_url: format!("https://futsseapi.eastmoney.com/list/option/{}", ex.code),
                    variety,
                    exchange: ex.exchange.to_string(),
                    product_name: product_name.to_string(),
                });
            }
        }
    }
    None
}

pub fn list_products() -> Vec<&'static str> {
    let mut out = Vec::new();
    for ex in EXCHANGES {
        for &(name, _) in ex.products {
            out.push(name);
        }
    }
    out
}

pub fn list_symbols() -> Vec<&'static str> {
    SYMBOL_MAP.iter().map(|(s, _)| *s).collect()
}
