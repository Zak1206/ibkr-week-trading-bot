# Verdict protocol: "week breakout" strategy (IBKR paper)

> Translated from French on 27 Nov 2026 (section 8). The rules, thresholds, dates and hashes are unchanged. The French original, frozen on 30 Sep 2026 before the first trade, is in commit `1af77d8`; the last French version is in commit `4b3f2b2`.

**Written and frozen on 30 September 2026, before the strategy's first trade.**
This protocol sets the measure, the comparison group and the thresholds in
advance. They can no longer be chosen after seeing the results. Any change
invalidates the current test and requires starting a new one, with a new
dated protocol.

## 1. Question
Under real conditions (IBKR paper), do the strategy's entries do better
than entries drawn at random, on the same stocks, with the same exits and
over the same period?

## 2. What is tested (frozen)
- The configuration is the `BREAKOUT SEMAINE` block of `.env.ibkr_paper`,
  with the code of 30 Sep 2026 (SHA-256 hashes in section 9).
- **Strategy**: 1h breakout on closed bars, VIX < 22, stop −10%,
  target +25%, forced exit after 5 sessions only if the unrealized P/L is positive
  (since 6 Oct 2026, section 8), 1 position at a time.
- **The entry rule is tested as a whole**, with all its filters: breakout,
  VIX < 22, daily trend, earnings blackout, safeguards.
  The random bots apply **none** of these filters (section 4).
- **Universe frozen** for the whole test: PLTR, SMCI, IONQ, HOOD, SOFI,
  COIN, RIVN, RKLB. The monthly review (`universe_review.py`) flags, but
  no ticker is replaced before the final verdict.
- **Position size (+25% steps) plays no part in the
  verdict**, which is computed as a return per trade.

## 3. Measure
- **Unit**: a closed trade (`trade_closed` event in the journal), dated after
  29 Sep 2026.
- **Return of a paper trade** = (PnL in $ − estimated commissions) / amount
  invested. Estimated commissions are 2 orders × max($0.35; $0.0035
  per share). The spread is already included in the prices actually executed.
- **Score** = sum of the returns of all closed trades.

## 4. Comparison group: 1,000 random bots
- **Same 8 tickers, same period**: from 30 Sep 2026 to the last closed bar
  on the review date.
- **Possible entries**: the open of **every** 1h session bar of the
  period, with no filter at all (no VIX, no trend, no breakout).
- **Return of each possible entry**: a trade entered at the open of
  the bar, with the same exits (stop −10%, target +25%, exit after
  5 sessions only if the close is above the entry, since 6 Oct 2026)
  and the same costs as the backtest engine ($0.35 minimum per
  order, $0.0035 per share, 3 bps of spread, a $1,000 position). An
  entry whose trade has not ended on the review date is excluded.
- **Each bot draws exactly N entries** at random among all the possible
  entries of the period, N being the number of closed paper trades. Its
  score is the sum of their returns. All bots therefore cover the whole
  period with the same number of trades as the paper. Since the score is a
  sum of per-trade returns, overlapping positions do not
  change it.
- **Paper rank** = % of the 1,000 bots whose score is lower than the
  paper's.
- **Backtest rank**: the strategy is simulated over the same period, with
  the same engine (`scripts/research_engine.py`). Its score, over its N'
  trades, is compared in the same way with 1,000 bots drawing N' entries. This
  second rank neutralizes the execution gap between the real paper fills and
  the bots' modeled spread.
- **Rank used = the lower of the two.**

## 5. Reviews and decisions (thresholds set today)
The "rank" is the rank used in section 4: the lower of the paper's
and the backtest's. The number of trades is the paper's.

The review at 30 trades can only stop the test, never conclude that there is an
edge. Looking twice therefore does not inflate the false-positive risk,
which stays below 5% at 60 trades.

| review | condition | decision |
|---|---|---|
| before 30 trades | — | **no verdict**, whatever the result (except the circuit breaker) |
| **at 30 trades** | rank < 50% | **STOP**: the strategy does not beat chance. No tuning to "save" it. |
| at 30 trades | rank ≥ 50% | **continue** to 60 trades |
| **at 60 trades** | rank ≥ 95% | **edge demonstrated**: going live can be considered, with $1,000 of my own money |
| at 60 trades | 50% ≤ rank < 95% | **INCONCLUSIVE, accepted in advance**: no going live on the basis of this test |
| at 60 trades | rank < 50% | **STOP** |
| at any time | the bot's configured circuit breaker triggers (`RISK_MAX_DRAWDOWN_PCT`: 50% below the peak, counted from 30 Sep 2026, a value tied to the size steps) | **STOP**, verdict "failure" |

