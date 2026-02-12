# Daily Futures Market Review Workflow

期货市场每日复盘的自动化工作流程。

---

## 工作流程概览

```
Step 0: 全球宏观 (Global Macro) - yfinance
Step 1: 预测市场 (Polymarket) - [NEW]
Step 2: 市场总览 (国内期货涨跌统计、板块排行)
Step 3: 板块轮动分析
Step 4: 品种精选 (并行五步 - 必须全部运行)
  ├── 4a: 宏观新闻筛选
  ├── 4b: 技术面筛选
  ├── 4c: 期权数据筛选
  ├── 4d: 社交媒体筛选 (Twitter/Weibo)
  └── 4e: 威科夫技术分析
  → 运行 step4_merge.py 取并集，多维度出现权重更高
Step 5: 具体品种分析 (新闻+期权+交易数据综合打分)
Step 6: 持仓复盘
Step 7: 交易计划 (含操作条件与排除条件)
```

---

## 启动复盘

```bash
cd /Users/daniel/Desktop/futures
source venv/bin/activate
mkdir -p output/$(date +%Y%m%d)_review/step_result
```

---

## 输出目录结构

每日复盘的输出按以下结构组织：

```text
output/YYYYMMDD_review/
├── step_result/              # 各步骤最终Markdown报告
│   ├── step0_result.md       # 全球宏观分析
│   ├── step1_result.md       # Polymarket分析 [NEW]
│   ├── step2_result.md       # 市场总览 (原Step1)
│   ├── step3_result.md       # 板块分析 (原Step2)
│   ├── step4_result.md       # 品种筛选合并 (原Step3)
│   ├── step4e_result.md      # 威科夫分析
│   ├── step5_summary.md      # 品种分析汇总 (原Step4)
│   ├── step5a_AU_news_result.md  # 单品种新闻分析
│   ├── step6_result.md       # 持仓复盘 (原Step5)
│   └── step7_result.md       # 交易计划 (原Step6)
├── step5/                    # [NEW] 具体品种中间数据 (原Step4)
│   └── AU/                   # 分品种存放 (如 AU)
│       ├── news/             # 爬虫抓取的新闻详情
│       ├── stock.md          # 库存数据
│       ├── blog.md           # 股吧贴子
│       └── news.json         # 综合数据
├── step0_data.json           # 原始数据文件
├── step1_polymarket.json     # Polymarket数据
├── step2_data.json
├── step4e_data.json
├── step4e_CU_wyckoff.png     # 威科夫图表
├── step4e_CU_report.md       # 威科夫详细报告
└── ...
```

---

## Step 0: 全球宏观数据 ✅

**目标**: 获取国际宏观数据 (yfinance)，由 Agent 进行深度分析。注意：Polymarket 已移至 Step 1。

**脚本**: `scripts/step0_global.py`

```bash
python scripts/step0_global.py -o output/$(date +%Y%m%d)_review
```

### 数据来源

1. **yfinance**: 美元指数, 黄金, 原油, 美债, 标普500等
   (Polymarket 数据已移至 Step 1)

### 核心指标

| 类别 | 指标 | 代码 | 影响 |
|------|------|------|------|
| 宏观 | 美元指数 | DX-Y.NYB | 美元强→商品弱 |
| 宏观 | 恐慌指数 | ^VIX | 市场情绪 |
| 宏观 | 美国10年期国债 | ^TNX | 资金成本 |
| 宏观 | 标普500 | ^GSPC | 风险偏好 |
| 汇率 | 美元/人民币 | CNY=X | 汇率 |
| 贵金属 | COMEX黄金 | GC=F | 避险资产 |
| 贵金属 | COMEX白银 | SI=F | 贵金属 |
| 能源 | WTI原油 | CL=F | 能源成本 |
| 能源 | 布伦特原油 | BZ=F | 国际油价 |
| 能源 | 天然气 | NG=F | 能源/化工 |
| 有色 | COMEX铜 | HG=F | 工业需求 |
| 有色 | 铜矿ETF | COPX | 铜产业链 |
| 中国 | A50 ETF | 2823.HK | A股预期 |
| 中国 | 中国大盘ETF | FXI | 中国资产 |
| 中国 | 中概科技ETF | KWEB | 中概股 |
| 中国 | 中概科技ETF | KWEB | 中概股 |

