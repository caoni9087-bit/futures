# Daily Futures Market Review Workflow

期货市场每日复盘的自动化工作流程。

> [!IMPORTANT]
> **Agent-Driven Architecture**: 本工作流采用 "Agent-Driven" 模式。
> 所有分析步骤 **不直接调用 LLM API**，而是由 Python 脚本生成数据和提示词文件 (`*_agent_prompt.md` / `*.temp.md`)，
> 然后由 **IDE Agent** 读取这些文件，结合自身知识进行综合分析，并将结果直接写入 `step_result/*.md`。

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
  ├── 4c: 期权数据筛选 (含中金所 IF/IH/IM)
  ├── 4d: 社交媒体筛选 (Twitter/Weibo)
  └── 4e: 威科夫技术分析
  → 运行 step4_merge.py 取并集，多维度出现权重更高
Step 5: 具体品种分析 (新闻+期权+交易数据综合打分)
Step 6: 持仓复盘
Step 7: 交易计划 (含操作条件与排除条件)
```

### 步骤依赖关系

| 步骤 | 依赖 | 说明 |
|------|------|------|
| Step 0 | 无 | 独立运行 |
| Step 1 | 无 | 独立运行 |
| Step 2 | 本地 API | 需要 `127.0.0.1:8000` 运行 |
| Step 3 | Step 2 | 复用 Step 2 的板块数据 |
| Step 4a-4e | 无 | 可并行运行 |
| Step 4 Merge | Step 4a-4e | 需要所有子步骤完成 |
| Step 5a-5f | Step 4 | 需要 `step4_merge_data.json` 或手动指定 `--codes` |
| Step 5d | Step 5a | 需要 `step5/{CODE}/news.json` |
| Step 5e | Step 5a-5d | 需要所有子步骤数据 |
| Step 5f | Step 5a-5e | 需要 `prompt.md` 汇总 |
| Step 6 | 无 | 独立运行，读取 `holds.json` |
| Step 7 | Step 5, Step 6 | 综合分析结果和持仓 |
| Step 8 | Step 5 | 读取 `step5/` 数据 |
| Step 9 | Step 0-7 | 汇总所有步骤 |

---

## 启动复盘

> [!WARNING]
> **Script Execution Path**: 必须从项目根目录的 `scripts/` 文件夹拉取执行脚本 (e.g., `python scripts/step0_global.py`)。
> **严禁**执行或参考任何 `auto/` 文件夹下的脚本，该目录下的脚本已被废弃，会导致不可预料的合并与路径错误。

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
| 中国 | 沪深300指数 | 000300.SS | IF标的 |
| 中国 | 上证50指数 | 000016.SS | IH标的 |
| 中国 | 中证1000指数 | 000852.SS | IM标的 |

### 工作流程 (Agent-Driven)

1. **数据获取**: 脚本从 yfinance 获取行情数据。
2. **生成提示词**: 脚本生成 `step0_agent_prompt.md` (含 Wyckoff 理论分析框架)。
3. **Agent分析 (Language: Chinese)**:
   - **Agent (IDE)** 读取 `step0_agent_prompt.md`，结合自身知识进行综合分析。
   - ⚠️ **不使用 LLM API**，完全依赖 Agent 自身能力。
   - **语言**: 必须使用中文。
4. **结果写入**: Agent 将分析结果直接写入 `step_result/step0_result.md` 的 `<!-- AGENT_ANALYSIS_START -->` 至 `<!-- AGENT_ANALYSIS_END -->` 区域。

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
   - **核心任务**: Agent 必须综合新闻数据，生成深度分析内容并 **彻底替换** `output/.../step_result/step4a_result.md` 文件中的 `<!-- AGENT_ANALYSIS_START -->` 和 `<!-- AGENT_ANALYSIS_END -->` 之间的占位符内容。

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
   - 将分析填入 `output/.../step_result/step4b_result.md` 的适当位置。

---

### Step 4c: 期权数据筛选

**目标**: 通过期权数据识别市场情绪极端值 (覆盖 SHFE, DCE, CZCE, INE, GFEX, CFFEX)。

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
   - 将分析填入 `output/.../step_result/step4c_result.md` 的适当位置。

---

### Step 4d: 社交媒体筛选 (Twitter/Weibo)

**目标**: 捕捉散户情绪与聪明钱观点。

1. **获取数据**:

   ```bash
   python scripts/step4d_social.py -o output/$(date +%Y%m%d)_review --since today
   ```

   *输出*: `output/.../step4d_data.json` (含推文/微博内容)

2. **Agent分析 (Language: Chinese)**:
   - 读取 `step4d_data.json` 或 `step4_result.md` 中的原文内容。
   - 对比 Twitter (海外叙事) 与 Weibo (国内情绪) 的异同。
   - 提取: 热门标签 (Tags)、一致性预期、反向指标 (如散户狂热)。

3. **写入结果**:
   - **核心任务**: Agent 必须综合社媒数据，并在 `output/.../step_result/step4_result.md` (或 `step4d_result.md`，视最新脚本输出名称而定) 中， **彻底替换** `<!-- AGENT_ANALYSIS_START -->` 和 `<!-- AGENT_ANALYSIS_END -->` 之间的占位符内容。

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

> [!CAUTION]
> **参数格式**: `--codes` 和 `--steps` 均使用 `nargs="+"`，**必须用空格分隔**，不能用逗号。
> - ✅ 正确: `--codes SC PS PG --steps 5a 5b 5c`
> - ❌ 错误: `--codes SC,PS,PG --steps 5a,5b,5c` (会被当作单个字符串，静默跳过所有子步骤)
>
> **批量运行多个品种时**，建议逐个运行以确保每个品种的浏览器爬虫独立执行：
> - ✅ 推荐: `for code in SC PS PG; do python scripts/step5_main.py --dir ... --codes $code --steps 5a 5b 5c; done`

### Step 5a: 专项新闻分析 (EastMoney)

1. **获取数据**:

   ```bash
   python scripts/step5_main.py --dir output/$(date +%Y%m%d)_review --codes {CODE} --steps 5a
   ```

   *说明*: 调用外部脚本 `/Users/daniel/Desktop/gy/website-scraper/other-task/eastmoney-task/scrape-eastmoney-futures.js` 抓取新闻/库存/股吧数据。`step5a_news.py` 会自动过滤掉所有东方财富的广告、免责声明等无用文本，提炼出单句核心摘要并写入 `news.json`。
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
   python scripts/step5_main.py --dir output/$(date +%Y%m%d)_review --codes {CODE} --steps 5b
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
   python scripts/step5_main.py --dir output/$(date +%Y%m%d)_review --codes {CODE} --steps 5c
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
   python scripts/step5_main.py --dir output/$(date +%Y%m%d)_review --codes {CODE} --steps 5d
   ```

   *输出*: `output/.../step5/{CODE}/poly.json`, `output/.../step5/{CODE}/poly_prompt.md`

