# Build journey: trading bot

> Translated from French on 27 Nov 2026. The figures were recomputed the same day from the trade journals, with one method for every phase (see "Key figures").

---

## Summary

Python momentum bot for US stocks. It started with signals on Telegram and manual paper trading on eToro, moved to automatic paper execution on IBKR, then to a weekly breakout strategy tested under a protocol frozen before its first trade.

---

## Stack

- **Language**: Python 3
- **Market**: US stocks (momentum watchlist: HOOD, SMCI, PLTR, IONQ, etc.)
- **Brokers**: eToro (V1, manual) → IBKR Gateway paper (V2 and V3, automatic)
- **APIs / libraries**: ib_insync, Yahoo/Finnhub, Telegram Bot API, Groq (optional LLM) + deterministic rule engine
- **Data**: JSONL journal, JSON positions, live cockpit JSON
- **UI / ops**: local web dashboard (`cockpit_web.py`), Telegram notifications; since 8 Oct 2026, Docker on an Oracle Cloud VM with a watchdog for the IB Gateway
- **Risk, V1 and V2**: ATR stops, TP cap, daily drawdown, max slots, swap rotation, intraday flat at the end of the session
- **Risk, V3**: −10% stop, +25% target, one position at a time, circuit breaker at −50%

---

## Timeline

| Period | Phase | Broker | Summary |
|--------|-------|--------|---------|
| 7 Apr → 22 May 2026 | V1: eToro paper | eToro (manual) | Bot signals + Telegram confirmations; 30-day campaign; archive frozen |
| 23 May → 29 Sep 2026 | V2: IBKR paper | IBKR (automatic) | SL/TP placed at the broker, position sync, whole-share sizing. June to August: less churn, end-of-session flat checked on the IBKR bid, swap budget, then 2 lines of $520 from 3 Aug. Last trade closed on 13 Aug |
| Aug → Sep 2026 | Research | — | About 40 ideas tested; day trading rejected because of fees; "week breakout" kept (report of 29 Sep 2026) |
| since 30 Sep 2026 | V3: week breakout | IBKR (automatic) | Verdict protocol frozen before the first trade; bot on a cloud VM since 8 Oct |

---

## Key figures

Method, the same for every phase: `trade_closed` events of the bot's journal, duplicate records removed, the journal's own corrections applied, "void" trades excluded. Amounts are before fees.

| | V1: eToro | V2: IBKR | V3: week breakout |
|---|---|---|---|
| Period of the closed trades | 11 Apr → 6 May 2026 | 28 May → 13 Aug 2026 | 8 Oct → 13 Nov 2026 (status on 27 Nov) |
| Trades closed | 37 | 78 | 4 |
| Result | **+$157.61** | **+$151.95** | **−$327.88** |
| Winning trades | 24 of 37 (**64.9%**) | 46 of 78 (**59.0%**) | 0 of 4 |
| Average win | +$8.40 (+5.14%) | +$6.69 (+3.33%) | — |
| Average loss | −$3.38 (−2.10%) | −$4.87 (−2.54%) | −$81.97 (−10.02%) |
| Tickers traded | 12 | 21 | 3 |
| Reference budget | $1,000 | $1,000 | line of $1,000 × 1.25^k |
| Source | `archive/etoro_paper_2026-04-07_2026-05-22/` | `trades_journal.jsonl` (PC copy) | `trades_journal.jsonl` (VM) |

- **V2 fees**: $54.60 estimated (2 orders per trade, max($0.35, $0.0035 per share)), so +$97.35 after fees.
- **V2, a missing trade**: a COIN position opened on 13 Aug never got a `trade_closed` record (its sale failed on 27 Aug because the Gateway was unreachable). It is not counted.
- **V2, statistical test (3 Aug 2026)**: on the first 68 trades, the average gain per trade was not statistically different from zero (t = 0.95). About 300 trades would have been needed to tell.
- **V3**: score −40.44% (sum of the per-trade returns after fees) against −17.17% for the backtest of the same period; rank 21.9% against 1,000 random bots. No verdict before 30 trades (`docs/protocole-verdict-bot.md`).
- **Reports**: `docs/reports/v1-etoro-performance-report.html` and `docs/reports/v2-ibkr-performance-report.html`.

**Lesson**: V2's win rate is close to V1's (59% vs 65%), but V2 traded much more often (78 trades vs 37) with smaller average gains (end-of-session flat, TP about 3.5-4%). Performance depends as much on **frequency** and **sizing** as on the win rate. And neither phase had enough trades to separate skill from luck, which led to the research and to V3.

---

## Difficulties and fixes (overview)

| # | Difficulty | Fix (in short) |
|---|------------|----------------|
| 1 | **Signal ≠ execution**: a valid `ACHETER` (buy) but nothing goes through (slots, sizing, swap) | Trace why; immediate buy / swap / clear logs |
| 2 | **eToro → IBKR**: good win rate but a different rhythm (more trades, smaller gains) | Archive + metrics; retune risk/churn instead of copying the config |
| 3 | **Broker ≠ bot**: TP hit at IBKR, no notification / local state lagging | Explicit sync + Telegram; observability |
| 4 | **Rules ≠ real fill**: end-of-session flat, whole-share sizing, gap between reference price and sale price | Readable cockpit; IBKR bid; swap budget |
| 5 | **Backtest ≠ paper** (V3): a missed signal while the Gateway was off, an order refused for lack of US dollars | Parity checks, execution-safety fixes, watchdog, USD cash; every change dated in the protocol |

**Common thread**: every problem = *diagnose with the journal* → *targeted fix* → *measure before/after*.

**Overall lesson**: a trading bot is signal + **execution** + **observability**, not just a good indicator.

