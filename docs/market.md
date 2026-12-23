# 市场底稿和历史验证

在项目根目录执行。沿用 market 对取数、交付、落点、联动的确认。私有底稿留在 local/ 新目录，命令只打印结果或新建文件。用 python3 tools/market.py FLAT_JSON 可离线做阈值测试，平面输入未经核验，不用于正式交付。

## 取数和重算

1. 以截止日 D 为准，时间采用北京时间收盘后。python3 tools/market_breadth.py YYYYMMDD BREADTH_JSON 使用项目 Tushare 环境，输出五个日分子与分母、上涨占比和 MA20 广度。以每日行情为样本，停牌缺行影响样本构成。新股无完整历史会退出均线样本。接口到达 6000 行上限时先分交易所核实，不以截断样本代替全市场。
2. 将同口径、同观察日、同精度的观测按下述格式归入 JSON。关键计算写成等号开头的十进制四则表达式，使用 financial_rigor 复算，容差百万分之一。直接读数可写文字说明，不自动验证原始出处。不同转载必须归到同一原始发布方。available 是截至哪天已能获得该数，回放须用当时实际可得日，不能回填未来公告。
3. python3 tools/market_review.py SNAPSHOT --stocks STOCKS 输出 JSON。STOCKS 为 Tushare daily_basic 当日数组，每条包含 ts_code、trade_date、pe_ttm、dv_ttm。核对总行数与同日股票数，缺值不补零。结果含输入值、单源/双源/冲突、缺项、信号、风险解释、利差和估值截面。缺失与冲突不能投票，指标名称、单位、跨期组或公式有误时停止。观察日距截止日上限一般 7 天，Fed 周表 14 天，月度开户与发行 65 天，季度利润 150 天，工业利润 80 天，信用 65 天，基期再加一期。各指标的时间窗和阈值见两个专业 Skill。
4. 核心核验只比较登记的数值，不证明两条数据真实独立。个股截面目前仅支持单源，整体最高 PARTIAL。每个交付表格将观察日期和说明独立成列，数据列只放数值与单位，规则阈值、日历和覆盖率放说明列或正文。另执行 report_audit.py extract 和 verdict，不换样。不得将程序执行成功当作数据准出。

最小输入示例（合成数据，必然缺项）

```json
{"cutoff":"2025-01-02","facts":{"sofr_gap":{"observed":"2024-12-31","available":"2025-01-02","scope":"美国同日利差","unit":"bp","formula":"=(4.1-4.2)*100","sources":[{"origin":"示例发布方","ref":"示例表","value":-10}]}}}
```

| 字段 | 定义与单位 |
|---|---|
| fed_week, yen_week | 美联储净额、美元兑日元周变化，% |
| sofr_gap, gap_change, spread_month | SOFR 减上沿、该差周变化、美日两年利差月变化，bp |
| move, move_week | MOVE 收盘和最近完整周点差，点 |
| margin5, margin20 | 三所融资余额 5、20 日变化，% |
| bond10, bond_month, shibor_week | 10 年国债收益率 %、该收益率月变化 bp、隔夜周变化 bp |
| up_pct, up5, ma20 | 上涨占比、五日均值、MA20 上方占比，% |
| pe, pe_rank | 沪深300滚动 PE 倍、五年历史分位 % |
| volume_ratio, turnover_high | 成交额相对均值 倍，换手创新高用标志 0 或 1 |
| accounts, funds | 开户与主动权益发行月环比，% |
| earnings, industry, credit, loan | 全 A 非金融单季归母、规上工业利润累计、社融存量、实体人民币贷款余额同比，%。各配同范围上期字段，加后缀 _prior |

盈利与信用分别报告增速及相对上期的百分点变化。不能混用单季与累计、不同样本，不能将信用存量增速直接解释为信贷需求。只作为基本面背景，不在日频评级重复投票。

## 历史验证

python3 tools/market_replay.py ROOT YYYY-MM-DD 读取以下本地数据，截止日之后的数据不进入信号或结果。

- ROOT/index.json 和 pe.json 为 2018 年起沪深300的 Tushare index_daily 与 index_dailybasic 数组，分别需要 trade_date 和 close 或 pe_ttm。按接口上限分批去重。
- ROOT/marginYYYY.json 按年度保存 margin 数组，字段 trade_date、exchange_id、rzye。只计三所齐全日。ROOT 下 WALCL、WDTGAL、RRPONTSYD、SOFR、DFEDTARU 各一份两列 FRED CSV，日期升序，空值跳过。
- 2023 年首个交易日起每五个交易日观察一次，事件为随后五个收盘中任一点比观察收盘低至少 2%。估值滚动五年，融资推迟一交易日，美元指标至少滞后四个日历日，缺日不前填。跳过跨训练/检验分界的窗口。2023–24 训练，在至少十次触发的候选中选事件比例最高者，同分保留网格中靠前者。2025 年起只评估原阈值与训练候选。同步披露样本基准率、触发次数、命中与召回。不可根据检验期重新挑参数。
- 这是四个单项条件的事件研究，无交易收益模拟。历史数据可能被修订，滞后近似不能替代原始发布快照。没有覆盖完整组合、市场宽度及宏观低频票。只有训练期样本够且留出期改善稳定才考虑另行调整。未通过时保留描述性提示，禁止宣称择时有效。

正文抽检可使用 `python3 tools/market_review.py SNAPSHOT --stocks STOCKS --table`。底表取通过基本校验的输入，保留六位小数，仅用于展示与查找。数值复算使用原精度，审计状态、缺失和来源须回到 JSON 查询。不能用该表作第二来源。

## 国债期限核查

使用东方财富 RPTA_WEB_TREASURYYIELD 时，十年期用 `EMM00166466`，三十年期为 `EMM00166469`。在 bond10 和 bond_month 的每项来源中注明 field。引用含多列的链接时必须指定实际字段。核对 [中债收益率曲线](https://yield.chinabond.com.cn/cbweb-cbrc-web/cbrc/showCbrc) 同一观察日、同一期限及前月基期。转载相同曲线不能充作独立来源。

执行 `python3 tools/market_review.py SNAPSHOT --stocks STOCKS --eastmoney-curve RATES_JSON`，原始表须包含两个观察窗口。程序按上月同日或月末，取不晚于该日且相隔不超过七天的最近一行。须另查交易日历以防数据缺行。计算采用未舍入百分点相减再乘以一百。与快照不符时停止。输出 treasury_check 保留基期与当期日期、原始利率及月变化。更正期限后重新计算资金方向、盈利收益率利差和股息率差，同步更新正文和抽检。