2. **Agent分析 (Language: Chinese)**:
   - 读取 `poly_prompt.md`，寻找与该品种高度相关的预测合约。
   - 提取每个预测合约的 **Yes/No 概率** 和 **具体价格目标**。
   - **核心任务**: Agent 必须综合上述数据，生成深度分析内容并 **彻底替换** 结果文件中的 `<!-- AGENT_ANALYSIS_START -->` 和 `<!-- AGENT_ANALYSIS_END -->` 之间的占位符内容。
   - **注意**: Polymarket 价格基于美元 (USD)，国内期货基于人民币 (RMB)。
   - **禁止混淆**: 严禁直接对比数值，必须进行汇率换算后再对比涨幅空间。

3. **内幕交易标记 (Insider Trading Flag)** 🚨:
   - 当检测到以下条件时，必须标记为 **"高度疑似内幕交易"**:
     - 订单失衡比 > 5x (极端单边持仓)
     - 单一钱包占总量 > 50%
     - 价格突变 > 30% 与公开信息不一致
     - 重大新闻前出现大额单笔订单 (> $100k)
   - 标记格式: `🚨 高度疑似内幕`

4. **常见品种代码冲突 (Code Collisions)** ⚠️:
   - **SI**: 在 Polymarket 中 `SI` 代表国际白银 (Silver)，在国内期货中代表工业硅。
     - **Fix**: Agent 必须将预测市场中的 `SI` 数据路由至 `AG` (白银) 的分析中。
   - **Industrial Silicon (工业硅)**: 若 Polymarket 缺乏直接品种数据，Agent 应使用 **原油 (CL)**、**半导体/地缘 (台海/晶圆需求)** 以及 **宏观经济 (S&P 500)** 的博弈数据作为替代分析 (Proxy Analysis)。