### 工作流程

1. **数据获取**:
   - 脚本从 yfinance 获取行情数据。
2. **生成提示词**: 脚本生成 `step0_agent_prompt.md`。
3. **Agent分析 (Language: Chinese)**: **Agent (IDE)** 读取提示词文件，结合自身知识进行综合分析。
   - **注意**: 不使用 LLM API，完全依赖 Agent 自身能力。
   - **语言**: 必须使用中文。
4. **结果写入**: Agent 将分析结果直接填入 `step_result/step0_result.md` 的占位符区域 (`<!-- AGENT_ANALYSIS -->`)。

### 输出文件

```text
output/YYYYMMDD_review/
├── step_result/
│   └── step0_result.md        # 综合分析结果（由 Agent 填写）
├── data/
│   └── step0_data.json        # 宏观原始数据
├── step0_agent_prompt.md      # [NEW] 供 Agent 阅读的综合分析提示词
├── index-DXY.temp.md          # (可选) 单个指数数据
└── ...
```

### 分析框架

Agent 分析需回答 (Language: Chinese):

1. **全球宏观环境**: 美元/美债/VIX 综合定性 (如: 滞胀交易, 衰退交易)。
2. **国内影响**: 对 有色/能源/贵金属/股指 的具体影响方向。
3. **今日关注**: 3个核心交易机会或风险点。

---

## Step 1: 预测市场 (Polymarket) [NEW]

**目标**: 抓取 Polymarket 数据，分析"聪明钱"对地缘政治与宏观事件的预测。

**脚本**: `scripts/step1_polymarket.py`

```bash
python scripts/step1_polymarket.py -o output/$(date +%Y%m%d)_review
```

### 输出文件

```text
output/YYYYMMDD_review/
├── step_result/
│   └── step1_result.md        # Polymarket分析结果
├── data/
│   └── step1_polymarket.json  # 原始数据
└── step1_agent_prompt.md      # Agent提示词
```

---

## Step 2: 市场总览 ✅

**目标**: 获取国内期货市场整体涨跌统计、板块排行、趋势品种，由 Agent 进行综合分析

**脚本**: `scripts/step2_macro.py`

```bash
python scripts/step2_macro.py -o output/$(date +%Y%m%d)_review
```

### 数据来源

- 本地API: `http://127.0.0.1:8000/polls/preview`

### 数据内容

| 数据项 | 说明 |
|--------|------|
| 涨跌统计 | 上涨/下跌/平盘数量 |
| 涨跌榜 | 涨幅前5/跌幅前5 |
| 板块排行 | 涨幅前3/跌幅前3板块 |
| 趋势延续 | 连涨/连跌品种 |
| 资金流向 | 多头增仓/空头增仓 |
| 波动异常 | 高波动品种 |

### 输出文件

```text
output/YYYYMMDD_review/
├── step2_result.md          # 市场总览分析结果 (原Step1)
├── step2_market.temp.md       # LLM分析提示词
└── step2_data.json            # 原始API数据
```

### 遇到的问题与解决方案

| 问题 | 原因 | 解决方案 |
|------|------|----------|
| API请求超时 | `/polls/preview`计算密集 | 将timeout从10s增加到60s |
| 数据字段不一致 | API返回结构变化 | 添加字段兼容处理，使用`.get()`安全访问 |

### 分析框架

Agent 分析需回答 (Language: Chinese):

