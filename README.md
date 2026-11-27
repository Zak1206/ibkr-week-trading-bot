# IBKR week-trading bot

A Python bot that trades US stocks on a weekly horizon through the Interactive
Brokers API. I built it to answer one question: does the entry signal actually
beat chance, or does it just look good in a backtest?

The reports and the verdict protocol are in `docs/`. I wrote them in French
and translated them into English on 27 Nov 2026; the French originals are in
the git history.

## The strategy

Buy a stock when it breaks out on hourly bars, if its daily trend is up and the
VIX is below 22. Sell at -10% or +25%. After 5 trading days, sell at the close
if the trade is in profit; otherwise keep waiting for the stop or the target.
One position at a time, on 8 liquid, volatile US stocks.

## Backtest results

Oct 2023 to Sep 2026, $1,000 account, real IBKR fees.

| | annual return | max drawdown |
|---|---|---|
| This bot | +47% | -29% |
| Random entries, same exits | +40% | -34% |
| SPY | +25% | -19% |

The bot beats the index. But a bot that enters at random with the same exits
does almost as well, so most of the gain comes from holding volatile stocks in
a strong bull market, and those 8 stocks were picked with hindsight. In
backtest, my entries beat 62 to 68% of random bots. A real edge would need 95%.

These figures use the exit rule of 29 Sep 2026, which sold after 5 days
whatever the result. Since 6 Oct, the bot only sells after 5 days if the trade
is in profit.

## How it got here

The bot went through three versions. Figures come from the bot's trade
journal, before fees, with duplicate records removed and the journal's own
corrections applied.

| | V1: eToro | V2: IBKR, automatic | V3: week breakout |
|---|---|---|---|
| Period | 7 Apr to 22 May 2026 | 23 May to 29 Sep 2026 | since 30 Sep 2026 |
| Execution | signals on Telegram, orders placed by hand on eToro | orders, stops and targets sent by the bot through the IBKR API | same as V2, one position at a time |
| Trades closed | 37 | 78 | 4 |
| Result | +$157.61 | +$151.95 | -$327.88 |
| Winning trades | 24 of 37 (64.9%) | 46 of 78 (59.0%) | 0 of 4 |
| Average win / loss | +5.14% / -2.10% | +3.33% / -2.54% | none / -10.02% |

V1 and V2 traded short-term momentum: 15-minute and 1-hour signals, tight
stops and targets (about -2% and +4% in V2), several small positions at once.
Both made money on paper, but not enough to tell skill from luck. In early
August, after 68 IBKR trades, the average gain per trade was not
statistically different from zero (t = 0.95); it would have taken about 300
trades to know. V2 also paid $54.60 in estimated IBKR fees (2 orders per
trade, at least $0.35 each), which leaves +$97.35. Its last trade closed on 13 Aug. A COIN position opened that day
never got a closing record in the journal and is not counted.

The research that followed found that 82% of the entry signals had no
predictive power, and that the $0.35 minimum fee per order ate the small
intraday gains. V3 is what came out of it: fewer, longer trades, and a test
whose rules were frozen before it started. Details per phase:
[`docs/PARCOURS_CREATION_BOT.md`](docs/PARCOURS_CREATION_BOT.md) and the
[V1](docs/reports/v1-etoro-performance-report.html) and
[V2](docs/reports/v2-ibkr-performance-report.html) reports.

## The paper test

On 30 Sep 2026, before the first paper trade, I wrote down how the bot would be
judged and froze the code with SHA-256 hashes:
[`docs/protocole-verdict-bot.md`](docs/protocole-verdict-bot.md).

The bot is ranked against 1,000 random bots trading the same stocks over the
same period, with the same exits and costs.

- At 30 trades: if it ranks in the bottom half, I stop.
- At 60 trades: top 5% means a real edge. Anything in between is
  inconclusive, and I accepted that outcome in advance.

