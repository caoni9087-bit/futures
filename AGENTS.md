# Daily Futures Market Review Workflow

期货市场每日复盘的自动化工作流程。

---

## 工作流程概览

```
Step 0: 宏观新闻与数据 (美元、黄金、原油等国际数据)
Step 1: 市场总览 (国内期货涨跌统计、板块排行)
Step 2: 板块轮动分析
Step 3: 品种精选 (并行三步)
  ├── 3a: 宏观新闻筛选
  ├── 3b: 技术面筛选
  └── 3c: 期权数据筛选
  → 取并集，多维度出现权重更高
Step 4: 具体品种分析 (新闻+期权+交易数据综合打分)
Step 5: 持仓复盘
Step 6: 交易计划 (含操作条件与排除条件)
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
│   ├── step1_result.md       # 市场总览
│   ├── step2_result.md       # 板块分析
│   ├── step3_result.md       # 品种筛选合并
│   ├── step3e_result.md      # 威科夫分析
│   ├── step4_result.md       # 品种分析
│   ├── step5_result.md       # 持仓复盘
│   └── step6_result.md       # 交易计划
├── step0_data.json           # 原始数据文件
├── step1_data.json
├── step3e_data.json
├── step3e_CU_wyckoff.png     # 威科夫图表
├── step3e_CU_report.md       # 威科夫详细报告
└── ...
```

---

## Step 0: 全球宏观数据 ✅

**目标**: 获取国际宏观数据，由 Agent 进行深度分析，输出对国内期货影响的判断

**脚本**: `scripts/step0_global.py`

```bash
python scripts/step0_global.py -o output/$(date +%Y%m%d)_review
```

### 数据来源 (yfinance)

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

### 工作流程

1. **数据获取**: 脚本从 yfinance/AkShare 获取数据，缓存到 SQLite。
2. **生成提示词**: 脚本为每个指数生成 `index-{KEY}.temp.md` 分析文件。
3. **Agent分析**: **Agent (IDE)** 读取这些提示词文件，结合自身知识进行综合分析。
4. **结果写入**: Agent 将分析结果直接填入 `step_result/step0_result.md` 的占位符区域 (`<!-- AGENT_ANALYSIS -->`)。

### 输出文件

```text
output/YYYYMMDD_review/
├── step_result/
│   └── step0_result.md        # 综合分析结果（由 Agent 填写）
├── index-DXY.temp.md          # 美元指数数据
├── index-VIX.temp.md          # 恐慌指数数据
├── index-GOLD.temp.md         # 黄金分析数据
├── index-WTI.temp.md          # 原油分析数据
└── ... (共15个指数)
```

> **说明**: 此步骤已实现完全的 Agent 驱动工作流，无需外部 LLM API 配置。

### 遇到的问题与解决方案

| 问题 | 原因 | 解决方案 |
|------|------|----------|
| akshare获取LME金属数据失败 | 接口不稳定/需要特殊依赖 | 切换到yfinance的COMEX铜(HG=F)和铜矿ETF(COPX) |
| A50期货数据无法获取 | 新华富时A50非公开接口 | 使用港股A50 ETF(2823.HK)、FXI、KWEB替代 |
| 数据缓存频繁请求 | 每次运行都重新获取 | 实现SQLite本地缓存，仅获取增量数据 |

### 分析框架

每个指数分析需回答:

1. **技术面**: 趋势、支撑阻力、形态
2. **当前状态**: 阶段、超买超卖
3. **影响判断**: 对哪些国内品种有影响，方向和程度
4. **关键结论**: 1-2句话多空判断

---

## Step 1: 市场总览 ✅

**目标**: 获取国内期货市场整体涨跌统计、板块排行、趋势品种，由 Agent 进行综合分析

**脚本**: `scripts/step1_macro.py`

```bash
python scripts/step1_macro.py -o output/$(date +%Y%m%d)_review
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
├── step1_market_result.md     # 市场总览分析结果
├── step1_market.temp.md       # LLM分析提示词
└── step1_data.json            # 原始API数据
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

## Step 2: 板块轮动分析 ✅

**目标**: 分析板块资金流向和轮动规律，由 Agent 预判下一热点

**脚本**: `scripts/step2_sector.py`

```bash
python scripts/step2_sector.py -o output/$(date +%Y%m%d)_review
```

### 数据来源

- 复用Step1的 `/polls/preview` 数据中的板块信息
- 备选: `/polls/api/trade/category` 获取完整板块分类

### 输出文件

```text
output/YYYYMMDD_review/
├── step2_sector_result.md     # 板块轮动分析结果
├── step2_sector.temp.md       # LLM分析提示词
└── step2_data.json            # 原始数据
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

## Step 3: 品种精选 (并行筛选)

### Step 3a: 宏观新闻筛选 ✅

