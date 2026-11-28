# 纳指 100 的 200 日均线择时，以及重新站上线的机会

Codex 由 OpenAI 开发。OpenAI 与本研究涉及的 NVIDIA 有算力业务往来。回测与行情截至 2026-11-27 常规交易 13:00 ET 半日收盘，宏观与新闻信息截至 11/28 美东下午。

**用收盘信号在次日开盘切换 VTI 和 TQQQ，2010 年以来复合年化收益 34.80%，最大收盘回撤 63.22%。一直持有 VTI 为 13.81% 和 35.00%，一直持有 TQQQ 为 38.53% 和 81.66%。** 结果适用于两只 ETF 之间轮换的那部分资金。按当前信号应持有 VTI。此方案涉及每日三倍杠杆 ETF，采纳需要 Shuai 明确修改原有约束。

## 用 go-stock 回测

| 2010/02/11 至 2026/11/27 | 年化收益 | 最大回撤 | 最大回撤峰值 → 谷底 | 每 $1 期末价值 |
|---|---:|---:|---|---:|
| 持有 VTI | 13.81% | −35.00% | 2020/02/19 → 03/23 | $8.78 |
| 均线上持 TQQQ、下持 VTI | 34.80% | −63.22% | 2020/02/19 → 03/23 | $150.58 |
| 持有 TQQQ | 38.53% | −81.66% | 2021/11/19 → 2022/12/28 | $238.08 |

