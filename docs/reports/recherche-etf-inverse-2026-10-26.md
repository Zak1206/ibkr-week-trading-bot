# Inverse ETF when the 8 tickers are bearish? (26 Oct 2026)

> Translated from French on 27 Nov 2026. The French original, with the rules written before the first run, is in commit `f251bb9`.

Zak's idea: when the week strategy stays without a position because the 8
tickers are bearish, buy an inverse ETF to make money during the decline.
Backtest research only. The bot and the protocol test do not
change.

Script: `scripts/research_inverse_etf.py`.

## 1. Rules frozen before the first calculation

Written on 26 Oct 2026, before any result was calculated. The framework is that of section 15 of the report of
29 Sep (backup universe, rejected).

**Window and split.** TRAIN from 1 May 2024 to 31 Mar 2025, TEST from
1 Apr 2025 to 28 Sep 2026, as in section 15.

**Long strategy.** The same as "FIXE-8" in section 15:
- week breakout signals on the 8 tickers, VIX 22;
- SL −10%, TP +25%, exit after 5 sessions only if in profit;
- 1 fixed line × $1,000, no steps;
- IBKR fees (max($0.35, $0.0035 per share)) and 3 bps of round-trip spread.

The engine is `research_engine.py`, unmodified (its hash is
in the protocol).

**Bear regime.** Day D is "bearish" if at least K of the 8 tickers have
a daily trend ≤ 0 at the close of D−1. It is the same score as the
strategy's trend filter. K = 6 is the rule tested; K = 5 and
K = 7 are sensitivity checks, not candidates.

**Inverse ETF, three frozen variants.**
- (a) PSQ, −1× Nasdaq-100.
- (b) SH, −1× S&P 500.
- (c) SQQQ, −3× Nasdaq-100, mainly to measure the daily decay of inverse
  leverage.

**When the inverse ETF enters and exits.**
- Entry at the 9:30 open of a bearish session, only if no long position
  is open and no long signal arrives on that
  bar.
- If a long position closes during the session, the inverse waits for the
  open of the next session, if the regime still holds.
- Exit at the open of the first session that is no longer bearish.
- The long has priority. If a long signal arrives while the inverse is
  held, the inverse is sold at the same moment and the long takes the line.
  The long therefore keeps exactly the trades of the strategy alone.
- No stop on the inverse.
- At the end of the window, liquidation at the last price.

**Size and price.**
- Same size rule as the longs: min($1,000, cash − $0.35), in whole
  shares, same fees, same 3 bps.
- Adjusted yfinance daily prices: management fees,
  distributions and decay are already in the prices.
- For an intraday sale (the long arrives at 10:30, 11:30…), the
  price is the previous day's adjusted close × (1 − L × change in the index
  since the previous day's close). The index is QQQ (PSQ, L = 1; SQQQ,
  L = 3) or SPY (SH, L = 1), in 1h bars. This is how a leveraged ETF
  reset every day works.

**Perturbations.** 12, as in section 15: order of simultaneous signals
shuffled and start date shifted by 0 to 16 days. Each perturbation is used
both for the strategy alone and for the strategy with the inverse, which
gives a paired comparison.

**Adoption criterion.** It applies to a variant at K = 6. All four
conditions must be met:
1. median gain higher than the strategy alone, in TRAIN and in TEST;
2. paired gain (with the inverse − alone) positive in at least 80% of the
   12 perturbations, in TRAIN and in TEST;
3. max drawdown of the median run no worse than the strategy alone by more
   than 5 points, on each period;
4. no long trade lost: same entries as the strategy alone, in each
   perturbation.

If several variants pass, we keep the −1×, which is less risky. If the
variant passes at K = 6 but K = 5 and K = 7 both do worse than
the strategy alone in TEST, the verdict becomes "inconclusive".

**Diagnostics, which do not change the verdict.**
- For each bearish period, return of the inverse ETF alone, from
  the open following the confirmation to the open following the end:
  mean, median, % of winning periods, and the same for the index.
  The goal: to know whether "6 of 8 bearish" announces a decline in the index
  or comes too late.
- Share of bearish sessions, and share of those sessions where the line was
  free.
- Consistency check: without the inverse, the script must reproduce to the
  cent the engine's result for the strategy alone.

## 2. Results