## 6. Secondary check (not decisive)
We compare the paper with the backtest of the same period, with the same rules,
trade by trade (`track_week_strategy.py`). A paper trade missing from the backtest,
or the reverse, signals an **execution problem** to fix, not a
result of the strategy. A bug fix that does not change the
decisions is allowed and recorded in this document, with the date.

## 7. What we forbid ourselves during the test
- Changing a strategy parameter, the universe, the measure, the thresholds or
  the start date.
- Excluding trades ("that one doesn't count").
- Looking at the rank before 30 trades to decide anything at all.
- Rerunning the test on another period chosen after the fact.

## 8. Log of authorized changes
| date | change | effect on decisions |
|---|---|---|
| 30 Sep 2026 | protocol created | — |
| 30 Sep 2026, before any trade | bots: N entries drawn over the whole period, instead of "the first N trades" | avoids comparing bots over a shorter period, or over fewer trades, than the paper |
| 30 Sep 2026, before any trade | bots explicitly without filters (VIX, trend, breakout) | the whole entry rule is tested |
| 30 Sep 2026, before any trade | rank used = min(paper rank, backtest rank) | neutralizes the real / simulated execution gap |
| 30 Sep 2026, before any trade | circuit breaker designated by its config key (50%) | removes the ambiguity with the old value of 35% |
| 30 Sep 2026, 18:50, before any trade | `main.py`: the log and rationale texts show the scanned interval (`YF_INTERVAL`, 1h in paper) instead of a hard-coded "15m". Hash `b21c9931…` → `2186d73d…` | none: text only. Parity 250/250, tests 78 + 52 OK |
| 6 Oct 2026, 21:00 | `TRADING_MAX_HOLD_ONLY_IF_PROFIT=1`: the forced exit after 5 sessions only sells if the unrealized P/L is strictly positive. At a loss, flat or without a price, we wait for the −10% SL or the +25% TP already placed at IBKR. Same rule in the backtest tracking (`research_engine.py`, `track_week_strategy.py`). | yes: a losing line is no longer cut after 5 sessions. The figures in the 29 Sep report are those of the old rule (exit whatever the P/L). |
| 8 Oct 2026 (recorded on 17 Oct) | `ibkr_execution.py`: port 4004 (paper port of the Gateway container, `deploy/oracle/` deployment) counts as paper in the connection message at startup. | none: message label only. |
| 12 Oct 2026 | `main.py`: the Telegram message "Heartbeat cycle" includes the unrealized PnL (total and per line), same calculation as the cockpit. Hash `5786e859…` → `039652d0…` (recorded on 17 Oct). | none: text only. |
| 17 Oct 2026 | The hashes in section 9 are of the files with LF line endings, as in the GitHub repository (`.gitattributes`). Those of `ibkr_execution.py`, `broker_hooks.py`, `research_engine.py` and `track_week_strategy.py` recorded on 30 Sep and 6 Oct had been computed on the local CRLF copy: same content, only the line endings differ. Check: `git show 1af77d8:ibkr_execution.py \| sed 's/$/\r/' \| sha256sum` gives `eba8f13d…`. | none: line endings only. |
| 22 Oct 2026 | `main.py` (parity fix): the daily trend (MTF) and the VIX of a 1h bar come from the sessions closed **before the day of that bar**, as in the backtest. Before, the 15:30 bar, read at 16:00 or the next day before 10:30, used the same day's candle (still provisional at 16:00), and the VIX was read live during the session. An empty daily close returned by Yahoo is ignored (it set the trend to −2). No more buy orders after 16:00 (IBKR rejects them, Error 201): the bar is read again at the first scan of the next session, with an entry at the open as in the backtest. Real case: `ACHETER` (buy) PLTR on 21 Oct at 16:00 (trend +1 instead of 0), rejected by IBKR. Hash `039652d0…` → `785adc4f…`. | yes, back to the tested behavior: over 3 years, 21 signals at 15:30 that the backtest does not take are removed, and no backtest signal is lost. Parity 250/250 with daily data and VIX supplied up to and including the bar's day (the negative control, fix removed, finds a buy outside the backtest). Tests 95 + 52 OK. |
| 22 Oct 2026, before the open | `main.py` and `ibkr_execution.py` (execution safety, after an audit): NYSE calendar (holidays until 2028, 13:00 closes on 27 Nov and 24 Dec 2026) and strict close, so no more orders on a holiday or after the close (on 19 Jun, 16 orders had gone out with the market closed); an order not filled within the time limit is cancelled and the cancellation awaited, with no second order and no SL/TP re-placed until it is confirmed; IBKR / `positions.json` reconciliation at the start of each cycle (orphan orders cancelled, a position unknown to the bot taken over and logged as `ibkr_reconcile`); missing SL/TP re-placed at every cycle; a sale detected without a fill found: the SL or TP level closest to the price (source `estime_niveau_*`) instead of the price; IBKR fill times read in UTC (4-hour offset) and PDT dated on the fill; clean shutdown on SIGTERM (the current order finishes); secrets masked in the logs; unreadable `positions.json`: purchases blocked and file protected. | none on the rules: protects execution. |
| 22 Oct 2026, before the open | Execution parity, `main.py` and `.env.ibkr_paper`: a signal only counts at the first scan after its bar closes (a bar read at :30 is no longer bought at :00); no entry in the scan of a 5-session exit (the backtest keeps the line until the close); no purchase on non-Yahoo candles; line = exactly $1,000 × 1.25^k (the bot added up to +10%: $880 instead of $800 for PLTR) and shares rounded down (`IBKR_WHOLE_SHARE_ROUND_NEAREST=0`, before: to the nearest, up to +40%). Hashes `785adc4f…` → `87487c98…` (`main.py`), `81a0828f…` → `db8be9ae…` (`ibkr_execution.py`), `b663a82f…` → `f1a18ee4…` (`.env.ibkr_paper`). | yes, back to the backtest: the purchases the backtest does not make disappear (about 7 out of 85 over 3 years according to the audit). Size does not change the score (returns in %), only the dollars and the distance to the circuit breaker. Parity 250/250, tests 126 + 65 OK. |
| 22 Oct 2026 | `scripts/track_week_strategy.py` applies the protocol to the letter: start on 30 Sep (the code started on 29 Sep); "void" trades counted and flagged (section 7); journal corrections applied; reverse check of section 6 (backtest trades missing from the paper); earnings blackout applied to the tracking backtest, as in the bot; exits without an IBKR fill flagged. Random bot rules (section 4) unchanged. Hash `feb952c6…` → `b6f60d81…`. | can change N, the score and the backtest rank (trial on the local copy: 42.8% → 42.1%). Tests 34 OK. |
| 26 Oct 2026 | `ibkr_execution.py` (execution safety): 90 s time limit on IBKR requests (`IBKR_REQUEST_TIMEOUT_SEC`; by default, `ib_insync` waits forever); if the IBKR positions do not refresh, the cycle's reconciliation is skipped instead of working on a possibly empty cache, which would have cancelled the SL/TP of a real position. Real case: on 23 Oct, the `reqPositions` of the 04:30 UTC cycle went out during IBKR's daily server reset (04:27 → 04:32 UTC); with no answer, the bot stayed stuck for 17 h 15 min, the whole session, until the Gateway restart at 23:45. Hash `db8be9ae…` → `78b24e6f…`. | none on the rules: protects execution. The tracking backtest has no trade on 23 Oct, nothing was missed. Tests 126 + 70 + 34 OK. |
| 26 Oct 2026 | Section 6 check (0 of 2 paper trades found in the backtest, 0 of 1 the other way), a finding without any change: the PC's IBKR Gateway stayed off from 30 Sep at 19:01 to 5 Oct at 19:00 (no Gateway log from 1 Oct to 4 Oct), so the bot could not take SMCI on 2 Oct (backtest: −10.08%, exit on 12 Oct). The backtest, holding SMCI until 12 Oct with a single line, could take neither RKLB on 6 Oct nor PLTR on 9 Oct, whose signals do exist in the backtest (RKLB: same 9:30 bar, same entry at 10:30). No entry rule is at fault. Added on the VM, outside the hashed files: `watch_gateway.sh` restarts the bot and alerts on Telegram if it has written nothing for 45 min. | none. The paper score is not corrected (section 7); the rank used stays the lower of the two. |
| 29 Oct 2026, before the open | Finding, then correction of the paper account (no rule or parameter changed). On 28 Oct, the `ACHETER` (buy) SOFI signal (9:30 bar) was refused by IBKR at the 10:30 and 11:00 scans: 8 orders, all Error 201 "MINIMUM OF 2000 EUR … REQUIRED IN ORDER TO PURCHASE ON MARGIN". The account held only EUR (2,163.96 EUR): every purchase of a US stock borrowed USD. After the RKLB and PLTR SLs, the USD balance was −193.17 USD (commissions included) and the NAV 1,989.37 EUR, below the 2,000 EUR IBKR requires to lend. On 29 Oct at 11:28 UTC, 2,160 EUR were converted to USD at 1.11475: 2,214.69 USD and 2.17 EUR of cash, NAV 1,987.49 EUR. Purchases are now paid in cash; the purchase of 47 SOFI shares, simulated by IBKR without execution (`whatIfOrder`), is accepted. | none on the rules. SOFI of 28 Oct is missing from the paper; its score is not corrected (section 7). |
| 29 Oct 2026, before the open | `ibkr_execution.py`: the IBKR / `positions.json` reconciliation counts only stocks (`secType` STK). The EUR → USD conversion leaves at IBKR a currency position `CASH EUR −2160`, which the bot would have flagged as `À DÉCOUVERT` (short) on Telegram at every cycle. Hash `78b24e6f…` → `7aee0fac…`. | none on the rules: the bot trades only stocks. Tests 126 + 72 + 34 OK. |
| 29 Oct 2026, before the open | `ibkr_execution.py` (execution safety): an order refused by IBKR (Error 201) is recognized immediately. After the error, IBKR sends the status `Inactive`, which overwrote the `Cancelled` set by `ib_insync`: the bot thought the order was stuck, waited the whole time limit (20 s for MIDPRICE, 90 s at market), cancelled an already dead order (Error 10147) and retried. Hence, for SOFI on 28 Oct, 4 orders per scan and the message `Timeout 90s sans fill` (timeout with no fill) instead of the reason for the refusal. Now a refused MIDPRICE goes straight to market, and a refusal at market stops the purchase with no reconnection and no 2nd order, with IBKR's reason in the message. The 2nd attempt after a real timeout keeps the same size: it removed 15% (`IBKR_ORDER_RETRY_SIZE_MULT=0.85`, removed from the `.env`), i.e. 40 SOFI shares instead of 47. Checked against IBKR paper with impossible orders: refusal detected in 0.3 s, no order left open. Hash `7aee0fac…` → `37ab5c74…`. | yes, back to the rule: the line is exactly $1,000 × 1.25^k, even on the 2nd attempt. No effect on the signals. Tests 126 + 86 + 34 OK. |
| 13 Nov 2026 | Section 6 check, finding then correction of `scripts/track_week_strategy.py`. The tracking marked the paper SOFI of 29 Oct "= backtest": it accepted an entry within ±1 day and did not compare the exit. It is not the same trade. The backtest buys SOFI on 28 Oct at 10:30 (16.87) and exits on 4 Nov at the close, after 5 sessions in profit (+3.00% net). The paper, refused on 28 Oct (Error 201, 29 Oct row), took the new SOFI signal of 29 Oct (9:30 bar, 17.36), which the backtest, already in a position, could not take. One day late, its 5th session fell on 5 Nov: SL in the morning (−10.11%). Fix: entry on the same trading day (New York), possible since the 22 Oct parity work (bot and backtest buy at the same bar), and the exit compared (same day, return within 1 point), otherwise `SORTIE DIFFERENTE` (different exit). The exit day is read from the IBKR fill (`exit_fill_ts_utc`) when the sale was detected afterwards. Hash `b6f60d81…` → `7fa516cf…`. | none on N, the score or the rank (−40.44%, rank 14.0%, before and after): only the section 6 check changes, from 2/4 to 1/4 paper trades found and from 2/3 to 1/3 the other way. SOFI of 28 Oct is missing from the paper, its score is not corrected (section 7). Tests 42 OK. |
| 13 Nov 2026, during the session (after the 14:00 New York scan) | `ibkr_execution.py`: the time of a sell fill comes from `Fill.time` (reception time in UTC, set by `ib_insync` for a fill received live; execution time with time zone for a fill read back by `reqExecutions`). The execution time of the live message was 1 h early since the switch to winter time: RKLB stop of 13 Nov recorded as 14:02:14Z instead of 15:02:14Z (10:02 New York, confirmed by the logs and by `reqExecutions`: "20261113 10:02:14 US/Eastern"); SOFI of 5 Nov recorded as 14:50:35Z instead of about 15:50Z. Probable cause: a time without a time zone read as the container's (Europe/Paris). Consequences avoided: the "fill after entry" filter could discard a stop filled less than 1 h after the purchase (2 h in summer), hence an estimated exit price. The PDT counter, which only reads the date, was not affected. Hash `37ab5c74…` → `9bda889b…`. | none on the rules: journal time only. The two `exit_fill_ts_utc` already written stay as they are (same day, the score depends only on prices). Tests 126 + 90 + 42 OK, on the PC and in the container. |
| 27 Nov 2026 | This document is translated from French into English, like the rest of the repository. No rule, threshold, date or hash changes. The French original frozen on 30 Sep 2026 is in commit `1af77d8`, the last French version in commit `4b3f2b2`. | none. |

