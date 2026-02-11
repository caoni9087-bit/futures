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
3. **Agent分析**: **Agent (IDE)** 读取提示词文件，结合自身知识进行综合分析。
   - **注意**: 不使用 LLM API，完全依赖 Agent 自身能力。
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

Agent 分析需回答:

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

Agent 分析需回答:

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

Agent 分析需回答:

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

2. **Agent分析**:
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

2. **Agent分析**:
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

2. **Agent分析**:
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

2. **Agent分析**:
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

2. **Agent分析**:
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

## Step 4: 具体品种分析 (Loop Workflow)

**目标**: 对 Step 3 筛选出的高/中优先级品种进行逐一深度分析。

**核心脚本**: `scripts/step4_main.py` (主控循环)

**数据组织**: 每个品种的中间数据存放于 `output/.../step4/{CODE}/`，最终分析报告汇入 `step_result/`。

**工作流**: 为每个目标品种执行以下子步骤 (Sub-steps):

### 4a. 专项新闻分析 (EastMoney)

## Step 5: 具体品种分析 (Loop Workflow)

**目标**: 对 Step 4 筛选出的高/中优先级品种进行逐一深度分析。

**核心脚本**: `scripts/step5_main.py` (主控循环)

**数据组织**: 每个品种的中间数据存放于 `output/.../step5/{CODE}/`，最终分析报告汇入 `step_result/`。

**工作流**: 为每个目标品种执行以下子步骤 (Sub-steps):

### 5a. 专项新闻分析 (EastMoney)

- **功能**: 调用 `scrape-eastmoney-futures.js` 抓取东方财富期货吧数据。
- **数据源**:
  - **最新资讯**: 东方财富期货频道新闻。
  - **库存数据**: 交易所或行业库存。
  - **社区讨论**: 股吧热帖 (Title, Read/Reply)。
- **输出结构**:
  - **原始数据**: `output/.../step4/{CODE}/` (包含 news/ 文件夹, stock.md, blog.md, news.json)
  - **分析报告**: `step_result/step4a_{CODE}_news_result.md` (由 Agent 汇总分析)

### 4b. 专项技术分析

- **脚本**: `scripts/step4b_tech.py`
- **功能**: 生成该品种的详细技术指标 (阻力/支撑/形态)。
- **输出**: `output/.../step4/{CODE}/tech.json`

### 4c. 专项期权分析

- **脚本**: `scripts/step4c_option.py`
- **功能**: 分析该品种的期权链 (波动率微笑/最大痛点/Greeks)。
- **输出**: `output/.../step4/{CODE}/option.json`

### 4d. Polymarket 预测分析

- **脚本**: `scripts/step4d_polymarket.py`
- **功能**: 搜索关联的预测市场数据。
- **输出**: `output/.../step4/{CODE}/poly.json`

### 4e. 产业链与板块共振分析

- **脚本**: `scripts/step4f_chain.py`
- **功能**:
  1. **板块共振**: 检查品种与其所属板块指数的涨跌一致性。
  2. **产业链联动**: 分析上游/下游/替代品的比价与趋势。
- **输出**: `output/.../step4/{CODE}/chain.json`

### 4f. 单品种报告生成 (Agent模式)

- **脚本**: `scripts/step4e_generate.py`
- **功能**: 汇总各维度数据 (含News, Tech, Option, Poly, Chain) 并生成 `prompt.md`。
- **Agent动作**:
  1. Agent 读取 `output/.../step4/{CODE}/prompt.md`。
  2. Agent 分析数据并编写 `output/.../step4/{CODE}/report.md`。
- **输出**: `prompt.md` (脚本生成) -> `report.md` (Agent生成)

---

**最终汇总**:

- 脚本: `step5_main.py` 在循环结束后汇总所有单品种报告。
- 输出: `step_result/step5_summary.md`

---

## Step 6: 持仓复盘

**目标**: 由 Agent 复盘当前持仓盈亏与风险

**脚本**: `scripts/step6_position.py`

**输出**: `step6_result.md`

---

## Step 7: 交易计划

**目标**: 由 Agent 制定具体可执行的交易计划

### 必须包含

#### 1. 操作条件 (入场信号)

- 触发价位
- 确认信号 (如: 突破后回踩确认)
- 时间窗口

#### 2. 排除条件 (不操作情况)

- 低开幅度限制 (如: 低开超过1%不追空)
- 跳空缺口限制
- 波动率异常 (如: 振幅超5%观望)
- 重大数据发布前后

#### 3. 仓位与风控

- 初始仓位
- 止损价位与最大亏损
- 止盈目标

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
│   └── step7_plan.py        # 交易计划
└── output/
    └── YYYYMMDD_review/
        ├── step0_data.json
        ├── step0_result.md
        ├── step1_polymarket.json
        ├── step1_result.md
        ├── step2_result.md
        ├── step3_result.md
        ├── step4_result.md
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