5. **Dashboard 数据读取**:

   - `scripts/step8_dashboard.py` 会直接读取 `poly.json`，并自动将核心数据渲染成精美的HTML直接嵌入分析仪表盘中，完全抛弃了独立的转换脚本。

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

3. **自动化填充 (可选)**:
   - 运行自动化脚本批量读取所有品种的 `prompt.md` 并生成结构化的初步分析报告，同时填充 Polymarket 分析占位符，以大幅节省 Agent 的手动编写时间:

   ```bash
   python scripts/fill_step5_analysis.py --dir output/$(date +%Y%m%d)_review
   ```

   > [!NOTE]
   > 默认跳过已有报告。若重新运行 Step 5 后需覆盖旧报告，使用 `--force` 参数。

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
     python scripts/step6_position.py -o output/$(date +%Y%m%d)_review
     ```

   > [!CAUTION]
   > `step6_position.py` 使用 `-o` 或 `--output` 参数指定输出目录，**不是** `--dir`。不带参数会报错。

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

   > [!CAUTION]
   > `step7_plan.py` 使用 `--dir` 参数（**不是** `-o`）。
   > ```bash
   > python scripts/step7_plan.py --dir output/$(date +%Y%m%d)_review
   > ```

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

> [!IMPORTANT]
> **Step 8 / Step 9 Prerequisite**: 在执行 Step 8 或 Step 9 **之前**，Agent 必须先阅读本节关于 **Step 8 与 Step 9 的边界**、**Step 9 输出结构** 和 **Checklist** 的说明。
> 如果未先阅读这些规则，极易出现以下问题：
> - 把 Dashboard 数据原样堆进 Overview Report
> - 在 Step 9 中写死重点品种代码
> - 在关注品种区域输出 Markdown 痕迹或占位文案
> - 输出与当前约定格式不一致的 HTML 报告

### Step 8 与 Step 9 的边界 [IMPORTANT]

为避免 Dashboard 与 Overview Report 互相重复、职责混乱，必须明确区分 Step 8 与 Step 9 的定位：

#### A. Step 8 Dashboard 的定位

**Step 8 = 数据型仪表盘 (Data Dashboard)**

- 目标是把 Step 5 的多维分析数据做成**可视化浏览面板**。
- 重点是：
  - 图表
  - 指标
  - 分品种卡片
  - 预测市场原始结构化数据
  - 威科夫图像展示
- Step 8 更像“研究终端 / 面板 / 看板”，而不是最终投研报告。

**Step 8 应重点展示**：
- Price / MA / RSI / MACD 等技术信息
- Option 的 IV / PCR / Greeks / Surface 等
- Polymarket 的 Yes/No / 大额挂单 / 订单失衡 / 内幕标记
- Wyckoff 图像与摘要
- News 的清洗摘要与情绪标签

**Step 8 不强求**：
- 完整宏观叙事
- 全盘市场总结
- 跨品种统一的结论式写法
- 明日交易总计划
- 持仓复盘

#### B. Step 9 Overview 的定位

**Step 9 = 报告型总览 (Narrative Overview Report)**

- 目标是把 Step 0 到 Step 7 的结果重新组织为一份**可阅读、可汇报、可分享**的终极 HTML 报告。
- Step 9 的重点不是“展示尽可能多的数据”，而是：
  - 提炼结论
  - 解释逻辑
  - 统一框架
  - 输出风险与执行建议

**Step 9 应重点展示**：
- Step 0 宏观结论
- Step 1 聪明钱与预测市场方向
- Step 2 当前盘面与市场情绪
- Step 3 板块轮动
- Step 4/5 提炼后的重点品种推演
- Step 6 持仓复盘
- Step 7 明日交易计划
- Step 9 Macro 对下一步市场的整体预判

**Step 9 不应照搬 Step 8**：
- 不应复制大量原始指标
- 不应贴完整 Polymarket 明细清单
- 不应贴过多新闻原文
- 不应把 Dashboard 式的所有数据卡全部塞进总览报告

#### C. Step 8 → Step 9 的衔接原则

Step 9 可以参考 Step 8 的数据，但不能简单复制 Step 8 的展示形式。正确关系应为：

- **Step 8 提供“数据与可视化素材”**
- **Step 9 提供“结论与叙事整合”**

具体来说：

1. **Step 8 中适合直接复用到 Step 9 的内容**
   - 威科夫图 (`step4e_{CODE}_wyckoff.png`)
   - Step 5d 已提取出的 Polymarket 品种关联结果
   - Step 5 的结构化 JSON 指标

2. **Step 8 中不应直接原样搬到 Step 9 的内容**
   - 详细 Yes/No 概率清单
   - 大量重复的新闻标题列表
   - 过细的技术指标原始表格
   - 仪表盘式组件布局

3. **Step 9 对 Step 8 数据的正确处理方式**
   - 看到数据后，要进行总结、筛选、压缩、归纳。
   - 例如：
     - Step 8 中 Polymarket 显示 10 条原油合约明细
     - Step 9 中只需总结成：
       - “预测市场高度关注原油上破与地缘风险，短线事件驱动特征明显。”

#### D. 当前推荐的工作流

```bash
# 先完成 Step 5 和 Step 8 的数据沉淀
python scripts/parse_poly.py --dir output/$(date +%Y%m%d)_review
python scripts/step8_dashboard.py --dir output/$(date +%Y%m%d)_review