**目标**: 从新闻资讯中提取期货品种影响判断，由 Agent 进行解读

**脚本**: `scripts/step3a_news.py`

```bash
python scripts/step3a_news.py -o output/$(date +%Y%m%d)_review
```

#### 数据来源 (优先级顺序)

1. **Gmail (Google Alerts)** - 优先
   - 需要配置: `scripts/gmail_token.json`
   - 查询: `from:googlealerts-noreply@google.com`
   - 解析HTML提取新闻标题和链接

2. **本地API** - 备选
   - 接口: `http://127.0.0.1:8000/ml/list`
   - 返回字段: `summary`, `date`, `goods`, `direction`

#### 输出文件

```text
output/YYYYMMDD_review/
├── step3a_news_result.md      # 新闻分析结果
├── step3a_news.temp.md        # LLM分析提示词
└── step3a_data.json           # 原始新闻数据
```

#### 遇到的问题与解决方案

| 问题 | 原因 | 解决方案 |
|------|------|----------|
| Gmail认证失败 | 未配置token.json | 添加setup_gmail_auth.py或复用gmail-reader skill的token |
| API返回空标题 | 字段名是`summary`不是`title` | 修正字段映射，使用`summary[:50]`作为标题 |
| HTML解析困难 | Google Alerts邮件结构复杂 | 使用正则匹配`<a href>`标签提取链接和标题 |

#### 分析框架

Agent 分析需回答:

1. **新闻分类与重要性**: 🔴重大/🟡中等/🟢轻微
2. **品种影响分析**: 品种+方向+逻辑
3. **新闻驱动的交易机会**: 2-3个建议
4. **风险提示**: 需回避的品种

---

### Step 3b: 技术面筛选 ✅

**目标**: 多维度技术分析，由 Agent 筛选技术形态突出的品种

**脚本**: `scripts/step3b_tech.py` → `util/tech_analysis.py`

```bash
python scripts/step3b_tech.py -o output/$(date +%Y%m%d)_review
```

#### 数据流程

```mermaid
graph LR
    A[/polls/good/list] --> B[获取86个主力合约号]
    B --> C[/polls/detail/CODE/MAIN_NO]
    C --> D[获取OHLCV数据]
    D --> E[计算技术指标]
    E --> F[生成信号评分]
```

#### API接口

| 接口 | 描述 | 返回字段 |
|------|------|----------|
| `/polls/good/list` | 获取所有主力合约 | `code`, `name`, `main_no` |
| `/polls/detail/{code}/{main_no}` | 获取合约OHLCV | `open_price`, `highest_price`, `lowest_price`, `close_price`, `deal_vol` |

#### 技术指标

| 类型 | 指标 | 计算方式 |
|------|------|----------|
| 趋势 | MA5, MA10, MA20 | 简单移动平均 |
| 趋势 | EMA12, EMA26 | 指数移动平均 |
| 动量 | MACD | EMA12 - EMA26, Signal=EMA9 |
| 动量 | RSI (14) | 相对强弱指数 |
| 动量 | KDJ | K/D/J随机指标 |
| 波动 | Bollinger Bands | 20日MA±2σ |
| 波动 | ATR (14) | 真实波幅 |

#### 信号评分规则

| 信号 | 多头分数 | 空头分数 |
|------|----------|----------|
| 趋势 (MA对齐) | +30 | -30 |
| MACD 金叉/死叉 | +20 | -20 |
| KDJ 低位/高位交叉 | +20 | -20 |
| RSI 超卖/超买 | +15 | -15 |
| 创20日新高/低 | +15 | -15 |
| 放量确认 | +10 | -10 |

**信号判定**: 得分≥30强烈看多, ≥15看多, ≤-15看空, ≤-30强烈看空

#### 输出文件

```text
output/YYYYMMDD_review/
├── step3b_tech_result.md    # 技术分析报告
└── step3b_data.json         # 完整分析数据
```

#### 遇到的问题与解决方案

| 问题 | 原因 | 解决方案 |
|------|------|----------|
| API参数错误 | `/detail/{code}/{days}`不对 | 正确API是`/detail/{code}/{main_no}` |
| 字段名不匹配 | API返回`open_price`等 | 修正column_map映射 |
| 数据不足 | 部分品种历史短 | 过滤`len(df) >= 5`的品种 |

---

### Step 3c: 期权数据筛选 ✅

**目标**: 通过期权数据筛选高波动/低波动品种，由 Agent 识别市场情绪极端值

**脚本**: `scripts/step3c_option.py` → `util/options_api_config.py`

```bash
python scripts/step3c_option.py -o output/$(date +%Y%m%d)_review
```

#### 数据来源

使用东方财富期权API获取各交易所期权数据：

