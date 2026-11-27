# What to do when the market falls? Short selling and rebound (13 Nov 2026)

> Translated from French on 27 Nov 2026. The rules were pre-registered in French before the first run: the SHA-256 at the end of this report applies to lines 1-88 of the French original, commit `e596238`.

Zak's question, after 4 stops out of 4: "why not draw on what the best do in a
bear market, or introduce short selling?". Backtest research only. The bot and
the protocol test (`docs/protocole-verdict-bot.md`) do not change.

Script: `scripts/research_bear.py`.

## 1. Rules frozen before the first calculation

Written on 13 Nov 2026, before any result was calculated.

**Already tested, so excluded.** Inverse ETF held when at least 6 of the 8
tickers are bearish (report of 26 Oct, rejected); RSI(2) with no regime
condition and "rebound without news" (report of 29 Sep, section 10); SPY >
200-day moving average filter; backup universe. What remains to test: **short
selling the 8 stocks themselves**, on their own breakdown, and **buying the
rebound only when the VIX is high**, that is, when the bot is blocked
(VIX ≥ 22).

**Data.** Yahoo daily bars (OHLC adjusted for splits, not adjusted for
dividends), VIX (`^VIX`) and QQQ. The bot's 8 tickers, frozen:
PLTR, SMCI, IONQ, HOOD, SOFI, COIN, RIVN, RKLB. Daily data goes back to 2022,
the only real bear year for these stocks; Yahoo's 1h data covers only the
last 730 days. If a candidate passes, it will need a 1h version before any
use.

**Periods.** A: from 3 Jan 2022 to 28 Jun 2024 (the 2022 decline, the 2023
recovery). B: from 1 Jul 2024 to 13 Nov 2026 (the recent period, with the
decline from February to April 2025). A ticker enters only once its
indicators are warmed up.

**Common execution.**
- Signal on the close of day D; entry at the open of D+1 (day E).
- 1 fixed line × $1,000, one position at a time per strategy, whole shares
  (floor of $1,000 / entry price).