**Check.** Without the inverse, the replay matches the engine to the cent:
difference of 0.000000 over the 24 runs, in $ as well as in drawdown points.

**Strategy alone, reference.**

| period | median gain | max drawdown |
|---|---|---|
| TRAIN | +$682 (+68%) | −24.6% |
| TEST | +$992 (+99%) | −15.7% |

Section 15 gave +$759 / +$926 for the same strategy. The signals are
identical (739 on each side); only the initial order of simultaneous
signals differs, and the engine shuffles them with a fixed seed. With
the order of section 15, we get +$759 / +$926 again, and the verdict does
not change. The median difference due to the inverse, at K = 6, becomes in
TEST −$203 (PSQ), −$145 (SH) and −$686 (SQQQ), with 0% of perturbations
where the inverse helps. The order of ties alone therefore weighs about
±$70: it is noise.

**Strategy with the inverse ETF.** Median of 12 perturbations. The
percentages are relative to the $1,000 budget. "Perturbations where
the inverse helps" counts the paired runs where the combination beats the
strategy alone.

| ETF | K | TRAIN | difference | TEST | difference | max drawdown TEST | perturbations where the inverse helps (TRAIN / TEST) | inverse trades, TEST, median run |
|---|---|---|---|---|---|---|---|---|
| PSQ | **6** | +$658 | −$24 (−2%) | +$728 | −$264 (−26%) | −22.8% | 8% / 0% | 19, −$301, 21% winners |
| PSQ | 5 | +$612 | −$70 | +$775 | −$217 | −22.0% | 0% / 0% | 20, −$255, 35% winners |
| PSQ | 7 | +$654 | −$28 | +$671 | −$321 | −24.9% | 42% / 0% | 23, −$344, 26% winners |
| SH | **6** | +$647 | −$35 (−4%) | +$791 | −$201 (−20%) | −21.0% | 0% / 0% | 19, −$224, 16% winners |
| SH | 5 | +$628 | −$54 | +$840 | −$152 | −20.2% | 0% / 0% | 19, −$176, 21% winners |
| SH | 7 | +$649 | −$33 | +$719 | −$273 | −22.7% | 0% / 0% | 21, −$187, 19% winners |
| SQQQ | **6** | +$594 | −$88 (−9%) | +$82 | −$910 (−91%) | −42.0% | 8% / 0% | 22, −$903, 18% winners |
| SQQQ | 5 | +$506 | −$176 | +$368 | −$624 | −33.3% | 0% / 0% | 21, −$706, 33% winners |
| SQQQ | 7 | +$642 | −$40 | −$19 | −$1,011 | −40.8% | 42% / 0% | 22, −$696, 27% winners |

**Verdict: REJECTED for all three ETFs.**

| criterion (K = 6) | PSQ | SH | SQQQ |
|---|---|---|---|
| 1. better than alone in TRAIN and in TEST | no | no | no |
| 2. at least 80% of perturbations where the inverse helps | no (8% / 0%) | no (0% / 0%) | no (8% / 0%) |
| 3. max drawdown no worse by more than 5 points | no (TEST: +7.1 points) | no (TEST: +5.3 points) | no (TEST: +26.3 points) |
| 4. no long trade lost | no (1, artifact, see below) | yes | no (1, artifact) |

The result does not depend on the threshold: all 9 ETF × threshold
combinations do worse than the strategy alone, on both periods.

## 3. Why: the regime comes too late

The calculation covers the ETF alone, during each bearish period, from
the open following the confirmation to the open following the end. The
window covers TRAIN and TEST.

| threshold | periods | sessions concerned | median duration | QQQ during the period | PSQ | SH | SQQQ |
|---|---|---|---|---|---|---|---|
| 6/8 | 38 | 34% | 2 sessions | +0.84% on average, up 74% of the time | −0.79%, 29% winning, cumulative −26.8% | −0.46%, 37% winning, cumulative −16.6% | −2.88%, 26% winning, cumulative −69.9% |
| 5/8 | 51 | 49% | 2 sessions | +0.73%, up 75% of the time | cumulative −28.8% | cumulative −20.6% | cumulative −73.9% |
| 7/8 | 33 | 24% | 2 sessions | +0.99%, up 73% of the time | cumulative −28.2% | cumulative −21.9% | cumulative −69.9% |