1. **市场情绪判断**: 涨跌比、情绪倾向
2. **板块强弱排名**: 强势/弱势板块
3. **重点关注品种**: 涨跌幅领先者
4. **风险提示**: 需回避的品种
5. **操作建议**: 具体交易方向

---

## Step 3: 板块轮动分析 ✅

**目标**: 分析板块资金流向和轮动规律，由 Agent 预判下一热点

**脚本**: `scripts/step3_sector.py`

```bash
python scripts/step3_sector.py -o output/$(date +%Y%m%d)_review
```

### 数据来源

- 复用Step1的 `/polls/preview` 数据中的板块信息
- 备选: `/polls/api/trade/category` 获取完整板块分类

### 输出文件

```text
output/YYYYMMDD_review/
├── step3_sector_result.md     # 板块轮动分析结果
├── step3_sector.temp.md       # LLM分析提示词
└── step3_data.json            # 原始数据
```

### 遇到的问题与解决方案

| 问题 | 原因 | 解决方案 |
|------|------|----------|
| 板块API单独请求超时 | 与preview端点同样计算密集 | 复用Step1已获取的板块数据，避免重复请求 |
| 板块数据为空 | API返回结构中字段名不同 | 检查`categoryUpTop3`/`categoryDownTop3`字段 |

### 分析框架

Agent 分析需回答 (Language: Chinese):

1. **资金流向判断**: 流入/流出板块
2. **板块轮动规律**: 当前轮动阶段
3. **板块强弱分析**: 强弱等级+操作建议
4. **下一潜力板块预测**: 基于轮动规律
5. **具体操作建议**: 2-3个板块层面策略

---

## Step 4: 品种精选 (并行筛选)

**核心原则**: 所有子步骤必须遵循 **"Data First, Agent Analysis Second"** 的工作流。

1. **Get Data**: 运行脚本获取/生成数据 (JSON/HTML/PNG)。
2. **Analyze**: Agent (IDE) 读取数据，结合上下文进行逻辑分析。
3. **Fill Result**: Agent 将分析结果写入 `step_result/step4x_result.md`。

---

### Step 4a: 宏观新闻筛选

**目标**: 从新闻资讯中提取期货品种影响判断。

1. **获取数据**:

   ```bash
   python scripts/step4a_news.py -o output/$(date +%Y%m%d)_review
   ```

   *输出*: `output/.../step4a_data.json`

2. **Agent分析 (Language: Chinese)**:
   - 读取 `step4a_data.json`。
   - 分析新闻对特定品种的供需/情绪影响 (利多/利空)。
   - 重点关注: 突发变故、政策转向、不可抗力。

3. **写入结果**:
   - 将分析填入 `output/.../step_result/step4a_result.md`。

---

### Step 4b: 技术面筛选

**目标**: 多维度技术分析，筛选技术形态突出的品种。

1. **获取数据**:

   ```bash
   python scripts/step4b_tech.py -o output/$(date +%Y%m%d)_review
   ```

   *输出*: `output/.../step4b_data.json` (含 MA/MACD/RSI/Bollinger/Volume 指标)

2. **Agent分析 (Language: Chinese)**:
   - 读取 `step4b_data.json`。
   - 识别: 趋势共振、指标背离、关键位突破、量价异常。
   - 过滤: 剔除成交量极低或形态杂乱的品种。

3. **写入结果**:
   - 将分析填入 `output/.../step_result/step4b_result.md`。

---

### Step 4c: 期权数据筛选

**目标**: 通过期权数据识别市场情绪极端值。

1. **获取数据**:

   ```bash
   python scripts/step4c_option.py -o output/$(date +%Y%m%d)_review
   ```

   *输出*: `output/.../step4c_data.json`

2. **Agent分析 (Language: Chinese)**:
   - 读取 `step4c_data.json`。
   - **IV (波动率)**: >50% (卖权机会/顶部风险) vs <20% (买权机会/底部变盘)。
   - **PCR (成交量)**: 接近 0 (极度贪婪/诱多) vs >1.5 (极度恐慌/诱空)。
   - 寻找 "IV/PCR 与 价格趋势" 的背离信号。

