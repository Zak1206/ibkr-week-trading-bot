# Quant research — 29 Sep 2026

> Translated from French on 27 Nov 2026. The French original is in commit `bbbd9ac`; the first version, written before the paper test started, is in commit `1af77d8`.

Goal set by Zak: improve the bot's trading quality. Imposed horizon:
day trading, one week of holding at most. Long-term buy & hold
is excluded as a goal.

All strategies are compared over the same window (31 Oct 2023 → 4 Sep 2026),
with $1,000 of capital, 2 lines of $520, real IBKR fees (max($0.35;
$0.0035/share) per order) and 3 bps of spread. Each figure is the median of
20 perturbations (order of simultaneous signals, start date), never a single
run. The main judge is the recent period, the last 18 months.
No parameter was optimized: each variant is taken as published,
or as it runs in production.

## Summary

1. **The production config loses money over the recent period**: −$176
   over the last 18 months, positive in only 10% of perturbations,
   drawdown of −44%. The September harness overstated the result, because it
   assumed `RISK_OFF_VIX_THRESHOLD=22` while the `.env` is at 26.
2. **82% of entry signals have no predictive power.** Only the
   *breakout* path predicts anything: +30 bps of excess return up to the close,
   barely significant. The confidence score ranks nothing (ρ ≈ 0.02).
3. **No pure day trading strategy survives fees over the recent
   period**: not breakout with an exit at the close, not 60 min ORB on 9 or
   40 tickers, not the overnight effect, not intraday momentum.
4. **The week variants win, but it is beta.** Randomly drawn entries
   do as well as the bot's signals (placebo rank 42 to 60%).
5. **Changing tickers does not save the config.** 89% of randomly drawn
   9-ticker universes lose over the last 18 months, and a ticker's past
   result does not predict its future result (ρ = +0.15).
6. **Blocking constraint for going live**: 54% of the trades in the
   paper journal are day trades. On a margin account under $25,000,
   the PDT rule (3 day trades per 5 business days) would be violated in 61% of
   weeks.

**Recommended config: "week breakout"** (section 6). It combines breakout
only, VIX 22, SL −10%, TP +25%, a forced exit at 5 sessions and no
flat. Result: +$1,610, positive on both halves (+$1,021, then
+$646 over the last 18 months) and in 100% of perturbations. It stays
positive in 80% of random universes of volatile stocks and makes
almost no day trades. Its price: 5.2% of the account at risk per trade,
and a gain that comes mostly from beta, so a loss to be expected in a bear
market.

**Minimal change if this risk is refused**:
`BUY_SNIPER_BREAKOUT_REQUIRED=1` alone, with the current exit. It makes
+$132 over the last 18 months, positive in 100% of perturbations, with
drawdown and number of trades halved, and three times fewer
PDT violations. The first half stays at −$24: this is not a proven
edge, only the removal of a measured noise.

## 1. Entry diagnosis (`scripts/research_signal_edge.py`)

Event study on 4,581 signals. We measure the return after the signal,
minus the average return of the same ticker at the same hour. 95% CI by
bootstrap clustered by day.

| subset | n | 1 h | 3 h | close | ~1 d | ~5 d |
|---|---|---|---|---|---|---|
| all signals | 4,581 | +1.6 | +2.6 | +3.7 | −6.9 | +5.1 |
| breakout path | 817 | +8.8 | **+29.4\*** | **+30.3\*** | +32.6 | +47.2 |
| structure path | 3,764 | +0.0 | −3.2 | −2.1 | −15.5 | −4.0 |

(excess in bps; \* = 95% CI strictly positive)

Matched placebo: same exits, same number of **trades**, same tickers and
same hours, but randomly drawn entry dates.

| case | real signal | placebo (median) | rank |
|---|---|---|---|
| current signals + live exit | +$213 (+3.2 bps/tr) | −$447 (−13.5 bps/tr) | 87–92% |
| current signals + week exit | +$1,417 | +$1,255 to +$1,493 | 42–60% |
| breakout + week exit | +$1,649 | +$862 to +$1,121 | 73–88% |

Reading: with the live exit, the entry adds about +16 bps per trade
compared with random. This is suggestive but below the 95% threshold, and it does not cover
fees (13.5 bps round trip at $520 + spread). With the week exit,
the entry adds nothing: the gain comes from holding high-beta stocks
in a rising market.

## 2. Current config versus structural changes (`scripts/research_recommend.py`)

