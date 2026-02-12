# Daily Futures Review Workflow

本工作流旨在结合 **全市场宏观背景** 与 **单品种深度分析**，辅助交易决策。

---

## 工作流程概览

**核心逻辑**: 先建立宏观与中观的市场认知 (Context)，再对特定品种进行微观的深度扫描 (Deep Dive)。

```text
Step 0: 全球宏观 (Global Macro)
Step 1: 预测市场 (Polymarket Sentiment)
Step 2: 市场总览 (Market Overview)
Step 3: 板块轮动 (Sector Analysis)
Step 4: 社交舆情 (Social Sentiment)
Step 5: 单品种深度分析 (Specific Analysis)
Step 7: 交易计划 (Trading Plan)
Step 8: 仪表盘生成 (Dashboard)
```

*(注: 原 Step 6 持仓复盘已移除)*

---

## 启动复盘

**单品种深度复盘 (推荐)**:

```bash
python scripts/run_single.py --code {CODE}
```

*该命令会自动检查并补充 Step 0-3 的环境数据，然后执行 Step 5, 7, 8。*

---

## 步骤详解

### Step 0: 全球宏观 (Global Macro)

**目标**: 确定全球资产（美元、美债、黄金、原油）的运行状态。

* **脚本**: `scripts/step0_global.py`
* **关键指标**: 美元指数 (DXY)、恐慌指数 (VIX)、美债收益率。
* **输出**: `step0_result.md` (Agent 宏观定调)。

### Step 1: 预测市场 (Polymarket)

**目标**: 利用真金白银的预测数据，辅助判断地缘政治与宏观事件概率。

* **脚本**: `scripts/step1_polymarket.py`
* **关注点**: 降息预期、战争风险、大选走向。
* **输出**: `step1_result.md`。

### Step 2: 市场总览 (Market Overview)

**目标**: 扫描国内期货市场的整体温度。

* **脚本**: `scripts/step2_macro.py`
* **内容**:
  * 涨跌家数比 (多空情绪)。
  * 资金流向 (增仓/减仓排行榜)。
  * 日内最强/最弱品种。
* **输出**: `step2_result.md`。

### Step 3: 板块轮动 (Sector Analysis)

**目标**: 识别资金在有色、黑链、化工、农产品之间的轮动规律。

* **脚本**: `scripts/step3_sector.py`
* **分析**: 判断当前是"普涨"、"分化"还是"轮动衰退"阶段。
* **输出**: `step3_result.md`。

### Step 4: 社交舆情 (Social Sentiment)

**目标**: 捕捉 Twitter (海外叙事) 与 Weibo (国内散户情绪) 的声音。

* **脚本**: `scripts/step4d_social.py`
* **关注**:
  * **Twitter**: 机构观点、海外突发新闻、宏观叙事 (Narrative)。
  * **Weibo**: 散户情绪指标 (贪婪/恐慌)、热门小作文。
* **输出**: `step4d_result.md`。

---

### Step 5: 单品种深度分析 (Specific Analysis)

针对指定品种 (如 `BU`)，进行全维度的垂直扫描：

**执行**: `python scripts/step5_main.py --code {CODE}`

1. **Step 5a: 新闻 (News)**
    * 基本面供需、突发利好/利空、库存周期。
2. **Step 5b: 技术 (Tech)**
    * 趋势结构、均线系统、MACD/RSI/布林带指标状态。
3. **Step 5c: 期权 (Option)**
    * IV (隐含波动率) 期限结构、PCR (情绪极值)、最大痛点。
4. **Step 5d: 预测市场关联 (Polymarket)**
    * 寻找与该品种相关的特定预测合约 (如 黄金->通胀数据预测)。
5. **Step 5e: 产业链与宏观共振 (Chain & Correlation)**

* **产业链**: 上下游传导 (如 原油->沥青, 铁矿->螺纹)。
* **跨市场**: 关联品种共振 (如 黄金<>美元/美债, 铜<>A50)。
* **宏观映射**: 自动关联 Step 0 全球宏观数据与 Step 1 预测市场事件。

6. **Step 5f: 综合研报 (Agent Generate)**
    * 汇总上述所有信息，生成包含 **多空方向** 与 **置信度** 的最终研报。

---

### Step 7: 交易计划 (Trading Plan)

基于 Step 5 的研报与 Step 0-4 的宏观背景，制定具体操作计划。

* **脚本**: `scripts/step7_plan.py --code {CODE}`
* **内容**:
  * **入场**: 具体的触发价位 (Trigger Price)。
  * **止损**: 刚性止损位 (Hard Stop)。
  * **仓位**: 建议头寸大小。

### Step 8: 仪表盘 (Dashboard)

生成可视化的分析报告。

* **脚本**: `scripts/step8_dashboard.py --code {CODE}`
* **输出**: `output/.../step_result/{CODE}_detailed_report.html`

---

## 目录结构

```text
output/YYYYMMDD_review/
├── step_result/
│   ├── step0_result.md       # 全球宏观
│   ├── step1_result.md       # Polymarket
│   ├── step2_result.md       # 市场概览
│   ├── step3_result.md       # 板块轮动
│   ├── step4d_result.md      # [New] 社交舆情
│   ├── step7_BU_result.md    # 交易计划
│   └── BU_detailed_report.html # 最终仪表盘
├── step5/
│   └── BU/                   # 单品种中间数据
│       ├── news.json
│       ├── tech.json
│       └── ...
└── ...
```
