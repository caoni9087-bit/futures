use serde::{Deserialize, Deserializer, Serialize};
use std::collections::HashMap;

#[derive(Debug, Clone, Copy, PartialEq, Serialize)]
pub enum OptionType {
    Call,
    Put,
}

impl<'de> Deserialize<'de> for OptionType {
    fn deserialize<D>(deserializer: D) -> Result<Self, D::Error>
    where
        D: Deserializer<'de>,
    {
        let s = String::deserialize(deserializer)?;
        match s.to_lowercase().as_str() {
            "call" => Ok(OptionType::Call),
            "put" => Ok(OptionType::Put),
            _ => Err(serde::de::Error::unknown_variant(&s, &["Call", "Put", "call", "put"])),
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
pub enum SpreadDirection {
    #[serde(rename = "Bull Call Spread (看涨)")]
    BullCall,
    #[serde(rename = "Bear Put Spread (看跌)")]
    BearPut,
}

impl SpreadDirection {
    pub fn label(&self) -> &'static str {
        match self {
            SpreadDirection::BullCall => "Bull Call Spread (看涨)",
            SpreadDirection::BearPut => "Bear Put Spread (看跌)",
        }
    }

    pub fn icon(&self) -> &'static str {
        match self {
            SpreadDirection::BullCall => "🔼",
            SpreadDirection::BearPut => "🔽",
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum MarketScene {
    /// Common market (default) - balanced parameters
    Common,
    /// Crash bottom-fishing - aggressive delta, relaxed cost
    CrashBottom,
    /// High consolidation - defensive theta harvesting
    HighConsolidation,
    /// Rally fading - catching tops with cheap puts
    RallyFading,
}

impl MarketScene {
    pub fn name_cn(&self) -> &'static str {
        match self {
            MarketScene::Common => "常规行情",
            MarketScene::CrashBottom => "暴跌抄底",
            MarketScene::HighConsolidation => "高位震荡",
            MarketScene::RallyFading => "暴涨摸高",
        }
    }

    pub fn description(&self) -> &'static str {
        match self {
            MarketScene::Common => "平衡型策略，适用于正常波动市场",
            MarketScene::CrashBottom => "进攻型策略，捕捉恐慌后的V型反弹",
            MarketScene::HighConsolidation => "防御型策略，高位横盘收取时间价值",
            MarketScene::RallyFading => "高赔率策略，用极低成本博取重力回归",
        }
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq, Hash, Serialize)]
#[serde(rename_all = "snake_case")]
pub enum FormulaType {
    CostWidth,
    IvSkew,
    Delta,
}

impl<'de> Deserialize<'de> for FormulaType {
    fn deserialize<D>(deserializer: D) -> Result<Self, D::Error>
    where
        D: Deserializer<'de>,
    {
        let s = String::deserialize(deserializer)?;
        match s.to_lowercase().replace("_", "").as_str() {
            "costwidth" | "cost_width" => Ok(FormulaType::CostWidth),
            "ivskew" | "iv_skew" => Ok(FormulaType::IvSkew),
            "delta" => Ok(FormulaType::Delta),
            _ => Err(serde::de::Error::unknown_variant(
                &s,
                &["CostWidth", "cost_width", "IvSkew", "iv_skew", "Delta", "delta"],
            )),
        }
    }
}

impl FormulaType {
    pub fn name_cn(&self) -> &'static str {
        match self {
            FormulaType::CostWidth => "成本宽度比",
            FormulaType::IvSkew => "IV偏度套利",
            FormulaType::Delta => "Delta胜率搭配",
        }
    }

    pub fn desc_cn(&self) -> &'static str {
        match self {
            FormulaType::CostWidth => "净成本占比 = (买入腿价格 - 卖出腿价格) / |卖出腿行权价 - 买入腿行权价|",
            FormulaType::IvSkew => "IV套利值 = 卖出腿IV - 买入腿IV",
            FormulaType::Delta => "净Delta = |买入腿Delta| - |卖出腿Delta|",
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct OptionData {
    pub code: String,
    pub price: f64,
    pub strike: f64,
    #[serde(default)]
    pub iv: f64,
    #[serde(default)]
    pub delta: f64,
    #[serde(default)]
    pub gamma: f64,
    #[serde(default)]
    pub vega: f64,
    #[serde(default)]
    pub theta: f64,
    #[serde(default)]
    pub rho: f64,
    #[serde(default)]
    pub oi: f64,
    #[serde(default)]
    pub volume: f64,
    #[serde(rename = "type")]
    pub opt_type: OptionType,
    pub month: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct SpreadCombo {
    pub direction: SpreadDirection,
    pub month: String,
    pub product: String,
    pub formula: FormulaType,
    pub level: u8,
    pub level_name: String,
    pub desc: String,
    pub value: f64,
    pub net_cost: f64,
    pub width: f64,
    pub max_profit: f64,
    pub risk_reward: RiskReward,
    /// Real money values (points * multiplier)
    pub net_cost_money: f64,
    pub width_money: f64,
    pub max_profit_money: f64,
    pub multiplier: f64,
    pub buy_code: String,
    pub buy_strike: f64,
    pub buy_price: f64,
    pub buy_iv: f64,
    pub buy_delta: f64,
    pub buy_vol: f64,
    pub buy_vega: f64,
    pub sell_code: String,
    pub sell_strike: f64,
    pub sell_price: f64,
    pub sell_iv: f64,
    pub sell_delta: f64,
    pub sell_vol: f64,
    pub sell_vega: f64,
    /// Super Level 1 (AAA级) indicator
    pub is_super_level1: bool,
    pub super_level1_desc: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(untagged)]
pub enum RiskReward {
    Finite(f64),
    Infinite,
}

impl std::fmt::Display for RiskReward {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        match self {
            RiskReward::Finite(v) => write!(f, "{:.2}", v),
            RiskReward::Infinite => write!(f, "∞"),
        }
    }
}

pub type LevelResults = HashMap<u8, Vec<SpreadCombo>>;

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ScanResult {
    pub results: HashMap<String, LevelResults>,
}

impl ScanResult {
    pub fn new(formulas: &[FormulaType]) -> Self {
        let mut results = HashMap::new();
        for f in formulas {
            let key = serde_json::to_value(f)
                .unwrap()
                .as_str()
                .unwrap()
                .to_string();
            let mut levels = HashMap::new();
            for l in 1..=4u8 {
                levels.insert(l, Vec::new());
            }
            results.insert(key, levels);
        }
        ScanResult { results }
    }

    pub fn total_combos(&self) -> usize {
        self.results
            .values()
            .flat_map(|levels| levels.values())
            .map(|combos| combos.len())
            .sum()
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ScanConfig {
    pub formulas: Vec<FormulaType>,
    #[serde(default = "default_max_level")]
    pub max_level: u8,
    #[serde(default = "default_top_n")]
    pub top_n: usize,
    #[serde(default = "default_multiplier")]
    pub multiplier: f64,
    #[serde(default)]
    pub product: String,
    #[serde(default = "default_scene")]
    pub scene: MarketScene,
}

fn default_scene() -> MarketScene {
    MarketScene::Common
}

fn default_max_level() -> u8 {
    2
}

fn default_top_n() -> usize {
    10
}

fn default_multiplier() -> f64 {
    1.0
}

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct ScanOutput {
    #[serde(skip_serializing_if = "Option::is_none")]
    pub product: Option<String>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub exchange: Option<String>,
    pub months: Vec<String>,
    pub level: u8,
    pub total_options: usize,
    pub results: HashMap<String, LevelResults>,
    #[serde(skip_serializing_if = "Option::is_none")]
    pub html: Option<String>,
}

pub fn level_name(_formula: FormulaType, level: u8) -> &'static str {
    match level {
        1 => "完美",
        2 => "及格",
        3 => "勉强",
        4 => "全部",
        _ => "未知",
    }
}

pub fn level_desc(formula: FormulaType, level: u8) -> &'static str {
    match (formula, level) {
        (FormulaType::CostWidth, 1) => "≤20% (盈亏比1:4以上)",
        (FormulaType::CostWidth, 2) => "≤33% (职业及格线)",
        (FormulaType::CostWidth, 3) => "≤40% (可接受)",
        (FormulaType::CostWidth, 4) => "不限",
        (FormulaType::IvSkew, 1) => ">8% (强套利机会)",
        (FormulaType::IvSkew, 2) => ">4% (明显泡沫)",
        (FormulaType::IvSkew, 3) => ">0% (卖的比买的贵)",
        (FormulaType::IvSkew, 4) => "不限",
        (FormulaType::Delta, 1) => "0.15~0.25 买≥0.25 卖≥0.15",
        (FormulaType::Delta, 2) => "0.10~0.35 卖≥0.10",
        (FormulaType::Delta, 3) => ">0 (正向敏感)",
        (FormulaType::Delta, 4) => "不限",
        _ => "未知",
    }
}