| variant | total | 1st half | last 18 months | > 0 (18 months) | DD | day trades |
|---|---|---|---|---|---|---|
| **0 production (VIX 26, 2×520)** | −$125 | +$166 | **−$176** | 10% | −44% | 64% |
| 1 VIX 22 | +$203 | +$218 | −$74 | 20% | −27% | 64% |
| 2 breakout only (VIX 26) | +$87 | −$8 | **+$135** | 100% | −24% | 65% |
| 3 breakout only + VIX 22 | +$103 | −$24 | +$132 | 100% | −22% | 64% |
| 4 breakout + VIX 22, 1 line of $1,000 | +$70 | +$38 | +$207 | 95% | −39% | 62% |
| 5 production in 1 line of $1,000 | +$340 | +$298 | −$28 | 45% | −36% | 63% |
| 6 breakout + VIX 22, week exit | +$1,610 | +$1,021 | +$646 | 100% | −25% | 1% |

Variant 6 is the only one that stays positive on both halves, and it
makes almost no day trades. But its gain is beta (placebo above).
It wins if these stocks rise. In 2022, the basket of the 9 lost −57%. The
bot's trend filter would have cut the loss to about −17%, and the
SPY > SMA200 filter would not have protected: the stocks fell −38% during the
days when SPY was still above its average.

## 3. New short-horizon strategies (`scripts/research_strategies.py`)

All rules are published; no tuning was done.

| strategy | horizon | total | last 18 months | verdict |
|---|---|---|---|---|
| breakout only, exit at the close | day | −$149 | +$23 | rejected |
| 60 min ORB "stocks in play", 9 tickers | day | +$200 | −$30 | rejected |
| 60 min ORB, pool of 40 volatile tickers | day | train +$188 | test −$77 | rejected |
| Connors RSI(2), bot universe | 1–5 d | +$701 | +$79 | fragile (t = 1.6; loses in 2022) |
| Connors RSI(2), 14 ETFs | 1–5 d | +$369 | +$206 | real but thin edge, depends on the regime |
| overnight effect (buy at the close, sell at the open) | night | — | — | rejected: 3–9 bps/night on ETFs < 10 bps of fees |
| intraday momentum (1st hour → last) | 30 min | — | — | rejected: ±1 bp |

On RSI(2): its t = 3.45 on 14 ETFs looks solid. The test on 2001-2026
serves only to check whether this score comes from the regime, not to judge the current
bot. Result: the strategy loses over 2010-2019 (−4 bps/trade) and over
2020-2022 (−9 to −30 bps). The 2023-2026 window is its best period in
25 years. Against random, the signal exists (rank 100%), but it is worth about
+10 bps net per trade, i.e. ~$25 per year on $1,000.

## 4. Ticker search (`scripts/research_tickers.py`)

Protocol: S&P 500 + 400 + 600 pool (1,512 tickers). Mechanical filter on the
train period only: price between $5 and $200, at least $100M traded
per day, TP +3.5% reached in at least 15% of sessions. 38 tickers
pass. We pick 9 tickers with the train data (2023-10 → 2025-03), and
judge on the last 18 months.

| selection | train | test (18 months) | rank vs random |
|---|---|---|---|
| current universe | +$215 | −$322 | 63% |
| mechanical selection (reachable TP, decorrelated) | +$100 | −$406 | 52% |
| best train backtest (decorrelated) | **+$1,586** | **−$146** | 80% |
| 9 random tickers (100 draws) | — | −$417 median, 11% > 0 | — |

- Train → test rank correlation of the per-ticker results: ρ = +0.15
  (not significant on 42 tickers). The best train quintile ends at
  −$16 over the test period.
- Only HOOD is positive and large on both halves (+$267 / +$317).
  Out of 42 tickers, finding one by chance is expected.

Conclusion: the problem is not the universe. Picking tickers on a
backtest manufactures a winner on the train period that evaporates on the
test period. If the universe has to change, it must be done on mechanical
criteria (liquidity, price, volatility, decorrelation), never on past
P&L.

## 5. Real constraints that every backtest ignores

- **PDT**: 44 of the 81 closed trades in the paper journal (54%) are day
  trades, with up to 18 over 5 business days. A real margin account under
  $25,000 is limited to 3. To check: the live account type (cash or margin)
  and the PDT rule in force at IBKR. In a cash account, there is no PDT,
  but T+1 settlement forbids reusing the proceeds of a sale
  on the same day.
  (Note added on 27 Nov 2026: the 81 records include 1 void trade and 2
  duplicates. Without them: 44 day trades out of 78 closed trades, 56%.)
- **Fee floor**: $0.35 per order is 13.5 bps round trip
  on $520. The measured gross edge of the live exit (~10 to 20 bps) is
  entirely absorbed at this size.
- **Data fragility**: over the same window, two Yahoo downloads
  give −$141 and −$227. A gap of ±$100 is noise.

## 6. Recommended config: "week breakout"

It is the only configuration that wins on both halves of the window,
in 100% of perturbations, and on most other universes of volatile
stocks.