---

## Notable technical decisions

1. **Append-only JSONL journal**: an auditable trace of every signal, fill, swap and close (`ibkr_sync`, `intraday_flat`, etc.)
2. **MTF / HTF**: 15m scan + 1h trend filter (`trend_score` −2..+2); "HTF alone" vs "MTF" is a false choice: this is already multi-timeframe
3. **IBKR execution**: whole shares, OCA SL/TP, sync "no more qty at IBKR" → local close + Telegram alert
4. **Swap / rotation**: slots full or budget too small → sell the weakest line, buy the best candidate (guards on confidence/score/day)
5. **Immediate buy vs queue**: free slot = buy right away; slots full = ranking at the end of the cycle
6. **Live cockpit**: deployed budget, unrealized PnL, amount invested per line (% of budget, qty)
7. **Intraday flat**: at the end of the session, lock in small gains (+0.8% to +2.5%), keep runners ≥ +2.5% overnight, keep losers (IBKR stop)
8. **V3**: one position, entries and exits identical to the backtest (parity 250/250), hashes of the bot's files recorded in the verdict protocol

---

## Logbook

*(Most recent first: date, context, change, figure, lesson)*

### 27 Nov 2026: English documentation

- Every document in the repository translated into English; figures for each phase recomputed with a single method.

### 26 Nov 2026: check-up

- Bot and Gateway running on the VM, 13 scans per session; no trade since 13 Nov. Status: 4 of 30 trades, rank 21.9%.

### 13 Nov 2026: tracking and fill times

- The tracking matched the SOFI trade of 29 Oct with a different backtest trade (entry ±1 day, exit not compared): fixed. Sell fill times were stored 1 h early: fixed. Both recorded in the protocol.

### 29 Oct 2026: USD cash

- IBKR refused SOFI on 28 Oct (Error 201): the account held only euros and its value was below the 2,000 EUR margin minimum. 2,160 EUR converted to USD; purchases are now paid in cash.

### 22 Oct 2026: parity and execution safety

- Daily trend and VIX from the sessions before the signal bar, as in the backtest; NYSE calendar, cancellation of unfilled orders, IBKR / `positions.json` reconciliation, missing SL/TP re-placed.

### 8 Oct 2026: cloud VM

- Bot and IB Gateway in Docker on an Oracle Cloud VM, with a watchdog for the Gateway.

### 30 Sep 2026: verdict protocol and public repository

- Protocol frozen before the first V3 trade, hashes of the bot's files recorded; repository published on GitHub.

### 29 Sep 2026: research and V3

- About 40 ideas tested; 82% of the entry signals have no predictive power; day trading rejected because of the $0.35 minimum fee per order. "Week breakout" kept.

### 3 Aug 2026: statistical check of V2

- 68 trades: t = 0.95, no edge shown. The minimum fee per order is the main cost: from 3 Aug, 2 lines of $520 instead of several small ones.

### 4 Jun 2026: intraday flat + swap budget + cockpit

- **End-of-session flat**: poll every ~1 s (vs ~3 s), check of the **IBKR bid** before selling; avoids selling at +0.49% when the threshold is +0.8% (HOOD case)
- **Swap budget**: if cash is too short for 1 share but an `ACHETER` (buy) signal is valid → rotation (no more silent `Decision ACHETER ignoree`)
- **Cockpit**: **Invested** column (USD, qty, % of budget); build `2026-06-04-investi`
- **Telegram for IBKR closes**: explicit TP/SL alert + inter-cycle sync every ~45 s
- **MTF/HTF/TP discussion**: TP cap of 3.5% on purpose; comparison of eToro gains ~5% vs IBKR ~3.8%; idea: 4.5% + TP reset at the fill

### 3-4 Jun 2026: UNH, notifications, budget deployment

- UNH TP +3% at IBKR logged, but no Telegram message (silent sync) → fix for the `POSITION FERMEE` (position closed) alerts
- UNH bought again 2 min after the TP at a higher price → lesson: consider a re-entry cooldown
- 4 of 6 slots used but ~99% of the budget deployed (whole shares of UNH/GE at ~$300-400)

### 23 May 2026: move to IBKR

- eToro archive frozen (`archive/etoro_paper_2026-04-07_2026-05-22/`, summary +$157.61)
- Journal and positions restarted empty; `.env.ibkr_paper` profile

### 7 Apr 2026: start of eToro paper trading

- Budget of $1,000, 30-day campaign horizon, LLM signals + rules + Telegram alerts
- Watchlist of ~10 tickers (archive override: TSLA, NVDA, COIN, OXY, FCX, HOOD)
- Manual execution on eToro, following the bot's instructions; constraint: not always in front of the PC when a signal came
- Result: +$157.61 (+15.8%), 64.9% winners, 37 trades → move to automatic execution, to react faster and to test the strategy without depending on my availability

---

## To complete later

- [ ] Cockpit / Telegram screenshot (blurred if live)
- [ ] Architecture diagram (scan → decision → IBKR → journal → cockpit)
- [ ] Date of going live / real capital (if it happens)

---

## Useful files to rebuild the story

| File | Content |
|------|---------|
| `archive/etoro_paper_2026-04-07_2026-05-22/BILAN.md` | Summary of the eToro phase (local, not in the repository) |
| `trades_journal.jsonl` | Full IBKR history (local, not in the repository) |
| `.env` / `.env.ibkr_paper` | Config over time (local, not in the repository) |
| `docs/protocole-verdict-bot.md` | V3 verdict protocol |
| `docs/reports/` | Research reports and V1/V2 performance reports |
| `docs/PARCOURS_CREATION_BOT.md` | This document |
