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
mkdir -p output/$(date +%Y%m%d)_review
```

---

## Step 0: 宏观新闻与数据

**目标**: 获取国际宏观数据和重大新闻

**数据内容**:

- 美元指数 (DXY)
- COMEX 黄金、白银
- WTI/布伦特原油
- LME 铜、镍等外盘金属
- 美国国债收益率
- VIX 恐慌指数

**新闻关注**:

- 美联储/央行政策
- 地缘政治事件
- 重要经济数据 (CPI, PMI, 就业)

**输出**:

- `step0_data.json`
- `step0_macro_news_result.md`

---

## Step 1: 市场总览

**脚本**: `scripts/step1_macro.py`

```bash
python scripts/step1_macro.py > output/$(date +%Y%m%d)_review/step1_data.json
```

**数据内容**:

- 市场涨跌统计
- 涨跌幅/板块排行
- 五连阳阴、跳空、多空增仓

**输出**: `step1_market_result.md`

---

## Step 2: 板块轮动分析

**脚本**: `scripts/step2_sector.py`

**输出**: `step2_sector_result.md`

---

## Step 3: 品种精选 (并行筛选)

### Step 3a: 宏观新闻筛选

- 根据宏观新闻影响筛选相关品种
- 如: 美元走弱 → 关注贵金属
- 输出: `step3a_news_picks.json`

### Step 3b: 技术面筛选

- 趋势突破、支撑阻力、量价配合
- 五连阳阴、创新高新低
- 输出: `step3b_tech_picks.json`

### Step 3c: 期权数据筛选

- PCR 异常、IV 极值
- 大单异动、持仓分布变化
- 输出: `step3c_option_picks.json`

### Step 3d: 社交媒体筛选

- 关注账号提及的品种/板块
- 微博: 期货大V、分析师、机构账号
- Twitter/X: 国际分析师、行业专家
- 情绪分析: 看多/看空倾向
- 输出: `step3d_social_picks.json`

### Step 3e: 威科夫技术分析

**角色设定**: 理查德·D·威科夫 (Richard D. Wyckoff)

**数据来源**: 本地API获取目标品种日线数据

**分析框架**:

1. **威科夫市场结构分析**
   - 威科夫价格周期 (吸筹/派发/趋势)
   - 五大阶段识别 (Phase A-E)
   - 威科夫三大定律 (供求/因果/努力vs结果)

2. **关键事件定位**
   - SC (恐慌抛售)
   - ST (二次测试)
   - Spring (弹簧/假跌破)
   - LPS (最后支撑)
   - SOS (强势信号)
   - UTAD (上冲回落)

3. **输出内容**
   - 当前所处阶段判断
   - 关键价位标注
   - 后市预测方向
   - 带中文标注的威科夫事件图

- 输出: `step3e_wyckoff_picks.json`

### 合并逻辑

```text
品种权重 = 出现维度数量
维度5 (全部命中) → 最高权重 ⭐⭐⭐⭐⭐
维度4 → 高权重 ⭐⭐⭐⭐
维度3 → 中权重 ⭐⭐⭐
维度2 → 低权重 ⭐⭐
维度1 → 最低权重 ⭐
```

**输出**: `step3_picks_result.md` (合并后的品种优先级列表)

---

## Step 4: 具体品种分析

**目标**: 对 Step 3 筛选的高权重品种进行深度分析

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

**脚本**: `scripts/step5_position.py`

**输出**: `step5_position_result.md`

---

## Step 6: 交易计划

**目标**: 制定具体可执行的交易计划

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
        ├── step3_picks_result.md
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