| test | result |
|---|---|
| full window, current universe | +$1,610 (p10 +1,285, p90 +1,737) |
| 1st half / last 18 months | +$1,021 / +$646 |
| 60 random universes of 9 volatile stocks, train | positive in 90% (median +$640) |
| 60 random universes, last 18 months | positive in 80% (median +$240) |
| same entry with the live exit, last 18 months | positive in 30% of universes |
| drawdown / day trades | −25% / 1% of trades |

**What it means**: the week exit lets the trends run that
the +3.5% TP and the flat used to cut. The breakout entry adds a small
edge against random (placebo rank of 73 to 88%), but most of the gain
comes from holding volatile stocks when they rise. In a bear
market, expect to lose: in 2022, even with the per-ticker trend
filter, exposure to the basket would have lost about −17%.

**Settings, on the paper profile only**:

| key | current | recommended | why |
|---|---|---|---|
| `BUY_SNIPER_BREAKOUT_REQUIRED` | 0 | 1 | removes the 82% of signals without edge |
| `RISK_OFF_VIX_THRESHOLD` | 26 | 22 | code default, the value that was tested |
| `BUY_FIXED_STOP_PCT` / `BUY_SNIPER_MAX_STOP_PCT` | 2.0 / 2.0 | 10 / 10 | SL −10% |
| `BUY_RR_REWARD_MULT` | 1.75 | 2.5 | TP +25% |
| `TRADING_RISK_PER_TRADE_PCT` | 1.0 | 5.2 | otherwise the risk cap shrinks the line to $100 |
| `TRADING_INTRADAY_FLAT_ENABLED` | 1 | 0 | no flat |
| `TRAILING_TP_ENABLED` | 1 | 0 | no trailing |
| `YF_INTERVAL` / `MTF_INTERVAL` / `MTF_PERIOD` | 15m / 1h / 3mo | 1h / 1d / 1y | backtest timeframes |
| `BUY_BLOCK_NEAR_3MO_HIGH` | 1 (default) | 0 | filter absent from the backtest |
| *new*: forced exit after 5 sessions | — | to be coded | does not exist in `main.py` |

**The real price**: each stop costs about $52, i.e. 5.2% of the account,
versus 1% today. Six stops in a row, and the account loses about 30%.

## 7. Recommendations, in order

1. **Do not go live with the current config.** It is negative over
   the recent period and would violate the PDT rule.
2. **If the 5.2% risk per trade is accepted**, run
   "week breakout" in paper. This first requires coding the
   5-session exit. Otherwise, settle for `BUY_SNIPER_BREAKOUT_REQUIRED=1`
   with the current exit: it is a flag that is already coded, and it is variant 3
   of table 2.
3. **Add a PDT guard to the code** if the live exit is kept:
   count day trades over 5 rolling business days, and block
   new entries for the day when the counter reaches 3.
4. **Stop criterion before going live**: after 60 paper trades (about
   one year with the week exit, which makes ~1.2 trades per week), if the
   result is below that of random entries, we stop.

## 8. Follow-up: signals, implementation, universe, target

### 8.1 Signals other than the breakout? (`scripts/research_features.py`, `research_features_ml.py`)

Base: 2,504 breakouts on 42 volatile tickers, keeping the first one per ticker
and per session. We test 15 features known at the time of the signal. The
expected direction of each one is declared before the test, from the literature:

- relative volume, day's return, gap, breakout strength;
- 5, 20 and 60-day momentum, distance to the 52-week high;
- Bollinger compression, ATR contraction, moving-average alignment;
- intraday SPY, SPY trend, VIX, 1h RSI.

Adoption criterion: significant correlation in the expected direction on the
train period, and the same direction over the last 18 months (bootstrap CI
clustered by week).

| result | detail |
|---|---|
| signals adopted | **none** of 15. All \|ρ\| < 0.12. |
| only stable effect | 20 d momentum → return up to the close (ρ +0.12 / +0.07, significant on both periods), but in the **opposite direction** to the declared hypothesis: post hoc, not adopted. An idea for future intraday research. |
| multivariate model (ridge, boosting) | in-sample ρ 0.14–0.36 → **ρ on the test period 0.00–0.03**, CI straddling 0: overfitting |

Conclusion: no additional indicator, alone or combined, improves
out-of-sample prediction. Quality will not come from more indicators.

### 8.2 Implementation, paper profile only

New code in `main.py`, disabled by default. It is active only in
`.env.ibkr_paper`, and the live profile is unchanged.

- `TRADING_MAX_HOLD_SESSIONS=5`: market sell in the last 30
  minutes of the 5th session held, via `attempt_ibkr_sell`, which cancels and
  restores the bracket. NYSE holidays 2025-2027 built in
  (`TRADING_EXTRA_MARKET_HOLIDAYS` for later years). Retry every 20 s,
  Telegram alert after 3 failures.