3. **写入结果**:
   - 将分析填入 `output/.../step_result/step4c_result.md`。

---

### Step 4d: 社交媒体筛选 (Twitter/Weibo)

**目标**: 捕捉散户情绪与聪明钱观点。

1. **获取数据**:

   ```bash
   python scripts/step4d_social.py --since today
   ```

   *输出*: `output/.../step4d_data.json` (含推文/微博内容)

2. **Agent分析 (Language: Chinese)**:
   - 读取 `step4d_data.json`。
   - 对比 Twitter (海外叙事) 与 Weibo (国内情绪) 的异同。
   - 提取: 热门标签 (Tags)、一致性预期、反向指标 (如散户狂热)。

3. **写入结果**:
   - 将分析填入 `output/.../step_result/step4d_result.md`。

---

### Step 4e: 威科夫技术分析

**目标**: 识别主力资金行为 (吸筹/派发)。

1. **获取数据**:

   ```bash
   python scripts/step4e_wyckoff.py --all -o output/$(date +%Y%m%d)_review
   ```

   *输出*: `output/.../step4e_data.json`, `step4e_*.png`, `step4e_result.md` (自动生成)

2. **Agent分析 (Language: Chinese)**:
   - 读取 `step4e_result.md` (脚本初稿) 和 `step4e_data.json`。
   - **结构判断**: 确认当前是 Accumulation (吸筹) 还是 Distribution (派发)。
   - **事件验证**: 检查关键事件 (Spring, UT, SOS, SOW) 的量价配合。

3. **写入结果**:
   - 更新/完善 `output/.../step_result/step4e_result.md` 的 "Agent 分析" 部分。

---

### Step 4 Merge: 品种筛选合并

**目标**: 汇总以上5个维度的信号，挑选最高优先级的品种。

1. **执行合并**:

   ```bash
   python scripts/step4_merge.py --dir output/$(date +%Y%m%d)_review
   ```

2. **筛选逻辑**:
   - **高优先级 (High Priority)**:
     - 必须命中 **≥3 个维度** (如: Tech + Option + Wyckoff)。
     - **仅保留前 3 个**: 按 **IV (波动率)** 降序排列 (优先高波动)，其次按 **成交量比率**。
   - **中优先级 (Medium Priority)**:
     - 命中 2 个维度。
     - 保留前 5 个。
   - **低优先级**: 忽略。

3. **输出结果**:
   - 生成 `output/.../step_result/step4_result.md`。
   - 该列表将作为 Step 5 具体分析的输入。

---

## Step 5: 具体品种分析 (Loop Workflow)

**目标**: 对 Step 4 筛选出的高/中优先级品种进行逐一深度分析。

**核心原则**: **Data First, Agent Analysis Second**.

**工作流**: 为每个目标品种执行以下子步骤:

### Step 5a: 专项新闻分析 (EastMoney)

1. **获取数据**:

   ```bash
   python scripts/step5_main.py --code {CODE} --step 5a
   ```

   *说明*: 调用外部脚本 `/Users/daniel/Desktop/gy/article-generator/other-task/eastmoney-task/scrape-eastmoney-futures.js` 抓取新闻/库存/股吧数据。
   *输出*: `output/.../step5/{CODE}/news.json`, `stock.md`, `blog.md`

2. **Agent分析 (Language: Chinese)**:
   - 读取 `news.json` 和 `blog.md`。
   - 判断该品种的**基本面供需** (库存变化) 和 **散户情绪** (股吧热度)。

3. **写入结果**:
   - 填写 `output/.../step_result/step5a_{CODE}_news_result.md` (Language: Chinese)。

---

### Step 5b: 专项技术分析