- IBKR fees: max($0.35, $0.0035 per share) at entry and at exit.
  Spread: 1.5 bp per side (3 bps round trip, like the bot's engine).
- Stop and target checked against the day's high and low, from day E
  onwards. If the stop and the target are both hit on the same day, we take
  the stop. An open beyond a level is filled at the open.
- Several signals on the same day: a single trade, chosen by each
  strategy's own rule below.

**S1 — Short on breakdown (mirror of the week strategy).**
- Signal on day D: close < lowest low of the previous 20 sessions × (1 − 0.15%);
  volume ≥ 1.15 × average volume of the previous 20 sessions; red candle
  (close < open); daily trend of D−1 ≤ −1 (score from
  `backtest_swing.daily_trend_score`, mirror of the MTF ≥ 1 filter); RSI(14) ≤ 60
  (mirror of RSI ≥ 40).
- Short sale at the open of E. Stop +10%, target −25%, buy to cover at the
  close of the 5th session after E only if the short is in profit; otherwise
  we wait for the stop or the target. Exact mirror of the bot's exits.
- Borrow fees: 10%/year, pro rata of calendar days held (on a 360-day
  basis), on the amount sold. Sensitivity at 0% and at 30%/year.
- Simultaneous signals: the highest volume ratio.
- Two variants: **S1a** with no VIX condition; **S1b** only if the VIX
  close on D is ≥ 22.

**S2 — Buying the rebound when the VIX is high (Nagel 2012, Connors).**
- Condition on day D: VIX close ≥ 22; among the 8, the stock with the lowest
  RSI(2), if it is < 10.
- Buy at the open of E. Stop −10%; sell at the first close above the 5-day
  moving average; otherwise at the close of the 5th session after E,
  whatever the result.

**Reference (not a candidate) — trend following on QQQ.** Short QQQ at the
open following a close below the 200-day moving average, cover at the open
following a close above it. No stop. QQQ borrow fee: 0.5%/year. Measured
from 2000 to 2026 and on A and B. It does not respect the 5-session
horizon; it serves to show what documented trend following does.

**Random entries.** For each candidate and each period: 1,000 draws of N
entries (N = the candidate's number of trades) among all possible entries in
the same direction, under the same VIX condition, on the 8 tickers, with the
same exits and the same fees. For S1a: any day; S1b and S2: days when the
VIX on D is ≥ 22. Score = sum of net returns in % per trade, as in the
protocol. Rank = share of draws with a lower score.

**Criterion, set now.** A candidate is accepted only if:
1. it makes money (net, 1 line × $1,000) on A **and** on B;
2. its rank against chance is ≥ 80% on A **and** on B, and ≥ 90% on A+B;
3. for a short, it stays positive on A+B with a borrow fee of 30%/year.

Otherwise it is rejected, whatever its result on a single period.
No variant is added after seeing the results; an idea that comes after the
fact is flagged as such and cannot be accepted.

## 2. Results (calculated on 13 Nov 2026 after 19:16 UTC)

Yahoo data up to and including 12 Nov 2026 (the 13 Nov session was in
progress). VIX ≥ 22 on 286 sessions out of 1,221 (23%). Six trades redone by
hand (entries, stops, targets, 5-session exits, gaps, borrow fees): the
engine gets them right.

| Candidate | A: 2022 → Jun 2024 | B: Jul 2024 → Nov 2026 | A+B | Rank against chance (A / B / A+B) | Verdict |
|---|---|---|---|---|---|
| S1a short on breakdown | 44 trades, −$452 | 35 trades, −$617 | 79 trades, −$1,068 | 49% / 33% / 37% | **rejected** |
| S1b short on breakdown, VIX ≥ 22 | 23 trades, −$5 | 9 trades, −$452 | 32 trades, −$457 | 54% / 37% / 48% | **rejected** |
| S2 rebound when the VIX is high | 47 trades, −$433 | 22 trades, +$299 | 69 trades, −$133 | 25% / 48% / 27% | **rejected** |

- Borrow fees of the S1a short on A+B: −$927 at 0%/year, −$1,068 at 10%,
  −$1,351 at 30%. Borrowing is not the cause: the short loses before fees.
- The S1a short has 46% winners: 40 stops at +10% against only 4 targets at
  −25%.
- Reference, short QQQ below its 200-day moving average (1 line × $1,000):
  2000-2021, 77 trades, −$435, 16% winners (the best: +$501 in
  2000-2002); A, 7 trades, +$50; B, 3 trades, −$85.

No candidate meets the criterion. None is even above chance on a single one
of the two periods.

## 3. By year (descriptive, added after the fact, does not change the verdict)

Average return per trade, fees included:

| Year | The 8 stocks over the year | Random short | S1a short on breakdown | Random short, VIX ≥ 22 | Random buy, VIX ≥ 22 | S2 rebound |
|---|---|---|---|---|---|---|
| 2022 | 7 of 8 between −54% and −86% (SMCI +87%) | +0.76% (56% winners) | −0.25% (24 trades) | −0.09% | −0.25% | −0.77% (43 trades) |
| 2023 | from +27% to +391% | −2.35% | −2.58% | −3.80% | +1.41% | −2.78% |
| 2024 | from −43% to +361% | −2.00% | −0.14% | −7.46% | +3.23% | +2.79% |
| 2025 | from −9% to +204% | −1.76% | −0.33% | −5.35% | +1.66% | +1.29% |
| 2026 (to 12 Nov) | from −3% to −42% | +0.34% (62% winners) | −3.96% (18 trades, −$689) | −0.43% | +0.11% | +0.16% |

## 4. Why

1. **Even in a real decline, short selling earns little.** In 2022, these
   stocks lost 54 to 86%, but random shorts gain only +0.76% per trade.
   Measured on 2022: average daily range from 5.1% (SMCI) to 9.6% (COIN);
   on 24 to 37% of sessions, the high of the next 5 sessions exceeds the
   close by more than 10%, so it would hit a short's stop; best 5-session
   rise from +27% (HOOD) to +56% (COIN). A stop at +10% is within the noise
   of these stocks.
2. **Outside 2022, the short loses almost by construction.** The universe
   was chosen after the fact among volatile stocks that rose a lot:
   +27% to +391% in 2023, up to +361% in 2024. A random short on them loses
   1.8 to 2.4% per trade.
3. **A high VIX comes after the decline.** Shorting on a day with VIX ≥ 22
   means selling near the bottom: −7.5% per trade in 2024, −5.4% in 2025.
   It is the same lesson as the inverse ETF of 26 Oct.
4. **The downside breakout does worse than chance.** In 2026, a bear year
   for the 8, the random short gains a little (+0.34%), but the short on
   breakdown loses −3.96% per trade. A break below the 20-day low on heavy
   volume is often a capitulation point, followed by a rebound.
5. **Buying the panic is a bet on a V-shaped rebound.** It paid from
   2023 to 2025, when the declines were quickly recovered, and it lost in
   2022, when they continued. Picking the stock with the lowest RSI(2) does
   no better than a stock picked at random that day (rank 25 to 48%).

## 5. Practical constraints of short selling

**Checked on the paper account on 13 Nov 2026 around 19:40 UTC** (separate
connection, client 97, `whatIfOrder` simulation without execution, no order
left open): NAV 1,879.08 EUR. A short sale of RKLB, of 9 shares as well as
of just 1, is refused: Error 201 "MINIMUM OF 2000 EUR (OR
EQUIVALENT IN OTHER CURRENCIES) REQUIRED IN ORDER TO PURCHASE ON MARGIN, SELL
SHORT, TRADE CURRENCY OR FUTURE". The same threshold also blocks a new
currency conversion. The bot's buys are not affected: they are paid in full
with the USD cash, which stays above one line of $1,000.

To short, we would therefore have to bring the paper account back above
2,000 EUR. And the real account, planned with about $1,000, could not
short at all.

Other constraints (source review, 13 Nov 2026; IBKR pages read as
excerpts, their site returned a 403 error):
- **Margin**: short selling only in a margin account, with a deposit of 150%
  of the value when the position is opened (Reg T).
- **Current borrow fees**: low. IBKR figures of 13 Nov (via
  chartexchange): 0.25 to 0.29% per year for 7 of the 8 stocks, 0.56% for
  IONQ (only 1.7 M shares available). The test's assumption of 10%/year
  was therefore conservative; at 0%, the short still loses (section 2).
- **Squeeze risk** (FINRA as of 30 Oct): RIVN 18.4% of the float sold
  short (5.9 days to cover), SOFI 17.6% (3.7 days), SMCI 13.5%,
  IONQ 13.4%, COIN 10.4%, RKLB 8.3%, HOOD 4.5%, PLTR 2.5%.
- **Recall of lent shares**: forced buy-in possible, sometimes before
  the open and without notice (IBKR KB 845 and 2880).
- **Unbounded loss**: a gap at the open jumps over the stop (+27 to +56% in
  5 sessions in 2022, section 4).
- **PDT**: FINRA replaced the $25,000 rule with intraday margin
  standards, in force since 4 June 2026, with a possible transition until
  20 October 2027 ([Regulatory Notice 26-10](https://www.finra.org/rules-guidance/notices/26-10)).
  We do not know yet whether IBKR applies it to the account. No urgency: the
  week strategy makes almost no day trades.
- **US ETFs**: a European client cannot buy them (PRIIPs). For short
  selling, no source settles the question; we need to ask IBKR.

## 6. What professionals do in a bear market

Literature review (sources in the table). The first documented reflex
is to go to cash, which the bot already does. Professionals' shorts are
on diversified futures, not on single high-beta stocks.

| Idea | What the research shows | Applicable to the bot? |
|---|---|---|
| Trend following, "crisis alpha" | Moskowitz, Ooi, Pedersen (2012, *JFE*): 58 futures contracts (indices, rates, currencies, commodities), trend over 1 to 12 months. Hurst, Ooi, Pedersen (2017, *JPM*): 67 markets since 1880, good results in 8 of the 10 worst drawdowns of a 60/40 portfolio. A difficult decade in the 2010s, after publication; Huang et al. (2020, *JFE*) find little evidence market by market. | **No.** The gain comes from diversification across dozens of markets and from horizons of several months. On a single stock, over one week, reversal dominates (Lehmann 1990). The QQQ short below its 200-day moving average has 16% winners from 2000 to 2021 (section 2). |
| Short-term reversal when the VIX is high | Nagel (2012, *RFS*): reversal (buying losers, selling winners, 1 to 5 days) pays much more when the VIX is high. It is a market-neutral portfolio across thousands of stocks. An anomaly loses on average 58% of its return after publication (McLean and Pontiff 2016, *JF*). | **Tested (S2), rejected.** Long only on 8 stocks, we keep all the market risk: the result follows the regime (V-shaped rebound or not), not the selection. |
| Momentum crashes | Daniel and Moskowitz (2016, *JFE*): crashes come after a decline, with high volatility, when markets rebound; from March to May 2009, losers gained +163% and winners +8%. | **Yes, as a warning.** In a decline, the 8 are these high-beta losers; shorting them means betting against the most violent rebound. This is what S1 shows. |
| Volatility management | Moreira and Muir (2017, *JF*): reduce exposure when volatility rises. Out of sample, worse for 72 strategies out of 103 (Cederburg et al. 2020, *JFE*); it mostly helps momentum (Barroso and Santa-Clara 2015). | **Maybe, later.** It reduces losses but earns nothing in a decline, and it changes the line size, which is frozen by the protocol. |
| Short selling | Boehmer, Jones, Zhang (2008, *JF*): heavily shorted stocks return −1.16% over 20 sessions relative to lightly shorted ones. Asquith, Pathak, Ritter (2005): effect not significant when weighted by market capitalization. Kelley and Tetlock (2017, *RFS*): retail short sales predict declines, especially in small caps. | **No.** Spreads between two portfolios, on order data that we do not have in real time. These studies show who shorts well, not that a small account makes money by shorting. |
| Well-known managers | Paul Tudor Jones exits any stock below its 200-day moving average (2014 interview); the SG CTA index returned +13.1% in 2008. Survivorship bias: we cite those for whom the decline worked out. | **Already done**: the bot goes to cash when the daily trend or the VIX deteriorates. |

## 7. Conclusion

- **The three candidates are rejected** by the criterion set before the
  calculation: none beats chance, on either of the two periods.
- **When these 8 stocks fall, staying in cash beats all the
  alternatives tested**, here and on 26 Oct (inverse ETF). The bot's recent
  losses come from buys on breakouts that fail in a bear market. It is not
  a lack of short selling.
- **Short selling is not practicable anyway**: IBKR refuses it below
  2,000 EUR of NAV (paper account at 1,879 EUR), and the planned real account
  would not reach that level.
- **Nothing to change in the bot.** The protocol test continues as is.
- **For after the verdict, not before**: a line size that shrinks
  when volatility rises (Barroso and Santa-Clara, Moreira and Muir) is the
  only idea from the literature that could reduce the losses in this regime.
  It needs its own study, with rules frozen in advance.
- **Do not propose again**: short selling the 8 stocks (breakdown, high VIX),
  buying the panic at VIX ≥ 22, trend following on a single index. A variant
  of the threshold (VIX 25 or 30, another oversold indicator) would be
  after-the-fact tuning: on those days, random entries win in 2023-2025 and
  lose in 2022; the regime decides.

## Reproduce

```
.\.venv\Scripts\python.exe scripts\research_bear.py
```

The first run downloads the Yahoo data and caches it in
`scripts/.bear_cache.pkl` (ignored by git). Delete this file to
reload.

The rules of section 1 (lines 1 to 88 of the French original) have not
changed since they were written, on 13 Nov 2026 at 19:16 UTC, before the first
calculation:
`git show e596238:docs/reports/recherche-marche-baissier-2026-11-13.md | sed -n 1,88p | sha256sum`
gives `637b6352dd3c71ce1b49ca6c9604bf7adab1b9069af5b79f087d506e6a590d31`.