- `SCAN_COMPLETED_BARS_ONLY=1` / `MTF_COMPLETED_BARS_ONLY=1`: the bot
  used to decide on the 1h bar still forming and on the current day's daily candle.
  It now decides, like the backtest, on closed bars and on
  the previous day's trend.
- `RISK_PDT_GUARD_ENABLED=1`: no new entry once there are 3 day trades over
  5 business days.

Settings turned off because they would have broken the strategy: intraday flat,
trailing, swaps (a losing line could be sold via
`/swap_oui`), "flash" sale, risk cap at 1% (line shrunk to
~$100), drawdown guard at 2.5% (a single stop blocked the day).
Backup before modification: `archive/backup_2026-09-29/`.

### 8.3 Checks

| test | result |
|---|---|
| `scripts/test_week_strategy.py` (new) | **40 OK / 0 FAIL**: sessions and holidays, window, 5-session exit with simulated IBKR, forming bars, PDT, SL/TP, risk cap |
| `scripts/test_execution_safety.py` (existing) | **52 OK / 0 FAIL**, no regression |
| `scripts/parity_week_strategy.py`: the bot's real pipeline (paper profile) versus backtest, 644 bars | **100% agreement**: 250/250 signals found, 0 purchases outside the backtest |
| negative control of the parity test (structure path re-enabled) | 33 disagreements detected → the test is indeed sensitive |
| `scripts/dryrun_week_strategy.py`: live decision, real yfinance | full chain OK: forming bar ignored, previous day's VIX, fundamentals and earnings |

Tools:

- **yfinance**: 1h over 3 months and daily over 1 year checked live.
- **IBKR**: SL/TP brackets in GTC, so they hold over several days. MIDPRICE
  orders at entry, market sell for the max-duration exit. In paper,
  real-time data requires the live account's subscriptions to be shared,
  otherwise the bot falls back to delayed data. This is acceptable at the 1h scale,
  since SL/TP are recalculated at the fill.
- **To check on your side**: the live account type (cash or margin). The
  Gateway must be running for paper.

### 8.4 Chosen universe

Mechanical rule applied to the last 12 months: price between $5 and $200, at
least $100M traded per day, TP +3.5% reached in at least 15% of
sessions. The 8 volatile stocks pass. **CVS fails** (3%) and is
removed.

- On P&L, the effect is neutral (last 18 months: +$617 without CVS versus
  +$608 with it), and the drawdown goes from −19% to −14%.
- Widening to a pool of 40 stocks adds nothing over the recent period
  (+$555 versus +$607).

Paper universe: `PLTR, SMCI, IONQ, HOOD, SOFI, COIN, RIVN, RKLB`.

### 8.5 How much to aim for per month

Backtest of the chosen config (8 tickers, $1,000, real fees, 16
perturbations):

| | full window | last 18 months |
|---|---|---|
| average | +$41/month | +$36/month |
| median month | +$12 | +$0 |
| positive months | 53% | 46% |
| p10 / worst month | −$127 / −$257 | −$99 / −$147 |
| best month | +$455 | +$344 |
| trades | ~5 per month | ~4.5 per month |

**Realistic target: +$15 to +$25 per month on average over a year (1.5 to
2.5%/month), in a favorable market.** I lower the backtest figure for three
reasons. The universe was chosen after the fact (universes without this bias
make +$14 to +$31/month). The gain is beta. And live trading always degrades
the backtest a little. Expect: **one month in two negative**, months at
−10 / −25%, and a loss in a bear market. The result comes from
a few big months: it is the profile of trend following, not that
of an annuity.

Validation: at ~5 trades per month, it takes about **12 months of paper** for
60 trades. Stop criterion: if paper does worse than random
entries in the same stocks, we stop.

## 9. Final version: maximizing the money earned

### 9.1 Position size (variants tested on both periods)

| variant | train | last 18 months | $/month (full) | DD | decision |
|---|---|---|---|---|---|
| 2 × $520 | +$918 | +$617 | +$41 | −23% | old |
| **1 × $1,000** | **+$1,292** | **+$848** | **+$62** | −28% | **chosen**: best on both halves, same Sharpe |
| 3 × $340 | +$794 | +$414 | — | −22% | rejected |
| 2 inverse-volatility lines | +$915 | +$543 | — | −16% | rejected |
| 1 line reinvested at 100% | +$1,648 | +$860 | +$125 | **−52%** | rejected: nothing more over 18 months, drawdown ×2 |

With this strategy, the gain is proportional to capital: fees
become negligible (~170 bps earned per trade). Backtest: about +$63
per month for $1,000, +$320 for $5,000, +$650 for $10,000.

### 9.2 Circuit breaker and tracking

- `RISK_MAX_DRAWDOWN_PCT=35`: no more entries if realized capital
  since 29 Sep falls to −35% below its peak, beyond the worst drawdown
  of the backtest (−28%). Telegram alert, manual restart.