1. **获取数据**:

   ```bash
   python scripts/step5_main.py --code {CODE} --step 5b
   ```

   *说明*: `scripts/step5b_tech.py` 生成详细技术指标 (MA, MACD, RSI, ATR, Bollinger)。
   *输出*: `output/.../step5/{CODE}/tech.json`

2. **Agent分析 (Language: Chinese)**:
   - 读取 `tech.json`。
   - 确认关键点位 (Support/Resistance)。
   - 评估趋势强度与潜在反转信号。
   - 计算盈亏比 (Risk/Reward)。

3. **写入结果**:
   - 填写 `output/.../step_result/step5b_{CODE}_tech_result.md` (Language: Chinese)。

---

### Step 5c: 专项期权分析

1. **获取数据**:

   ```bash
   python scripts/step5_main.py --code {CODE} --step 5c
   ```

   *说明*: 分析波动率微笑、最大痛点、Greeks。
   *输出*: `output/.../step5/{CODE}/option.json`

2. **Agent分析 (Language: Chinese)**:
   - 读取 `option.json`。
   - 判断期权市场对未来价格的**预期分布**。

---

### Step 5d: Polymarket 预测分析

1. **获取数据**:

   ```bash
   python scripts/step5_main.py --code {CODE} --step 5d
   ```

   *输出*: `output/.../step5/{CODE}/poly.json`

   ```bash
   python scripts/step5d_polymarket.py --code {CODE} --output output/.../step5/{CODE}
   ```

   *输出*: `poly.json`

2. **Agent分析 (Language: Chinese)**:
   - 寻找与该品种高度相关的预测合约。
   - **注意**: Polymarket 价格基于美元 (USD)，国内期货基于人民币 (RMB)。
   - **禁止混淆**: 严禁直接对比数值 (如 $6000 vs ¥1000)，必须进行汇率换算后再对比涨幅空间。

---

### Step 5e: 产业链与板块共振

1. **获取数据**:

   ```bash
   python scripts/step5f_chain.py --code {CODE} --output output/.../step5/{CODE}
   ```

   *输出*: `chain.json`

2. **Agent分析 (Language: Chinese)**:
   - 确认 **板块共振** (Index Correlation)。
   - 产业链传导 (Upstream/Downstream) 验证。

---

### Step 5f: 单品种终极报告 (Agent Generate)

**目标**: 汇总以上所有子步骤数据，生成该品种的最终分析报告。

1. **准备数据**:

   ```bash
   python scripts/step5e_generate.py --code {CODE} --output output/.../step5/{CODE}
   ```

   *功能*: 汇总所有 JSON 数据，生成 `prompt.md`。

2. **Agent分析 & 写作 (Language: Chinese)**:
   - 读取 `prompt.md`。
   - 综合判断: 给出 **最终多空方向** (Direction) 和 **置信度** (Confidence)。
   - 编写报告: `output/.../step_result/step5_{CODE}_result.md` (Language: Chinese)。

---

## Step 5 Summary: 汇总报告

最后，`step5_main.py` 会调用汇总脚本:

```bash
python scripts/step5_summary.py --dir output/...
```

**输出**: `step_result/step5_summary.md` (包含所有分析过品种的摘要表格)。

---

## Step 6: 持仓复盘

**目标**: 每日检视持仓盈亏与风险。

1. **获取与处理持仓数据**:
   - **输入**: 读取根目录下的 `holds.json` (包含 code, direction, open_price, volume)。
   - **处理**: 遍历每个持仓品种：
     - **期货**: 调用本地行情 API 获取最新 `current_price`。
     - **期权**: 调用东方财富/本地期权 API 获取最新 `current_price`。
     - **计算**: `current_profit` = (Current - Open) *Volume* Direction (Long=1, Short=-1)。
   - **运行**:

     ```bash
     python scripts/step6_position.py
     ```

   - **输出**: `output/.../step6_positions.json` (包含原始字段 + current_price, current_profit)。

