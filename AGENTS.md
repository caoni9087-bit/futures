# Daily Futures Review Workflow (LLM-Enhanced)

本工作流旨在结合 **全市场宏观背景** 与 **单品种深度分析**，利用 **LLM (Large Language Model)** 进行多模态数据综合研判，辅助交易决策。

---

## 🚀 启动方式 (Interactive Mode)

**推荐方式**: 使用交互式启动脚本。

```bash
./start.py
```

* **功能**: 自动检测环境，提示输入品种代码 (如 `BU`)，自动执行完整流程。
* **特性**: 强制刷新社交舆情数据 (Twitter/Weibo)，确保信息实时性。

---

## 工作流程概览

**核心逻辑**:

1. **Context (宏观背景)**: 建立全球与国内市场的大局观。
2. **Deep Dive (深度扫描)**: 对特定品种进行从基本面到技术面的全维度扫描。
3. **LLM Synthesis (智能决策)**: AI 整合所有数据，生成最终交易计划。

```text
Step 0: 全球宏观 (Global Macro)
Step 1: 预测市场 (Polymarket Sentiment)
Step 2: 市场总览 (Market Overview)
Step 3: 板块轮动 (Sector Analysis)
Step 4: 社交舆情 (Social Sentiment) [Mandatory]
Step 5: 单品种深度分析 (Specific Analysis)
Step 6: LLM 深度研报 & 交易计划 (AI Brain) [Core]
Step 7: 仪表盘生成 (Dashboard)
```

---

## 步骤详解

### Phase 1: Context (背景构建)

* **Step 0: 全球宏观 (Global Macro)**
  * **脚本**: `scripts/step0_global.py`
  * **关键指标**: 美元(DXY)、美债(US10Y)、VIX、黄金、原油。

* **Step 1: 预测市场 (Polymarket)**
  * **脚本**: `scripts/step1_polymarket.py`
  * **关注**: 降息概率、地缘政治风险。

* **Step 2: 市场总览 (Market Overview)**
  * **脚本**: `scripts/step2_macro.py`
  * **内容**: 国内期市涨跌比、资金流向。

* **Step 3: 板块轮动 (Sector Analysis)**
  * **脚本**: `scripts/step3_sector.py`
  * **分析**: 识别资金主攻板块 (黑色/化工/农产品等)。

* **Step 4: 社交舆情 (Social Sentiment)**
  * **脚本**: `scripts/step4_social.py`
  * **功能**: 实时抓取 Twitter (海外叙事) 和 Weibo (国内情绪)。
  * **执行**: 每次启动强制运行，确保无延迟。

---

### Phase 2: Deep Dive (单品种扫描)

针对指定品种 (如 `BU`)，进行垂直数据挖掘：

**脚本**: `scripts/step5_main.py`

1. **Step 5a: 新闻 (News)**: 供需消息、突发新闻。
2. **Step 5b: 技术 (Tech)**: 趋势、均线、MACD/RSI、关键点位。
3. **Step 5c: 期权 (Option)**: IV Rank、PCR 持仓比、波动率偏度。
4. **Step 5d: 预测关联 (Polymarket)**: 关联品种预测信号。
5. **Step 5e: 产业链共振**:
    * 上下游 (如 原油->沥青)
    * 跨品种 (如 黄金<>美元)

---

### Phase 3: AI Core (智能决策)

**Step 6: LLM 深度分析 (LLM Analyst)**

* **脚本**: `scripts/step6_llm_analyst.py`
* **输入**:
  * Step 0-4 全局上下文
  * Step 5a-5e 单品种数据 (JSON/Text)
  * **Step 4e 威科夫形态图表 (Image)** - *多模态输入*
* **模型**: `gpt-4o` / `gemini-pro` (via `.env` Config)
* **输出**:
  * **综合研报**: 基本面+技术面+情绪面共振分析。
  * **交易计划**: 方向 (Long/Short/Wait)、入场位、止损位、目标位。
  * **文件**: `step6_{CODE}_llm_result.md`

---

### Phase 4: Visualization (可视化)

**Step 7: 仪表盘 (Dashboard)**

* **脚本**: `scripts/step7_dashboard.py`
* **输出**: `output/.../step_result/{CODE}_detailed_report.html`
* **展示**:
  * 核心指标仪表盘 (技术评分、期权情绪)
  * 威科夫形态图 (大图展示)
  * LLM 深度研报 (HTML 渲染)

---

## 目录结构

```text
output/YYYYMMDD_review/
├── step_result/
│   ├── step0_result.md       # 全球宏观
│   ├── step4_result.md       # 社交舆情
│   ├── step6_BU_llm_result.md # [Core] LLM 研报 & 计划
│   └── BU_detailed_report.html # 最终仪表盘
├── step5/
│   └── BU/                   # 单品种中间数据
│       ├── news.json
│       ├── tech.json
│       ├── chain.json
│       └── ...
└── ...
```