- `scripts/track_week_strategy.py`: compares the paper trades with the backtest of
  the same period and with 100 bots that enter at random with the same exits.
  At 30 trades, it gives a verdict: continue if paper beats random,
  stop otherwise. Over the past paper period (May → Aug), the new
  strategy would have made +$161 in 11 trades, versus +$170 in 80 trades for
  the old one. (Note added on 27 Nov 2026: the +$170 in 80 trades counted 2
  duplicate journal records; without them, 78 trades and +$151.95, before
  fees.)
- Tests: `test_week_strategy.py` **58/58**, including the consistency of the real
  paper profile. `test_execution_safety.py` **52/52**.

### 9.3 Verdict: is this the best bot for a retail investor with $1,000?

Same window, $1,000 at the start, real fees.

| | gain (35 months) | $/month | max DD | Sharpe | gain (last 18 months) | DD |
|---|---|---|---|---|---|---|
| **your bot** | **+$2,098** | **+$60** | −29% | **1.58** | **+$879** | −18% |
| random bot, same exits | +$1,644 | +$47 | −34% | 1.05 | +$659 | −36% |
| SPY bought and held | +$898 | +$26 | −19% | 1.52 | +$387 | −12% |
| QQQ bought and held | +$1,135 | +$33 | −23% | 1.38 | +$569 | −13% |
| the same 8 stocks held | +$5,794 | +$166 | −41% | 1.43 | +$952 | −43% |

**What is true:**

- In backtest, the bot earns about 2 times more than the indices on both
  periods, with the best Sharpe of the full window.
- Against the random bot, it has half the drawdown over the recent
  period.
- The vast majority of retail day traders lose money (Barber
  et al. on Taiwan, Chague et al. on Brazil). A bot with positive
  expectancy after fees is therefore already above most
  retail traders.

**What is not true yet:**

- The superiority of its entries over random is not demonstrated (rank of
  62 to 68%, 95% would be needed).
- It earns less than holding the same 8 stocks over the full window.
- Its 8 tickers were chosen after their surge.
- It is a backtest: it has no real trades yet.
- "The best on the market" cannot be certified: commercial bots
  do not publish audited results.

**Conclusion**: this is the best configuration found among about thirty
tested for $1,000 at IBKR. It is implemented identically to the
backtest and protected by a circuit breaker. But it is a machine that captures
the movement of trending volatile stocks, not a prediction machine. The
only judge is the verdict of `track_week_strategy.py` at 30 trades, i.e.
about 6 months of paper at ~5 trades per month.

## 10. Zak's test (paper period) and the attempt to reach 95%

### 10.1 Over the period when the bot ran in paper (`scripts/compare_paper_period.py`)

From 26 May to 27 Aug 2026, over 31 days of activity. Flat market: SPY +3%,
QQQ −1%, the 8 stocks +6%.

| | days when the bot was running | full period |
|---|---|---|
| **real paper, old config**, net of estimated fees | **+$106** (80 trades) | — |
| new config in backtest (median [p10, p90]) | **+$104** [−62, +506], 6 trades | −$152 [−211, +237], 9 trades |
| random bot, same exits | +$61 | +$43 |
| old config in backtest | −$47 | −$133 |

> Note added on 27 Nov 2026: the 80 trades in this row include 2 duplicate journal records. Without duplicates, the IBKR paper phase (28 May to 13 Aug 2026) has 78 trades: +$151.95 gross, +$97.35 after estimated fees (2 orders × max($0.35, $0.0035 per share)).

Reading:

- Over your period, the new config **draws even** with your real paper. It does not beat it.
- 6 to 9 trades do not allow any conclusion.
- The backtest underestimated the old config by about $150. It ran on 15 minutes live, but was imitated on 1h. This gap disappears with the new config (100% parity).

### 10.2 Can we beat random at 95%? (`research_edge95.py`, `research_pead.py`)

A powerful test: each entry is compared with 16 random entries in the
same stock, at the same hour, over ±30 sessions excluding ±5 around
the event. About 2,500 events, 42 tickers. The rules are taken from
the literature and fixed before the test.

| entry | edge against random, train / test | verdict |
|---|---|---|
| the bot's 1h breakout | −0.8% / −0.7% | does not beat random |
| volume shock, continuation (Chan 2003) | +0.4% / −1.2% | same |
| drop without volume, rebound | −1.4% / −2.4% (significantly negative in test) | same |
| RSI(2) in a trend | −0.9% / −0.5% | same |
| 52-week high | −1.4% / −0.5% | same |
| earnings: all releases | −0.3% / −0.3% | same |
| earnings: EPS > consensus | −0.3% / −0.8% | same |
| earnings: EPS > consensus + gap up | +0.5% / +0.2% (CI ±2.7%) | positive, not significant |
| earnings: reaction ≥ +5% | +0.4% / −0.5% | does not beat random |