2. **Agent分析 (Language: Chinese)**:
   - 读取 `step6_data.json`。
   - 对照 Step 5 的最新结论。
   - 决策: **止损 (Stop Loss)** / **止盈 (Take Profit)** / **持仓 (Hold)** / **加仓 (Add)**。

3. **写入结果**:
   - 生成 `output/.../step_result/step6_result.md`。

---

## Step 7: 交易计划 (Action Plan)

**目标**: 制定明日的具体操作计划。

1. **获取数据**:
   - 依赖 Step 5 (新机会) 和 Step 6 (旧持仓) 的分析结果。

2. **Agent分析 (Language: Chinese)**:
   - 制定严格的 **If-Then** 计划。
   - 明确 **入场位**、**止损位**、**仓位大小**。

3. **写入结果**:
   - 生成 `output/.../step_result/step7_result.md`。

### 计划模板

#### A. 期货计划

```markdown
## [品种] 期货交易计划

### 方向: 多/空
### 信心: ⭐⭐⭐⭐⭐

### 入场条件 ✅
- 价格突破 XXX 且收盘确认
- 成交量放大至日均 1.5 倍以上

### 排除条件 ❌ (出现以下情况不操作)
- 开盘跳空低于 XXX (超过昨收1%)
- 开盘30分钟振幅超过 2%
- 当日有重大数据发布

### 仓位管理
- 初始仓位: 2手
- 加仓条件: 盈利1%后加1手

### 风险控制
- 止损: XXX (亏损不超过 2%)
- 止盈1: XXX (+3%)
- 止盈2: XXX (+5%)
```

#### B. 期权计划

```markdown
## [品种] 期权交易计划

### 策略类型
- [ ] 买入看涨 (Buy Call)
- [ ] 买入看跌 (Buy Put)
- [ ] 卖出看涨 (Sell Call)
- [ ] 卖出看跌 (Sell Put)
- [ ] 组合策略: XXX

### 合约选择
- 标的合约: XXX (如 ni2603)
- 到期月份: XXX
- 行权价: XXX (ATM/OTM/ITM)
- 当前IV: X% (历史分位: X%)

### 入场条件 ✅
- 标的价格达到 XXX
- IV 处于 XX% 以下/以上
- Delta/Gamma 目标值

### 排除条件 ❌
- IV 过高 (>历史90分位) 不买权
- 距到期日<7天不开新仓
- 标的日内振幅超 X% 观望

### 仓位与风控
- 权利金预算: XXX 元
- 最大亏损: 全部权利金 / XXX元
- 止盈目标: 权利金 +50% / +100%

### 时间价值管理
- 持有周期: X 天
- Theta 每日损耗: XXX 元
- 移仓条件: 距到期 X 天移至下月
```

**输出**: `step7_result.md`

---

## Step 8: 品种分析仪表盘 (Analysis Dashboard)

**目标**: 将 Step 5 的多维度分析数据可视化，为每个品种生成深度分析面板。
**注意**: 本涵盖仅展示**分析数据** (Analysis Data)，**不包含** 持仓复盘 (Step 6) 和 交易计划 (Step 7)。

**核心规则**:

1. **全中文展示**: 仪表盘的所有标题、标签、说明必须使用中文。
2. **威科夫分析 (Wyckoff)**: 必须展示该品种的 Wyckoff 阶段图 (PNG) 及分析报告摘要。
3. **预测市场 (Polymarket)**: 必须展示与该标的相关的预测市场数据 (如 Gold 对应 Polymarket 上的 Inflation/Rate/Geopolitics)。
4. **相关新闻 (News)**: 聚合展示该品种的核心利多/利空新闻。

5. **获取数据**:
   - 读取 `step5` 目录下的所有子文件夹 (各品种数据)。
   - 聚合内容:
     - **News**: 情绪评分与摘要。
     - **Tech**: 关键指标 (MACD, MA, RSI) 与信号。
     - **Option**: IV, PCR, Volatility Surface。
     - **Chain**: 板块共振与产业链地位。
     - **Polymarket/Wyckoff**: 如果 Step 5 目录中未包含，需从 `step_result` 目录索引相关文件 (`step4e_wyckoff`, `step5d_poly`).