## 9. Hashes (proof that nothing changed)
`python scripts/track_week_strategy.py --hashes` recomputes these hashes.
If one of them changes without a dated row in section 8, the test is no longer
valid.

| file | SHA-256 as of 30 Sep 2026 |
|---|---|
| main.py | `87487c988502b769acbbd472a73fa4ed33bf748549de84c08a0bd816e3a12f1b` (on 22 Oct before the open, see section 8; on 22 Oct at 02:00 `785adc4ffa42dd36468a303b96efcb8701489b3ea0498b57fc7f56a95d40768e`; as of 12 Oct `039652d06106cdc4dd65c067eef7a1716d18580dbdaf1f2a513ff3d3ff0a8a9c`; as of 6 Oct `5786e8598dac5e97778512731734c8c745f70b3e8e475a8f22a7e423f35d937a`; as of 30 Sep at 18:50 `2186d73d54bf838e98bb35e34f4176ace69180a9b5c64a6e2bdf90d826394a54`) |
| ibkr_execution.py | `9bda889b3da7364118a1ad2366175650f3ff050cc97c27aaa23de16b8081db5f` (on 13 Nov, fill times, see section 8; on 29 Oct, IBKR refusals `37ab5c741e8db404a3f7323e6b486f9639680216d0be6cb20c33c3d651db866d`; on 29 Oct, reconciliation `7aee0facf0ed261669f0740615855a98c49e73d1526ae0ea8c372e94e932dd60`; on 26 Oct `78b24e6fdff7ce6d5467cc92a3355d75ccdcd0198bebcbf2b077746aa41fa149`; on 22 Oct `db8be9aefc985e388a4f48f2930355b6c9a670b0575d2c6814dff71a0bdec548`; as of 8 Oct `81a0828f595837a655177e32f10db967bb94ce9e8ac5401c1224e5bde1135cb2`, see section 8; as of 30 Sep `eba8f13d133a3e7c9253e8efd69a50f43f6898c05046c1aede215c737a2f1eb2` in CRLF) |
| broker_hooks.py | `f8f4124b8fe3ce8f7014a8222d17fdc6d55b44fab3e045ca7491705b1a61c151` (unchanged since 30 Sep; `b5dd0f68338d3541bc67bd0369832673b2a455c349dcab0e96546094d545649e` in CRLF) |
| .env.ibkr_paper | `f1a18ee4ba1c3885dc17f18262acbc0f0aa0cafd525f1b95b462c8498287a7a4` (on 22 Oct, file in CRLF, see section 8; as of 6 Oct `b663a82fe1f21f1024c579f8b607966e7b25c524b4285f2f666a4239563fe34a`; as of 30 Sep `9ac8b917f833913f1ab21e9aff472bbfb11a0de3e85bf0fc54d11912e55ab3ec`) |
| scripts/research_engine.py | `ec5b166e2f38af4947b1910c326e5a39858da3184b18097a6448f5ab383f296f` (on 6 Oct; in CRLF `64d0f5e4131b0d4a1013202091b2005644b5fa011fce6145719a186d681ce1b4`; as of 30 Sep `62578c9a0aba7f43ffe554546921fed07d1d2778e16bc0cb51d8ad7291b9b588` in CRLF) |
| scripts/backtest_swing.py | `b18546626bdccfe56469a7f863e78d0717443dd54c2272b56f158530755e7934` |
| scripts/track_week_strategy.py | `7fa516cf91bf3f8af1910d215e90a47febfbf8b4397359d0c86b4f2026be61a7` (on 13 Nov, section 6 check, see section 8; on 22 Oct `b6f60d815d81079c2e95a796d98442e2758d5331be655f28fe235e6da0690fe4`; as of 6 Oct `feb952c63328c1f877af05a551db97bd16214b2ceea6abea89589d0388e476bf`; in CRLF `db9bce7a8094f4545c6de45edc8945cdf23ca3f77e534bc9f56689e27def204f`; as of 30 Sep `958a343f6ca5d534043d8860ff97c14fc1a249d9e5db79f6c9a8ec6fa0e3edfb` in CRLF) |

The hash of this document (the French original of 30 Sep 2026) is recorded in the
30 Sep 2026 line of `scripts/track_log.jsonl`. A document cannot contain its own
hash.

**To date the protocol verifiably**, email this file to yourself today
(or paste it into your "Opération Quant" project).
The timestamp of the message will be the proof.