The portfolio would need about +1.2% per trade to beat
random at 95%. No signal comes close.

**Trap avoided**: a first control drawn over ±5 sessions gave −3.3% to the
breakout and +3.2% to RSI(2). It was an artifact. The signals are defined
by the move that precedes them, so a control drawn just before the signal
captures that move.

**Conclusion**: with free data (prices, volumes, dates and
earnings surprises), on stocks this liquid, 95% is not
honestly reachable. Continuing to search until a signal passes
95% by chance would be p-hacking, and it would collapse live. A real
edge would require information the market has not already priced in:
options flow, short interest, analyst revisions, news sentiment.
These are paid data, with no guarantee of results.

### 10.3 Side notes

- The "inert" earnings filter of the September backtest was not due to
  yfinance: it is `lxml` that is missing from the bot's venv. With `lxml`
  (Anaconda), we get the full history (`research_earnings_dates.json`).
- Live, blocking entries 0 to 2 days before a release affects
  2% of signals. Effect close to zero: +$59/month instead of +$62, drawdown
  −26% instead of −29%.

## 11. New sources, other universes, a target of 10% per month

### 11.1 Sources tested (`research_sources_data.py`, `research_sources.py`, `research_analysts.py`)

All are free and have a history, which makes them testable. The
protocol is the same: direction fixed before the test, train period then last 18
months, 2,504 breakouts on 42 tickers.

| source | access | result |
|---|---|---|
| implied / realized volatility (change, gap, rank) | **your IBKR account** (API, 3 years) | nothing (\|ρ\| < 0.07) |
| short sale share (Boehmer, Jones & Zhang 2008) | FINRA, free daily files | nothing (\|ρ\| < 0.05) |
| Briefing.com analyst actions | your IBKR account (since Nov 2024) | nothing; the upgrade as an entry makes +0.08% against random |
| recommendations and price targets | yfinance `upgrades_downgrades` (since 2021) | targets: nothing. **Recent downgrade**: −3.1% on the train period (significant), −1.3% over the last 18 months (not significant). In a portfolio, it helps the current universe but **degrades** the last 18 months on the pool of 42. **Not adopted.** |
| Bitcoin 24 h / 5 d, on crypto stocks | yfinance | nothing |
| earnings dates and surprises | yfinance (with `lxml`) | nothing (section 10) |

Paid sources (options flow, sentiment, detailed short interest):
counted at ~$50/month, they cost **5% per month of $1,000 of capital**.
The data would have to earn more than that before even starting to make a profit.
This is absurd at this level of capital.

### 11.2 Other universes (`research_themes.py`)

Each theme is defined by the top holdings of its ETF, with no manual
choice.

| universe | train | last 18 months | $/month | DD | random bot (18 months) |
|---|---|---|---|---|---|
| **current universe (8)** | +$1,266 | +$896 | +$61 | −29% | +$814 |
| biotech | +$1,081 | +$711 | +$62 | −26% | +$1,342 |
| uranium / nuclear | +$476 | +$605 | +$32 | −29% | +$478 |
| crypto miners | +$910 | −$138 | +$26 | −35% | +$1,316 |
| direct crypto (IBIT, ETHA) | — | +$182 | ~+$10 | −22% | +$41 |
| semiconductors | −$152 | +$483 | +$10 | −44% | +$1,062 |
| **cybersecurity** | +$223 | +$134 | **+$5** | −39% | +$454 |
| quantum | −$308 | +$50 | −$9 | −64% | +$352 |

- Cybersecurity does not fit: these stocks are not volatile enough for an
  exit at +25% within 5 sessions.
- The strategy failed on crypto miners over the recent period.
- The train → test ranking across themes is weak (ρ = +0.21), so
  picking a theme on its backtest is a gamble.
- **We keep the current universe.**

### 11.3 Target of 10% per month

It cannot be guaranteed, whatever the strategy: it would mean
+214%/year, with no losing month at all. With leverage, your strategy gives in
backtest (35 months, margin interest at 6.5%):

| leverage | average / month | median month | months ≥ +10% | worst month | max drop | risk of losing half |
|---|---|---|---|---|---|---|
| x1 (current) | +3.9% | +0.4% | 17% | −10% | −29% | 0% |
| x2 (IBKR max overnight) | +6.3% | +0.8% | 24% | −15% | −40% | 17% |
| x3 (not allowed overnight) | +7.9% | +0.6% | 26% | −18% | −47% | 42% |

Annualized return of the current config (fixed line of $1,000, gains not
reinvested): **+47%/year compounded in backtest** (+53% over the last 18
months). Live, count on **+30 to +40%/year in a favorable market**.

## 12. Switch universe automatically when it flops? (`research_dynamic_universe.py`)