| 交易所 | API代码 | 品种数量 |
|--------|---------|----------|
| 上期所 (SHFE) | 151 | 17个 |
| 大商所 (DCE) | 140 | 19个 |
| 郑商所 (CZCE) | 141 | 20个 |
| 上期能源 (INE) | 163 | 1个 |
| 广期所 (GFEX) | 226 | 5个 |

#### 信号规则

| 指标 | 条件 | 信号 | 策略建议 |
|------|------|------|----------|
| IV | > 50% | 高波动 | 卖权策略优势 |
| IV | < 20% | 低波动 | 买权性价比高 |
| PCR | > 1.5 | 极度看空 | 可能反弹 |
| PCR | < 0.5 | 极度看多 | 注意回调 |

#### 输出文件

```text
output/YYYYMMDD_review/
├── step3c_option_result.md  # 期权分析报告
└── step3c_data.json         # 完整数据
```

---

### Step 3d: 社交媒体筛选 (Twitter/Blog)

**目标**: 抓取并分析Twitter推文/博客内容，通过Agent提取市场情绪和关键观点。

**脚本**: `scripts/step3d_social.py`

**调用逻辑**:

1. Twitter: 调用 `node .../scrape-twitter-list.js --since today` -> 复制 `twitter-{Date}` 到 `twitter_data/`
2. Weibo: 调用 `node .../scrape-weibo-list.js --since today` -> 复制 `weibo-{Date}` 到 `weibo_data/`
3. **Agent分析**: 汇总推文和微博内容，进行深度情感与观点分析。

**输出**:

- `step_result/step3d_result.md`
- `step3d_data.json`

---

### Step 3e: 威科夫技术分析

**目标**: 由 Agent 基于威科夫理论对主力合约进行深度技术分析

**脚本**: `scripts/step3e_wyckoff.py`

**角色设定**: 理查德·D·威科夫 (Richard D. Wyckoff)

**数据来源**: 本地API (`/polls/good/list` + `/polls/detail/{code}/{contract}`)

**核心功能**:

1. **自动获取所有主力合约** - 使用 `--all` 参数分析全部品种
2. **威科夫事件自动检测** - 算法识别关键威科夫事件
3. **专业图表生成** - 带中文标注的威科夫市场结构图
4. **威科夫风格报告** - 以大师语气生成分析报告

**威科夫事件检测**:

| 事件代码 | 中文名称 | 检测逻辑 |
| -------- | -------- | -------- |
| SC | 恐慌抛售 | 放量急跌后企稳 |
| AR | 自动反弹 | SC后的技术性反弹 |
| ST | 二次测试 | 缩量回测低点 |
| Spring | 弹簧 | 假跌破支撑后快速收回 |
| LPS | 最后支撑 | 缩量回踩确认支撑 |
| SOS | 强势信号 | 放量突破阻力 |
| BC | 抢购高潮 | 顶部放量，散户狂热 |

**阶段识别**:

- Phase A: 停止下跌
- Phase B: 建立因果
- Phase C: 测试 (Spring)
- Phase D: 趋势确立
- Phase E: 趋势延续
- 派发区 Phase B: 高位构建派发

**命令用法**:

```bash
# 分析所有主力合约 (86个)
python scripts/step3e_wyckoff.py --all -o output/$(date +%Y%m%d)_review --days 500

# 分析指定品种
python scripts/step3e_wyckoff.py CU NI AU -o output/$(date +%Y%m%d)_review

# 限制分析数量
python scripts/step3e_wyckoff.py --all --limit 10 -o output/$(date +%Y%m%d)_review
```

**输出文件**:

| 文件 | 说明 |
| ---- | ---- |
| `step_result/step3e_result.md` | 汇总报告 (包含 Agent 综合分析) |
| `step3e_{CODE}_wyckoff.png` | 威科夫标注图表 |
| `step3e_{CODE}_report.md` | 威科夫风格分析报告 |
| `step3e_data.json` | 完整分析数据 |

### 合并逻辑

```text
品种权重 = 出现维度数量

筛选规则:
1. 高优先级 (≥3维度): 全部保留
2. 中优先级 (2维度): 按 IV (隐含波动率) 或 成交量比率 降序排列，取前5名
3. 低优先级 (1维度): 忽略
```

**输出**: `step_result/step3_result.md` (合并后的品种优先级列表)

---

## Step 4: 具体品种分析

**目标**: 由 Agent 对 Step 3 筛选的高权重品种进行深度分析

**分析维度**:

| 维度 | 数据来源 | 评分项 |
|------|----------|--------|
| 新闻面 | 近期相关新闻 | 利多/利空倾向 |
| 技术面 | 近1月K线数据 | 趋势、动能、位置 |
| 期权面 | PCR/IV/Greeks | 市场预期与情绪 |
| 资金面 | 持仓排名变化 | 主力动向 |
| 板块关联 | 所属板块表现 | 板块共振/分化 |
| 产业链 | 上下游品种 | 联动性、传导方向 |
| 替代品 | 竞争/替代品种 | 比价关系、套利空间 |
| A股关联 | 相关股票走势 | 龙头股、板块ETF共振 |
| Polymarket | 预测市场数据 | 多空观点分布、押注趋势 |

### Polymarket 情绪分析

**目的**: 查询Polymarket上相关预测市场，获取交易者观点分布

**搜索关键词映射**:

```text
品种 → 搜索关键词
沪镍 (NI) → "nickel price", "EV battery metals"
黄金 (AU) → "gold price", "gold $3000"
原油 (SC) → "oil price", "crude oil", "WTI"
铜 (CU) → "copper price", "copper demand"
大豆 (A) → "soybean", "agriculture commodities"
```

**分析要点**:

| 指标 | 说明 |
|------|------|
| Yes/No 分布 | 多空观点占比 |
| 成交量 | 市场关注度 |
| 价格变化 | 观点趋势变化 |
| 大户押注 | 头部交易者方向 |

**输出示例**:

```json
{
  "market_title": "Will gold reach $3000 by end of 2026?",
  "yes_price": 0.72,
  "no_price": 0.28,
  "volume": "$1.2M",
  "sentiment": "看多",
  "top_traders_bias": "多头主导"
}
```

**A股关联分析示例**:

```text
品种: 沪镍 (NI)

关联A股:
  - 华友钴业 (603799) → 镍钴龙头
  - 格林美 (002340) → 电池回收
  - 盛屯矿业 (600711) → 镍矿资源

关联ETF:
  - 有色金属ETF (512400)
  - 新能源ETF (516160)

分析要点:
  - 股期联动: 股票先行 or 期货领先
  - 资金共振: 北向资金流入 + 期货多头增仓
```

**产业链与替代品分析示例**:

```
品种: 豆油 (Y)

所属板块: 油脂链

上游品种:
  - 大豆 (A) → 压榨原料
  - 豆粕 (M) → 压榨副产品

下游关联:
  - 棕榈油 (P) → 直接替代品
  - 菜油 (OI) → 替代竞争

比价关系:
  - 豆棕价差: 判断替代需求
  - 豆菜价差: 区域消费偏好
```

**评分模板**:

```
品种: XXX
综合评分: X/10

├── 新闻评分: X/10
├── 技术评分: X/10
├── 期权评分: X/10
├── 资金评分: X/10
├── 板块共振: X/10
├── 产业链联动: X/10
└── 替代品比价: X/10

板块: XXX板块 (今日+X.X%)
上游: XXX (表现: +/-X%)
下游/替代: XXX, XXX (比价趋势: 扩大/收窄)

结论: 是否值得介入
```

**输出**: `step4_analysis_result.md`

---

## Step 5: 持仓复盘

**目标**: 由 Agent 复盘当前持仓盈亏与风险

**脚本**: `scripts/step5_position.py`

**输出**: `step5_position_result.md`

---

## Step 6: 交易计划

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

**输出**: `step6_plan_result.md`

---

## 文件结构

```text
futures/
├── AGENTS.md
├── scripts/
│   ├── step0_global.py      # 全球宏观 (DXY/Gold/Oil)
│   ├── step1_macro.py       # 市场总览
│   ├── step2_sector.py      # 板块分析
│   ├── step3a_news.py       # 新闻筛选
│   ├── step3b_tech.py       # 技术筛选
│   ├── step3c_option.py     # 期权筛选
│   ├── step3d_social.py     # 社交媒体筛选
│   ├── step3e_wyckoff.py    # 威科夫技术分析
│   ├── step3_merge.py       # 品种筛选合并
│   ├── step4_analysis.py    # 品种分析
│   ├── step4_polymarket.py  # Polymarket情绪
│   ├── step5_position.py    # 持仓复盘
│   └── step6_plan.py        # 交易计划
└── output/
    └── YYYYMMDD_review/
        ├── step0_data.json
        ├── step0_global_result.md
        ├── step1_data.json
        ├── step1_macro_result.md
        ├── step3_result.md
        └── ...
```

---

## 时间安排

| 时段        | 步骤                         |
| ----------- | ---------------------------- |
| 08:00-08:30 | Step 0 宏观新闻数据          |
| 08:30-09:00 | Step 1 市场总览              |
| 15:00-15:20 | Step 2 板块分析              |
| 15:20-15:50 | Step 3 品种筛选 (并行)       |
| 15:50-16:30 | Step 4 具体品种分析          |
| 20:00-20:30 | Step 5 持仓复盘              |
| 20:30-21:00 | Step 6 交易计划              |