以 4,225 个共同收盘比较，每组起点相同，股息再投资。用 go-stock 固定提交的 smaValues 对 Nasdaq-100 价格指数（NDX）生成含当日的 200 个交易日简单均线。上一交易日收盘严格高于均线则目标为 TQQQ，严格低于则为 VTI；恰好相等沿用前一持仓。首日收盘统一建立起始仓位，轮换组用此前已知信号，均线有 200 日预热。之后仅在目标改变时于次日开盘卖旧买新。旧仓承担隔夜价格变化，新仓承担开盘至收盘的变化。复权开盘=原始开盘×当日复权收盘/当日收盘。ETF 使用真实基金行情，已反映拆股、分配及基金运营成本，基准回测未计个人交易摩擦、税或额外现金流。[go-stock 均线函数](https://github.com/ArvinLovegood/go-stock/blob/5b64950e162c8b592e6f4c5d092e18c4ade0263c/frontend/src/components/kline/calc.ts#L3-L15) · [TQQQ 的每日目标](https://www.proshares.com/our-etfs/leveraged-and-inverse/tqqq) · [行情来源](data/sources_web_20261127.json)

年化收益用期末净值除以期初净值后，按实际日数折年复合。最大回撤取每日收盘净值相对先前最高收盘的最大跌幅。2020 年快速下跌时，离开 TQQQ 仍要在下一开盘成交，换回 VTI 仍承担股市下跌。用 1,750 美元在高点举例，策略同幅回撤约损失 1,106 美元。较缓慢的跌势中效果不同，2022 全年 VTI −19.52%、TQQQ −79.09%、切换 −44.69%，随后 2023 年分别为 +26.05%、+198.05%、+124.76%。历史起点由 TQQQ 实际上市历史决定，未覆盖 2000 年及 2008 年大跌，样本收益不宜当作长期收益假设。[净值及回撤结果](out/summary.json) · [逐日净值](out/wealth.csv)

![上图为三种策略每投入一美元的对数净值，下图为逐日收盘回撤。](figures/wealth_drawdown.png)

上图从相同本金开始，下图每个圆点标出相应策略的最深回撤。三条曲线均采用零额外交易成本口径。

全期切换 101 次。100 个相邻切换间隔中有 58 个不超过五个交易日，显示指数在均线附近反复穿越的换手压力。如果每次卖出、买入各承受 5 bp 成交摩擦，切换策略年化降至 **33.99%**，最大回撤 **63.33%**；各 10 bp 为 **33.19%**、**63.44%**。若延到信号次日收盘成交，零摩擦年化为 **32.59%**、最大回撤 **62.90%**。情景均不额外计首次建仓与期末平仓摩擦。应税账户的成本取决于每笔盈亏与个人税率。[全部 101 次换仓](out/summary.json)

## 28,099 固定点位和每日变化的门槛

11/27 NDX 收于 **26,726.39**，200 日线约 **28,098.60**。达到固定 28,099 点需要涨 **5.14%**。周一 11/30 的收盘信号门槛约为 **28,116**，需涨 **5.20%**。推导：用 x 表示周一收盘，x 高于当天的 200 日线等价于 200x > 前 199 个收盘之和 + x，亦即 x 高于前 199 个收盘的平均。正式触发应用未取整数字。最近一次实际回测信号是 11/13 收在均线下，11/16 开盘换回 VTI；若周一收盘上穿，下次换入时点是 12/1 开盘。[当前信号及精确门槛](data/current_signal.json) · [回测记录](out/summary.json)

取 1986 年起的独立 Nasdaq/FRED 日线，在每周最后一个收盘相对当日 200 日线低 2.5%–7.5% 时入样（11/27 为低 4.88%）。固定目标在每个历史时点设为从当日起涨 5.136%，移动目标逐日重算均线。对每个观察期限分别按时间顺序保留首个事件，至未来窗口结束后才收录下一事件。统计从次日起，要求收盘达到固定点位或严格高于移动均线。

| 历史相似环境 | 21 个交易日（70 个窗口） | 63 个交易日（41 个窗口） |
|---|---:|---:|
| 期间至少一次收于固定目标或以上 | 36/70，51% | 32/41，78% |
| 期末达到固定目标 | 25/70，36% | 23/41，56% |
| 期间至少一次收在当日 200 日线上 | 40/70，57% | 34/41，83% |
| 期末仍收在当日 200 日线上 | 26/70，37% | 24/41，59% |

增加一个与现状相符的条件（50 日线仍高于 200 日线），21 日固定目标曾达 11/28，63 日为 18/25。改选 20 日历史波动高于 25% 的时段，结果是 20/41 和 18/26。样本数量有限，距离带宽与期限为这次问题选定。各窗口收益分布不能视为独立同分布，同期宏观制度也会变化。[FRED 的 Nasdaq 原始序列](https://fred.stlouisfed.org/series/NASDAQ100) · [历史事件](data/analogue_events.json) · [分组结果](out/summary.json)

**我的判断是，未来约一个月内至少一次收于固定 28,099 点或以上的机会约 40%–55%，三个月约 65%–80%。** 区间参考上述三种样本，结合以下利率、增长与新闻作定性判断，未经样本外概率校准。单次触及比期末守住容易，均线刚触发也不预示换入后的收益。11/27 纳指 100 的 30 日隐含波动率 VXN 为 33.34%，折成约一个月的波动尺度为 9.6%，足以容纳 5.14% 的双向波动。[Cboe VXN](https://cdn.cboe.com/api/global/us_indices/daily_prices/VXN_History.csv)

## 近期催化因素

- **货币政策与估值。** 联邦基金目标区间 3.75%–4.00%，10 月会议纪要显示，多数成员在各自经济基准情景下仍倾向进一步收紧。10 月 PCE 同比 3.8%、核心 3.3%，11/27 十年美债为 4.94%。截至 11/28 17:24 ET，Kalshi 上 12/9 恰加 25 bp 合约的买卖价为 93/94 美分（每份最高兑付 1 美元）。该市场已高度预期 25 bp；对成长股更有影响的是会后指引是否比预期更紧，以及长债收益率是否再升。[Fed 决议](https://www.federalreserve.gov/newsevents/pressreleases/monetary20261028a.htm) · [纪要](https://www.federalreserve.gov/monetarypolicy/fomcminutes20261028.htm) · [BEA 通胀](https://www.bea.gov/news/2026/personal-income-and-outlays-october-2026) · [美国财政部](https://home.treasury.gov/resource-center/data-chart-center/interest-rates/pages/xml?data=daily_treasury_yield_curve&field_tdr_date_value_month=202611) · [Kalshi 合约](https://api.elections.kalshi.com/trade-api/v2/markets/KXFEDDECISION-26DEC-H25)
- **经济和 AI 盈利。** 三季度美国实际 GDP 二次估计环比折年增长 4.3%，前季为 2.2%，企业利润上升。NVIDIA 最近季度数据中心收入同比增长 110%，交接不确定性随黄仁勋复任有所缓解。11/25 有关 NVIDIA 信用评级因治理问题进入负面观察的报道，也说明复任后仍有风险。实际需求为反弹提供支持，较高长债利率限制同一份盈利能换取的估值。[BEA GDP](https://www.bea.gov/news/2026/gdp-second-estimate-and-corporate-profits-3rd-quarter-2026/) · [NVIDIA 财报](https://investor.nvidia.com/news/press-release-details/2026/NVIDIA-Announces-Financial-Results-for-Third-Quarter-Fiscal-2027/default.aspx) · [SEC 8-K](https://www.sec.gov/Archives/edgar/data/1045810/000104581026000090/nvda-20261122.htm) · [评级观察](https://bloomberg.com/news/articles/2026-11-25/s-p-says-it-may-downgrade-nvidia-s-ratings-on-governance-worries)
- **信用和贸易。** 高收益债利差 11/20 为 376 bp、11/25 为 377 bp，11/26 假日记录沿用 377 bp。信用市场尚未随股市反弹明显收紧利差。USTR 已针对 14 个经济体提出关税行动，听证定于 2027/1/25，实际实施范围仍影响通胀路径。近期重点依次是 12/4 非农、12/9 FOMC 决议及 Broadcom 盘后财报、12/10 CPI。若通胀降温、长债收益率回落而 AI 需求保持强劲，我会上调守住均线的判断；若利率指引走鹰且信用利差继续走阔，则下调。[FRED](https://fred.stlouisfed.org/series/BAMLH0A0HYM2) · [USTR](https://ustr.gov/about/policy-offices/press-office/press-releases/2026/november/ustr-makes-determinations-and-proposes-actions-14-section-301-investigations-relating-structural) · [BLS 日程](https://www.bls.gov/schedule/2026/12_sched_list.htm) · [FOMC 日程](https://www.federalreserve.gov/monetarypolicy/fomccalendars.htm) · [Broadcom](https://investors.broadcom.com/news-releases/news-release-details/broadcom-inc-announce-fourth-quarter-and-fiscal-year-2026)

## 复现

从仓库根目录执行以下命令。回测仅依赖 Python 标准库，绘图使用 Matplotlib 3.11.2、DejaVu Sans 和 Agg 后端。daily_factors.csv 的两项因子分别为隔夜和日内的复权净值倍数，prior_signal 已滞后一日。交叉核对使用未压缩原始精度，与 CSV 保存的 12 位小数所得回撤、年化均在 1e-8 个百分点内一致。

```sh
python3 -I codex_analysis_20261127_b/backtest.py .
mkdir -p codex_analysis_20261127_b/figures
python3 -I codex_analysis_20261127_b/plot.py codex_analysis_20261127_b/out/wealth.csv codex_analysis_20261127_b/figures/wealth_drawdown.png
```

[数据与获取时间](data/sources_web_20261127.json)列出三个 Yahoo 日线及一份 FRED 长序列的原始 URL 与 SHA-256。如需独立重建输入，另行下载源文件，将日线按 NDX.json、VTI.json、TQQQ.json 命名，并检出 go-stock 固定提交 5b64950e162c8b592e6f4c5d092e18c4ade0263c。以下两步各读取本地文件，输出与 data/ 中同名文件比较，源站后续行情修订会影响结果。

```sh
node codex_analysis_20261127_b/prepare.mjs /path/to/go-stock /path/to/quotes /path/to/existing-output-directory
python3 -I codex_analysis_20261127_b/select_analogues.py /path/to/fred.csv > /path/to/existing-output-directory/analogue_events.json
```

[完整性与 clean-export 复核](manifest.json)