Status on 27 Nov 2026: 4 trades out of 30, all four stopped out at about -10%
(-$327.88). The paper scores -40.44% (sum of the per-trade returns after
fees), against -17.17% for the backtest over the same period, and ranks above
21.9% of the random bots. No decision before 30 trades. Two execution
incidents explain the gap with the backtest: the IB Gateway was off from 30 Sep
to 5 Oct, and on 28 Oct IBKR refused an order because the account held only
euros and was below its 2,000 EUR margin minimum (section 8 of the protocol).

## What didn't work

I tested about 40 ideas before keeping this one. Full write-up:
[`docs/reports/recherche-quant-2026-09-29.md`](docs/reports/recherche-quant-2026-09-29.md).

- Day trading with $1,000: the $0.35 minimum fee per order kills every
  intraday strategy I tried. That's why the bot holds for days.
- Machine learning: good in sample, nothing out of sample. Too many features
  for too few trades.
- Alternative data (implied volatility, short volume, analyst ratings):
  nothing that held up.
- Picking stocks by past performance: it worked in training and lost money in
  testing.

Later studies, each with its rules written down before the first run:

- Holding an inverse ETF when the 8 stocks turn bearish: worse than staying in
  cash, because the signal comes after the drop and the index rebounds fast
  ([`recherche-etf-inverse-2026-10-26.md`](docs/reports/recherche-etf-inverse-2026-10-26.md)).
- Copying insider purchases (SEC Form 4, 77,000 filings since 2012): the stock
  beats its own recent past, not the market; nothing tradable over a week
  ([`recherche-dirigeants-2026-10-26.md`](docs/reports/recherche-dirigeants-2026-10-26.md)).
- Short-selling the 8 stocks on breakdowns, buying the panic when the VIX is
  high, trend-following on QQQ: none beats random entries. Even in 2022, when
  7 of the 8 lost 54 to 86%, random shorts made only +0.76% per trade, and
  IBKR refuses short sales below 2,000 EUR of account value
  ([`recherche-marche-baissier-2026-11-13.md`](docs/reports/recherche-marche-baissier-2026-11-13.md)).

## How I tested it

- Realistic fills: entry at the next bar's open, stops that account for
  overnight gaps, real fees and spread. An earlier version had two shortcuts
  that inflated the results; I found and removed them.
- Walk-forward: the stock list is rebuilt each month from past data only.
- Placebo tests: the same number of trades at random times on the same stocks,
  to check whether the signal does better than noise.
- Parity check: the live code makes the same decisions as the backtest on
  644 out of 644 sampled bars.

## Repository

- `main.py`: the bot (scan loop, rules, risk guards, Telegram alerts)
- `ibkr_execution.py`, `broker_hooks.py`: order execution
- `cockpit_web.py`: local dashboard
- `scripts/research_*.py`: the research
- `scripts/*_week_strategy.py`: tests, parity check, dry run, verdict tracker
- `examples/*.env.example`: config, every secret replaced by `CHANGE_ME`
- `deploy/oracle/`: Docker deployment on a cloud VM, with a watchdog for the IB Gateway
- `docs/`: reports, protocol, setup notes

The bot's code comments, logs and Telegram messages are in French. The
protocol freezes those files by their hashes during the test.

## Quick start

```powershell
python -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
copy examples\base.env.example .env
copy examples\ibkr_paper_profile.env.example .env.ibkr_paper
# fill the CHANGE_ME values in .env

.\.venv\Scripts\python.exe scripts\test_week_strategy.py      # unit tests, no broker needed
.\.venv\Scripts\python.exe scripts\dryrun_week_strategy.py    # what the bot would do right now (no orders)
.\.venv\Scripts\python.exe main.py --env-file .env.ibkr_paper --no-portfolio-prompt   # run (IB Gateway required)
```

## Notes

Code written with an AI coding assistant under my direction. The goals, the
trading decisions and the verdict protocol are mine.

About 3 years of data, all in a bull market. No real money yet. This is a
personal research project, not investment advice.