# 再进入 Step 9 的 prompt + fragment + assemble
python scripts/step9_overview.py --dir output/$(date +%Y%m%d)_review --mode prompt
# Agent 完成 *.html_fragment
python scripts/step9_overview.py --dir output/$(date +%Y%m%d)_review --mode assemble
```

#### E. 交付物边界

- `dashboard.html` = 研究面板 / 数据浏览 / 品种卡
- `{date}_overview.html` = 最终汇报报告 / 总览结论 / 交易前瞻

两者可以共存，但**不能互相替代**。

## Step 8: 品种分析仪表盘 (Analysis Dashboard)

> [!TIP]
> 执行 Step 8 前，请先阅读上方 **Step 8 与 Step 9 的边界 [IMPORTANT]**。

**目标**: 将 Step 5 的多维度分析数据可视化，为每个品种生成深度分析面板。
**注意**: 本涵盖仅展示**分析数据** (Analysis Data)，**不包含** 持仓复盘 (Step 6) 和 交易计划 (Step 7)。

**核心规则**:

1. **全中文展示**: 仪表盘的所有标题、标签、说明必须使用中文。
2. **威科夫分析 (Wyckoff)**: 独占整行 (`col-12`)，展示该品种的 Wyckoff 阶段图 (PNG, `max-height: 500px`) 及分析报告摘要。
3. **预测市场 (Polymarket)**: 独占整行 (`col-12`)，位于威科夫上方。展示:
   - **Yes/No 概率**: 每个预测合约的精确百分比 (如 `看涨(Yes) 37% / 看跌(No) 63%`)。
   - **价格目标**: 明确的价格突破/跌破目标 (如 `突破高点 $120`)。
   - **大额订单**: 显著的买卖挂单 (💰)。
   - **订单失衡**: 极端买/卖方失衡 (⚖️)。
   - **内幕交易标记**: `🚨 高度疑似内幕` 红色徽章。
   - 分类展示: 🔥 向上突破预期 / 🧊 向下突破预测 / 🌍 宏观地缘事件。
4. **相关新闻 (News)**: 由 Agent 从 `news.json` 中提取摘要标题（非原始 HTML 标题）。

5. **获取数据**:
   - 读取 `step5` 目录下的所有子文件夹 (各品种数据)。
   - 聚合内容:
     - **News**: 情绪评分与摘要 (由 Agent 生成 `news.json`)。
     - **Tech**: 关键指标 (MACD, MA, RSI) 与信号。
     - **Option**: IV, PCR, Volatility Surface。
     - **Chain**: 板块共振与产业链地位。
     - **Polymarket**: 由 `parse_poly.py` 从 `poly_prompt.md` 提取 → `step_result/step5d_{CODE}_poly_result.md`.
     - **Wyckoff**: 从 `step_result` 目录索引 `step4e_wyckoff` 图表与报告。

6. **生成页面**:

   ```bash
   # Step 1: 提取 Polymarket 数据为 Dashboard 格式
   python scripts/parse_poly.py --dir output/$(date +%Y%m%d)_review
   # Step 2: 生成 Dashboard HTML
   python scripts/step8_dashboard.py --dir output/$(date +%Y%m%d)_review
   ```

   *输出*: `output/.../dashboard.html`

7. **展示内容**:
   - **Analysis Card**: 综合评分与多空方向。
   - **Data Visuals**:
     - 价格趋势与均线 (Price vs MAs).
     - 期权情绪仪表盘 (Sentiment Gauge).
     - 关键新闻列表 (Highlighted News, Agent-cleaned).
     - 预测市场概率 (Prediction Market Odds, 含 Yes/No % 和内幕标记).
     - 威科夫形态图 (Wyckoff Chart, 独占整行).

---

## Step 9: 全局复盘与报告生成 (Overview Report) ✅

> [!TIP]
> 执行 Step 9 前，请先阅读上方 **Step 8 与 Step 9 的边界 [IMPORTANT]**、**Step 9 输出结构** 与 **Step 9 Checklist**。

**目标**: 汇总 Step 0 到 Step 7 的所有结果，生成一份包含宏观信息、当前盘面、热点板块、重点获选品种深度分析（含威科夫推演）及全盘预测的终极 HTML 报告，并上传至服务器。

本步骤采用 **"Modular Assembly"** 模式，分为三个阶段：

### Step 9a: 生成分析提示词 (Prompt Generation)

**脚本**: `scripts/step9_overview.py --mode prompt`

```bash
python scripts/step9_overview.py --dir output/$(date +%Y%m%d)_review --mode prompt
```

- **功能**:
  - 自动从**当日流水线结果**中动态识别重点品种，禁止手写固定代码示例。
  - 重点品种识别优先级：
    1. `step4_merge_data.json` 的 `high` / `medium`
    2. `step4_result.md`
    3. `step5/` 子目录中的实际分析结果
    4. `step7_result.md`
  - 生成以下提示词文件：
    - `step_result/step9_html_fragments_prompt.md`
    - `step_result/step9_macro_prompt.md`
    - `step_result/step9_{CODE}_prompt.md`

- **当前 Prompt 覆盖范围**:
  - `step9_html_fragments_prompt.md` 必须覆盖：
    - `step0_result.md`
    - `step1_result.md`
    - `step2_result.md`
    - `step3_result.md`
    - `step6_result.md`
    - `step7_result.md`
  - `step9_{CODE}_prompt.md` 必须明确引用：
    - Step 1 预测市场摘要
    - Step 4 多维筛选信号
    - Step 5 单品种分析结果
    - Step 7 交易计划
    - Step 4e 对应品种威科夫详细报告与图表

### Step 9b: Agent 深度分析与片段转换 (Analysis & Fragment Conversion)

**核心任务**: Agent (IDE) 读取 9a 生成的提示词文件，输出可直接嵌入的 HTML 片段。

#### 9b-1. 公共模块 HTML 片段

至少生成以下 HTML 片段：

- `step_result/step0_result.html_fragment`
- `step_result/step1_result.html_fragment`
- `step_result/step2_result.html_fragment`
- `step_result/step3_result.html_fragment`
- `step_result/step6_result.html_fragment`
- `step_result/step7_result.html_fragment`
- `step_result/step9_macro_result.html_fragment`

**要求**:
- 全中文展示。
- 不保留 `_请根据数据填写_`、`Prompt Available`、`Report Pending` 等占位文字。
- 使用标准 HTML 标签（`div` / `table` / `ul` / `li` / `p`），不要依赖 Markdown 降级回退。

#### 9b-2. 单品种 HTML 片段

对每个动态识别出的重点品种，生成：

- `step_result/step9_{CODE}_result.html_fragment`

**当前标准输出结构**（必须尽量复现）:

1. **原始分析总览**
   - 展示该品种的技术方向、技术评分、当前价格、期权信号、平均 IV、板块共振等核心字段。

2. **驱动与关注点**
   - 仅保留与目标品种最相关的 Step 4 / Step 5 信号摘要。
   - **禁止**在该区域展示“新闻摘要”小节。
   - 应按信号类别组织成标准 HTML 列表，而不是 Markdown 原文。

3. **预测市场补充**
   - **不要输出详细合约数据堆砌**。
   - **不要原样贴 Polymarket Markdown / HTML 源文本**。
   - 仅输出与该目标品种直接相关或高度相关的**总结性结论**，例如：
     - 市场是否在交易该品种的向上突破 / 向下风险
     - 是否存在异常订单失衡 / 大额挂单
     - 是否明显受地缘或宏观 突发消息驱动
   - 最终应是一段或数段简洁总结，而不是逐条明细表。

4. **威科夫结论摘要**
   - 用一句或一段话说明：在原有新闻 / 技术 / 期权 / 情绪 / 预测市场分析基础上，再引入威科夫结构做阶段确认。

5. **威科夫深度解读**
   - 必须包含以下三个小节：
     - **【观察】**
       - 当前处于威科夫哪个阶段（吸筹 / 派发 / 上涨 / 下跌）
       - 关键事件（SC / AR / ST / Spring / UTAD / SOW 等）
       - 成交量与价格的配合关系
     - **【解读】**
       - 当前阶段的市场含义
       - 主力资金更可能在吸货、出货还是洗盘
     - **【预期】**
       - 下一步最可能演变到什么阶段
       - 关键确认信号是什么

6. **执行建议**
   - 结合 Step 7 的同品种计划生成最终执行建议。
   - 使用标准 HTML（`h5` / `ul` / `li` / `p`）。
   - **禁止**在最终报告中出现如下原始占位句：
     - `Step 5 最终分析报告尚未补写...`
     - `（未找到该品种的 Step 5 Agent 报告）`
   - 如果缺少 Step 5 最终结论，应改写为更自然的风险控制表达，例如：
     - `等待更多共振信号确认后再执行，优先轻仓、严格风控。`

### Step 9c: 最终报告组装与上传 (Assembly & Upload)

**脚本**: `scripts/step9_overview.py --mode assemble`

```bash
python scripts/step9_overview.py --dir output/$(date +%Y%m%d)_review --mode assemble
```

- **功能**:
  - 优先读取 `.html_fragment` 文件并直接嵌入。
  - 若缺少 `step9_{CODE}_result.html_fragment`，脚本会自动回退到**结构化 HTML fallback**，而不是简单展示 Markdown。
  - fallback 当前会自动生成：
    - 原始分析总览
    - 驱动与关注点
    - 预测市场补充（总结版）
    - 威科夫结论摘要
    - 【观察】 / 【解读】 / 【预期】
    - 执行建议

### Step 9d: HTML 输出质量要求 [UPDATED]

为保证其他 Agent 能稳定复现当前 Step 9 的输出格式，必须额外遵循以下规则：

1. **必须纳入 Step 1 / Step 6 / Step 7**
   - 最终总览报告不能只展示 Step 0 / 2 / 3 / 重点品种。
   - 必须显式展示：
     - `step1_result` → 预测市场与聪明钱线索
     - `step6_result` → 当前持仓复盘
     - `step7_result` → 明日交易计划

2. **重点品种必须动态获取**
   - 严禁在 Step 9 中写死 `SC / AG / FU` 之类固定示例。
   - 必须从当日流水线结果中自动识别。

3. **最终报告必须是“HTML 报告”，不是 Markdown 拼贴**
   - 重点品种区域中的：
     - 驱动与关注点
     - 预测市场补充
     - 执行建议
     都必须是标准 HTML，而不能保留 Markdown 痕迹。

4. **预测市场补充必须“总结化”**
   - 不需要详细合约数据。
   - 不需要大段 Yes/No / 挂单 / 赔率明细。
   - 只保留与目标品种直接相关的预测市场结论。

5. **移除关注品种中的新闻摘要**
   - 重点品种区域中不应再出现 `新闻摘要` 小节。
   - 新闻只作为内部分析输入，不作为当前 Step 9 重点品种卡片的显式输出模块。

6. **控制图片体积**
   - 威科夫图嵌入最终 HTML 时，必须先压缩 / 缩放。
   - 建议宽度不超过 1200px，并使用压缩后的 JPEG/Base64。

7. **建议执行顺序**
   ```bash
   python scripts/step9_overview.py --dir output/$(date +%Y%m%d)_review --mode prompt
   # Agent 完成所有 *.html_fragment
   python scripts/step9_overview.py --dir output/$(date +%Y%m%d)_review --mode assemble
   ```

**脚本**: `scripts/step9_overview.py --mode assemble`

```bash
python scripts/step9_overview.py --dir output/$(date +%Y%m%d)_review --mode assemble
```

- **功能**:
  - **优先读取 HTML 片段**: 脚本将自动检测是否存在 `.html_fragment` 文件。如果存在，则直接嵌入这些经过 Agent 精准排版的 HTML。
  - **降级回退**: 如果不存在 HTML 片段，则读取原始 `.md` 文件并进行基础转换，确保报告不留白。
  - 生成最终的复盘 HTML 报告并上传。

### Step 9e: 执行 Checklist [NEW]

其他 Agent 在执行 Step 9 时，必须逐条核对以下 Checklist：

#### 9e-1. 执行前检查
- [ ] 已阅读 **Step 8 与 Step 9 的边界 [IMPORTANT]**
- [ ] 已确认 Step 0 / 1 / 2 / 3 / 4 / 5 / 6 / 7 的输出文件是否齐全
- [ ] 已确认 `step4_merge_data.json`、`step5/`、`step7_result.md` 可用于动态识别重点品种
- [ ] 未在 Step 9 中手写固定重点品种代码

#### 9e-2. Prompt 阶段检查
- [ ] 已运行 `python scripts/step9_overview.py --dir output/... --mode prompt`
- [ ] 已生成 `step9_html_fragments_prompt.md`
- [ ] 已生成 `step9_macro_prompt.md`
- [ ] 已为每个动态识别出的重点品种生成 `step9_{CODE}_prompt.md`

#### 9e-3. 公共 HTML 片段检查
- [ ] 已生成 `step0_result.html_fragment`
- [ ] 已生成 `step1_result.html_fragment`
- [ ] 已生成 `step2_result.html_fragment`
- [ ] 已生成 `step3_result.html_fragment`
- [ ] 已生成 `step6_result.html_fragment`
- [ ] 已生成 `step7_result.html_fragment`
- [ ] 已生成 `step9_macro_result.html_fragment`

#### 9e-4. 单品种 HTML 片段检查
对每个 `step9_{CODE}_result.html_fragment`，确认包含：
- [ ] 原始分析总览
- [ ] 驱动与关注点
- [ ] 预测市场补充（总结版，不是明细堆砌）
- [ ] 威科夫结论摘要
- [ ] 【观察】
- [ ] 【解读】
- [ ] 【预期】
- [ ] 执行建议

#### 9e-5. 内容质量检查
- [ ] 重点品种来自动态识别，而非硬编码
- [ ] 关注品种区域中**没有** `新闻摘要` 小节
- [ ] 预测市场补充是总结性结论，而不是 Yes/No 明细列表
- [ ] 驱动与关注点 / 预测市场补充 / 执行建议 都是标准 HTML，而不是 Markdown 痕迹
- [ ] 最终报告中**没有** `Prompt Available` / `Report Pending` / `_请根据数据填写_` 等占位语
- [ ] 最终报告中**没有** `Step 5 最终分析报告尚未补写...` 之类原始占位句

#### 9e-6. Assemble 后检查
- [ ] 已运行 `python scripts/step9_overview.py --dir output/... --mode assemble`
- [ ] 已生成 `{date}_overview.html`
- [ ] 总览报告包含 Step 1 / Step 6 / Step 7
- [ ] 威科夫图已压缩嵌入，HTML 体积未明显失控
- [ ] 最终 HTML 更像“报告”，而不是“数据拼贴”


---
---

## 文件结构

```text
futures/
├── AGENTS.md
├── scripts/
│   ├── step0_global.py       # 全球宏观 (DXY/Gold/Oil)
│   ├── step1_polymarket.py   # 预测市场
│   ├── step2_macro.py        # 市场总览
│   ├── step3_sector.py       # 板块分析
│   ├── step4a_news.py        # 新闻筛选
│   ├── step4b_tech.py        # 技术筛选
│   ├── step4c_option.py      # 期权筛选
│   ├── step4d_social.py      # 社交媒体筛选
│   ├── step4e_wyckoff.py     # 威科夫技术分析
│   ├── step4_merge.py        # 品种筛选合并
│   ├── step5_analysis.py     # 品种分析
│   ├── step5f_chain.py       # 产业链分析
│   ├── step5d_polymarket.py  # Polymarket情绪 (含内幕交易标记)
│   ├── fill_step5_analysis.py# 自动批量填充 Step 5 Agent 分析报告
│   ├── step6_position.py     # 持仓复盘
│   ├── step7_plan.py         # 交易计划
│   ├── step8_dashboard.py    # 仪表盘生成
│   └── step9_overview.py     # 全局复盘与HTML报告生成/上传
└── output/
    └── YYYYMMDD_review/
        ├── step0_data.json
        ├── step_result/
        │   ├── step0_result.md
        │   ├── step1_result.md
        │   ├── step2_result.md
        │   ├── step3_result.md
        │   ├── step4_result.md
        │   ├── step5d_{CODE}_poly_result.md  # [NEW] Polymarket HTML
        │   └── ...
        ├── step5/{CODE}/
        │   ├── poly_prompt.md   # Agent 提示词 (含 JSON 数据)
        │   ├── poly.json         # 原始 Polymarket 数据
        │   └── news.json         # Agent 清洗后的新闻
        ├── dashboard.html        # 品种分析仪表盘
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
| 21:10-21:20 | Step 9 全局复盘总结与上传     |