On the day 6 of the 8 tickers switch to a bearish trend, the index has already
fallen, then it rebounds in nearly 3 cases out of 4. The periods are
short, 2 sessions at the median, and an inverse bought at that moment buys the
bottom. It is not a matter of fees: about 20 trades × $1 to $1.5, i.e.
around thirty dollars, against $200 to $900 of losses. Nor is it
a lack of opportunities: in TEST, out of 140 bearish sessions (median run),
105 had the line free at 9:30.

SQQQ loses 2.6 times more than PSQ cumulatively: the ×3 leverage amplifies an
already losing bet.

**The "lost" long trade.** It appears in one TRAIN perturbation for
PSQ and for SQQQ: RKLB at $5.47 and $4.75, i.e. 170 to 210 shares. The
engine's size rule reserves $0.35 for fees, but at that number of
shares the fees come to $0.60 to $0.74. As soon as the inverse's losses
push the cash below $1,000, the buy fails by a few cents. It is
an artifact of the engine, not a real conflict with the long. It does not
change the verdict: criteria 1 to 3 already fail.

## 4. Practical constraint: US ETFs are off-limits to Zak

Zak is a French resident, with an IBKR account in EUR. For retail clients
in the EEA, IBKR blocks any PRIIPs product without a key information document
(KID). US issuers generally do not publish one, so PSQ, SH
and SQQQ cannot be bought by Zak. The backtest on these ETFs serves only
as an indicator.

UCITS equivalents listed in Europe:
- **Xtrackers S&P 500 Inverse Daily Swap UCITS ETF 1C**, ISIN LU0322251520,
  fees 0.50%/year. Listed in London (XSPD, in USD), in Milan (XSPS, in EUR)
  and on BX Swiss.
- **Amundi Nasdaq-100 Daily (−1x) Inverse UCITS ETF Acc**, ISIN LU1327051279,
  fees 0.60%/year. Listed on Xetra and other German exchanges. Small fund
  (about €33M to €47M).

What I have not checked:
- whether these ETFs can actually be bought from Zak's account (KID in English
  or in French, marketing rights in France);
- their actual spreads.

There is also a timing obstacle. These exchanges close at 17:30 (Xetra,
Milan) or 16:30 London time, i.e. 11:30 in New York. They
overlap only the first two hours of the US session, whereas
the rule tested sells the inverse at the moment a long arrives, at any
time of day.

## 5. Conclusion

**Rejected.** Buying an inverse ETF when the 8 tickers are bearish
loses between $152 and $1,011 (−15 to −101%) in TEST depending on the ETF and
the threshold, and worsens the max drawdown by 5 to 26 points. The "6 of 8
bearish" regime does not predict a decline in the index; rather, it signals
its end. Do not propose again an inverse or a short triggered by this regime.
To play the decline, we would need a signal that anticipates it, and none of
the price signals tested since September manages to.

## Limitations

- The window is 29 months long, in a bull market. An inverse loses there by
  construction; a long decline like the one in 2022 could give a different
  result. We cannot test it: no 1h bars before 2023, and RKLB,
  IONQ, HOOD, SOFI and RIVN went public in 2020-2021. The diagnosis
  of section 3, however, does not depend on the market's direction: the regime
  comes after the decline.
- Intraday sale prices reconstructed from QQQ or SPY, with
  a small tracking error. The 9:30 sales and the closes use
  the real prices.
- Fixed line of $1,000, no steps, as in section 15.

Sources:
- [justETF, Xtrackers S&P 500 Inverse Daily Swap UCITS ETF 1C](https://www.justetf.com/uk/etf-profile.html?isin=LU0322251520)
- [DWS, fund factsheet](https://etf.dws.com/download/asset/033cb1ec-632f-42a9-bc47-7c1730928d4e)
- [justETF, Amundi Nasdaq-100 Daily (−1x) Inverse UCITS ETF Acc](https://www.justetf.com/en-be/etf-profile.html?isin=LU1327051279)
- [BAWAG, Amundi Nasdaq-100 Daily (−1x) Inverse, quotes](https://markets.bawag.at/etf/tts-313178678/MUL-AN1D1IUE-A)
- [IBKR, PRIIPs Regulation](https://ibkb.interactivebrokers.com/node/2993)