6. **生成页面**:
   - 脚本: `python scripts/step8_dashboard.py`
   - 输出: `output/.../dashboard.html`

7. **展示内容**:
   - **Analysis Card**: 综合评分与多空方向。
   - **Data Visuals**:
     - 价格趋势与均线 (Price vs MAs).
     - 期权情绪仪表盘 (Sentiment Gauge).
     - 关键新闻列表 (Highlighted News).
     - 预测市场概率 (Prediction Market Odds).
     - 威科夫形态图 (Wyckoff Chart).

---

## 文件结构

```text
futures/
├── AGENTS.md
├── scripts/
│   ├── step0_global.py      # 全球宏观 (DXY/Gold/Oil)
│   ├── step1_polymarket.py  # 预测市场 [NEW]
│   ├── step2_macro.py       # 市场总览
│   ├── step3_sector.py      # 板块分析
│   ├── step4a_news.py       # 新闻筛选
│   ├── step4b_tech.py       # 技术筛选
│   ├── step4c_option.py     # 期权筛选
│   ├── step4d_social.py     # 社交媒体筛选
│   ├── step4e_wyckoff.py    # 威科夫技术分析
│   ├── step4_merge.py       # 品种筛选合并
│   ├── step5_analysis.py    # 品种分析
│   ├── step5f_chain.py      # 产业链分析
│   ├── step5d_polymarket.py # Polymarket情绪
│   ├── step6_position.py    # 持仓复盘
│   ├── step7_plan.py        # 交易计划
│   └── step8_dashboard.py   # 仪表盘生成 [NEW]
└── output/
    └── YYYYMMDD_review/
        ├── step0_data.json
        ├── step0_result.md
        ├── step1_polymarket.json
        ├── step1_result.md
        ├── step2_result.md
        ├── step3_result.md
        ├── step4_result.md
        ├── dashboard.html   # [NEW]
        └── ...
```

---

## 时间安排

| 时段        | 步骤                         |
| ----------- | ---------------------------- |
| 08:00-08:20 | Step 0 全球宏观              |
| 08:20-08:30 | Step 1 预测市场 (Polymarket) |
| 08:30-09:00 | Step 2 市场总览              |
| 15:00-15:20 | Step 3 板块分析              |
| 15:20-15:50 | Step 4 品种筛选 (并行)       |
| 15:50-16:30 | Step 5 具体品种分析          |
| 20:00-20:30 | Step 6 持仓复盘              |
| 20:30-21:00 | Step 7 交易计划              |
| 21:00-21:10 | Step 8 生成分析仪表盘        |

---

## 单品种深度复盘模式 (Single Goods Review)

**场景**: 用户指定某个具体品种 (如 `BU`)，系统从宏观到微观进行全链路分析，跳过筛选步骤 (Step 4) 和持仓复盘 (Step 6)。

**输入**:

- `CODE`: 标的代码 (e.g., BU, RB, TA)

**流程**:

1. **Step 0-3 (Macro/Sector)**: 运行全量宏观与板块分析，获取大环境背景。
2. **Step 5 (Analysis)**: 针对指定 `CODE` 运行全维度分析 (News, Tech, Option, Chain, Poly)。
3. **Step 7 (Plan)**: 生成该品种的交易计划。
4. **Step 8 (Report)**: 生成单品种深度研报 (HTML)。

**跳过**:

- Step 4 (筛选): 直接指定目标，无需筛选。
- Step 6 (持仓): 纯分析模式，不涉及现有持仓检查。

**执行命令**:

```bash
python scripts/run_single.py --code BU
```

**输出**:

- `output/.../step_result/{CODE}_detailed_report.html`