The 8-ticker universe is chosen on the 1st of each month, with only
past data, from a pool of 115 stocks. The strategy is the same
everywhere (1 × $1,000). Train period: 2024-05 → 2025-03; test: last 18
months.

| rule | train | last 18 months | p10 test | verdict |
|---|---|---|---|---|
| 8 fixed (current) | +$604 | +$895 | +$510 | reference (chosen in Aug 2026, with hindsight) |
| whole pool, no selection | −$257 | +$1,193 | +$518 | — |
| **R1: the bot's 8 best over 3 months** (Zak's idea) | **−$270** | +$1,537 | +$1,234 | **inconsistent** (the sign changes): rejected |
| **R2: suspension after 2 losses** | +$618 | **+$650** | +$412 | **worse** than without (−$245): rejected |
| R3: 6-month momentum | −$42 | +$974 | +$529 | rejected |
| R4: the 8 most volatile (12 months) | +$498 | +$1,130 | +$962 | positive everywhere, but **fragile** (see below) |
| R5: momentum among the volatile ones | −$203 | −$62 | −$456 | rejected |

Sensitivity of R4:

- on 6 months of volatility, the train period turns negative (−$585 / −$134);
- with 12 tickers, the last 18 months fall to +$161 (p10 −$306).

So the good result depends on a single setting: it is luck, not a
rule.

**"Only winning trades" is impossible.** With SL −10% / TP +25%,
about one trade in two loses, whatever the universe.

**Decision**: no automatic rotation. The only validated reason to
change a ticker is that it no longer meets the mechanical rule (too
calm for the +25% exit, like CVS). `scripts/universe_review.py`
flags it every month and proposes replacements, without changing anything. As of
29 Sep 2026, the 8 tickers pass the rule.

## 13. Day/week hybrid, and "an algorithm that beats random"

### 13.1 Hybrids (`research_hybrid.py`, 8 tickers, $1,000)

| variant | train | last 18 months | $/month | share of day trades |
|---|---|---|---|---|
| **week (current)** | +$1,266 | +$808 | +$61 | 0% |
| cut the loss on the 1st evening | +$980 | +$355 | +$44 | 48% |
| cut if < −3% on the 1st evening | +$1,378 | +$815 | +$66 | 9% |
| week + ORB day trade when the capital is idle | +$323 | +$328 | +$18 | 99% |
| $500 week + $500 ORB day trade | +$837 | +$300 | +$36 | 78% |

- The day trading part costs money: ORB alone makes −$11 over the last 18 months.
- Cutting the position on the 1st evening misses the rebounds.
- The "−3% on the 1st evening" variant gains +$7 over 18 months: it is noise, and it adds day trades (PDT rule).
- **We keep the week strategy alone.**

### 13.2 Calendar effects over 30 years (`research_calendar.py`)

Two effects: the turn of the month (McConnell & Xu 2008) and the eve of a
holiday (Ariel 1990). The period after publication (2009-2026) is the real
test.

- Turn of the month, after fees: SPY +2.4%/year, QQQ +4.2%/year, IWM +0.7%/year.
  These gains only require being invested 4 days per month.
- But the CIs include zero, and the effect on SPY melted after publication
  (+6.5 → +1.5 bp/day).
- Eve of a holiday: +0.2 to +0.8%/year. Only one test out of 18 is
  significant, which is what chance would produce.
- **A real effect in history, but it no longer clearly beats random.**

### 13.3 Answer: who really beats random?

| who | how | accessible to a retail investor with $1,000? |
|---|---|---|
| high-frequency market makers (e.g. Virtu: only 1 losing day out of 1,238 according to its 2014 IPO prospectus) | speed, colocation, exchange rebates | no |
| Renaissance Medallion | massive data, statistical arbitrage, leverage, short selling | no (closed) |
| diversified risk premia (trend following on 50+ futures contracts, carry, momentum) | a century of evidence (Hurst, Ooi & Pedersen 2017) | only through funds, with a horizon of several months |
| short-term technical analysis on liquid stocks | about 40 variants tested here | does not beat random after fees, as in the literature (Park & Irwin 2007) |

Those who beat random have a structural edge: speed, data,
capital, short selling, diversification across dozens of markets. With
$1,000 in US stocks, what is left is risk premia. The
week strategy already captures one: the beta and momentum of volatile
stocks.

## 14. Stepped reinvestment and verdict protocol (30 Sep)

Backtest with 8 tickers and 1 line, each period starting again from $1,000:

| size | 35 months | last 18 months | max DD (35 months) |
|---|---|---|---|
| fixed at $1,000 | +$2,254 | +$820 | −26% |
| +25% steps, up only | +$4,320 | +$844 | −52% |
| **+25% steps, up and down** (chosen, at Zak's request) | +$4,213 | +$828 | −48% |
| all reinvested | +$4,805 | +$855 | −53% |

- Steps only pay off in a long rise. Over the recent period,
  they add nothing and deepen the drawdown: a fixed line reduces
  its exposure by itself as the account grows.
- With steps, the circuit breaker at −35% stops the bot in 100% of
  backtests over 35 months (+$1,054 instead of +$4,213). It was therefore moved to
  −50% (stops in 6% of cases).
- The verdict protocol is frozen before the first trade, in
  `docs/protocole-verdict-bot.md`.

## 15. Fallback universe when the 8 are bearish? (21 Oct, `research_fallback_universe.py`)

Zak's idea, after 8 sessions without a signal (the 8 tickers in a bearish trend):
trade another rising, volatile basket until the universe picks up again.
Rules frozen before the first run:

- the 8 are still scanned and keep priority;
- on day D, if at least 6 of the 8 have a daily trend ≤ 0 at the
  previous day's close, signals from the fallback pool are accepted;
- fallback pool: the 107 other stocks of the pool, filtered each month by the
  mechanical rule of `universe_review.py` (38 stocks on average);
- same strategy and same exit as the paper, 1 × $1,000 fixed;
- adoption only if the rule beats the 8 fixed in train and in test, neighboring
  thresholds (5 and 7) included.

| variant | train | last 18 months | test DD | fallback trades (test) |
|---|---|---|---|---|
| 8 fixed (current) | +$759 | +$926 | −18% | — |
| **fallback, threshold 6/8** | +$488 | **+$222** | **−54%** | 19, +$58 |
| fallback, threshold 5/8 | −$246 | +$377 | −29% | 23, +$235 |
| fallback, threshold 7/8 | +$644 | +$1,422 | −22% | 17, +$620 |
| threshold 6/8, pool without volatility filter | +$619 | +$492 | −54% | 23, +$99 |
| pool open every day | +$303 | +$793 | −40% | 42, +$818 |

**Rejected.** No threshold beats the 8 fixed on both periods. The 7/8 threshold
shines in test but loses in train, and its neighbors collapse: the same profile
as the "8 most volatile" rule of section 12, luck. At 6/8, the
−54% drop would trigger the circuit breaker.

Why it loses even when the fallback trades win: with a single
line, a fallback trade takes the slot at the moment the 8 pick up again.
The trades of the 8 missed in the meantime brought +$278 to +$616 depending on the
threshold (single run, test period). The strategy's best trades are
precisely those of the universe's rebound.

## Independent audit of the scripts

A read-only audit found no look-ahead in the signal generators
or in the engine. All executions fall within the range
of their bar. Points raised:

- the S0 universe was first evaluated on 6 tickers: fixed, the figures
  above come from the run with 9;
- MOC entries do not reuse a slot freed at the same close: RSI(2)
  is underestimated by 15 to 20% (+$811 instead of +$701 on the bot), which
  does not change its verdict of regime dependence;
- slippage on stops is not modeled: this flatters strategies
  with a tight stop (live config, ORB) more than the week exit;
- the S2 selection required 20 trades in the test period (leak): fixed,
  with no effect on the selection.

## Limitations

- 1h scan with daily MTF instead of 15m / 1h, `fund_score` neutralized,
  earnings filter inert (yfinance does not have the history of dates).
- The anti-chase, 3-month high and fundamental filters are not
  replicated (gap inherited from the September harness).
- Current index composition: survivorship bias, small at a one-week
  horizon.
- 3-year window in a rising market: the basket of the 9 makes +498%
  over the window, which inflates any long strategy.

## Reproduce

```powershell
.\.venv\Scripts\python.exe scripts\test_week_strategy.py       # week strategy tests
.\.venv\Scripts\python.exe scripts\parity_week_strategy.py     # bot == backtest?
.\.venv\Scripts\python.exe scripts\dryrun_week_strategy.py     # what would the bot decide now?
.\.venv\Scripts\python.exe scripts\research_features.py        # candidate signals
%USERPROFILE%\anaconda3\python.exe scripts\research_features_ml.py
.\.venv\Scripts\python.exe scripts\research_data.py            # ETF cache (run once)
.\.venv\Scripts\python.exe scripts\research_signal_edge.py     # entry diagnosis
.\.venv\Scripts\python.exe scripts\research_strategies.py      # strategy comparison
.\.venv\Scripts\python.exe scripts\research_recommend.py       # structural changes
.\.venv\Scripts\python.exe scripts\research_mr_longhistory.py  # RSI(2) over 25 years
.\.venv\Scripts\python.exe scripts\research_tickers.py download
.\.venv\Scripts\python.exe scripts\research_tickers.py eval
.\.venv\Scripts\python.exe scripts\research_fallback_universe.py   # fallback universe (section 15)
```
