# Copying insider purchases (Form 4): criterion met, nothing tradable

> Translated from French on 27 Nov 2026. The French original is in commit `3cdd699`; the method, frozen before the data was downloaded, is in commit `f0f0c9f`.

26 Oct 2026. Status: **finished**. The results are at the bottom, after the method, which has not changed.

## First attempt (blocked)

- Planned source: the SEC's quarterly "Insider Transactions Data Sets" (ZIP archives of TSV files, since 2006).
- Declared User-Agent: `ibkr-week-trading-bot-research https://github.com/Zak1206/ibkr-week-trading-bot`, with no email address.
- Response: 403, on the page (`/dera/data/form-345`) as well as on a ZIP (`2024q1_form345.zip`). The error page refers to the SEC's "Fair Access" policy.
- Three requests in total, so it is not a rate problem. The SEC asks for a User-Agent that contains a name and a contact email address. Ours has neither.
- Nothing was circumvented: no other User-Agent, no scraping of another site.

Zak then agreed to declare a contact address. It is passed through an environment variable (`SEC_USER_AGENT`) at launch, and is not written in any file of the repository.

## Method, fixed before any data

These rules will apply as they stand once the data is accessible. Anything added afterwards will be labelled "post-hoc".

**Question.** Does buying after an insider's open-market purchase beat chance after costs? Decisive horizons: 1 and 5 sessions. Horizons of 20 and 60 sessions: for information only.

**Events.**
- We keep only forms of type `4` (not `4/A`), transactions with code `P` that are acquisitions (`A`), with a price > 0.
- Excluded securities: those containing PREFERRED, NOTE, WARRANT, UNIT or DEBENTURE.
- We keep filers who are officers (Officer) or directors (Director). Those who are only shareholders with more than 10% are set aside.
- The amount of a filing is the sum of shares × price over its `P` transactions.
- Entry at the open of the first session after `FILING_DATE`. The dataset does not give the filing time, so there is never a same-day entry. We never use the transaction date.
- Ticker check: the transaction price must be within ±20% of the unadjusted Yahoo close on the transaction day, rebuilt from the splits. Otherwise the event is discarded. This protects against tickers reassigned to another company.
- Only one event per stock within a 5-session window.

**Variants, three at most:**
- (a) any purchase ≥ $25k by an officer or a director;
- (b) cluster purchase: at least 2 distinct filers, each with a filing ≥ $25k, within 10 calendar days. The event is dated on the filing that brings the count to 2;
- (c) CEO or CFO ≥ $100k. The title must contain CEO, CHIEF EXECUTIVE, PRINCIPAL EXECUTIVE, CFO, CHIEF FINANCIAL or PRINCIPAL FINANCIAL.

**Tradable universe**, measured at the close of the filing day, so before the entry:
- US common stocks with an unadjusted price > $5;
- 20-session average volume > $5M;
- Yahoo daily prices.

Survivorship bias (delisted stocks missing from Yahoo) will be reported, with the share of events lost per year.

**Costs.**
- IBKR commission of max($0.35, $0.0035 × shares) per order, on a $1,000 line in whole shares.
- Round-trip spread of 3 bp above $20M of average volume, 10 bp between $5M and $20M.

**Comparisons.**
- Matched control: same stock, 16 entries drawn within ±30 sessions, excluding ±5 sessions (contaminated neighbourhood, see the research of 29 Sep), same exit.
- Excess over SPY on the same sessions.
- 95% CI by bootstrap clustered by entry date (2,000 draws).
- Train: 2012 → 2019. Test: 2020 → latest data. We move to 2021 only if the train has fewer than 200 events per variant. This rule is decided before looking at the results.

**Adoption criterion** (the same as in the research of 29 Sep): 95% CI of the edge > 0 on the train, AND mean > 0 on the test, at 5 sessions. Otherwise it is rejected. Benchmark: for about 170 trades to beat chance at 95%, an edge of about +1.2% per trade is needed.

**Actionable version.**
- 1 line × $1,000, SL −10% / TP +25% / exit at the close of the 5th session, daily simulation.
- If a day hits both the SL and the TP: we count the SL.
- On a gap: exit at the open.
- Several events on the same day with the line free: we take the largest amount.
- Outputs: $/month and %/month, signals per month, worst month.
- Comparison with SPY and with the week strategy. Caution: its figures of 29 Sep come from the rule "exit at 5 sessions whatever the P/L", the one in force before 6 Oct.

## What this changes for the bot

Nothing during the current test: frozen protocol, universe of 8 stocks, verdict at 30 trades. Even if adopted, this lead would be a different strategy, with a different universe, to be tested separately.

## Results (26 Oct 2026)

Scripts: `scripts/research_insider_fetch.py` (SEC ZIPs), `research_insider_events.py` (filings), `research_insider_prices.py` (Yahoo prices), `research_insider_study.py` (method above).

**Data.**
- 77,315 candidate filings since 2012: officer or director, at least $25k, transaction price of at least $3.
- 7,028 tickers. 4,031 have Yahoo prices, 2,997 do not (delisted, acquired or renamed).
- Check of the missing ones: none is listed today according to the Nasdaq Trader lists of 26 Oct, except PARA, a reassigned ticker, with no history.
- A first download had mistaken Yahoo rate limits for delistings: 478 live stocks (GE, JNJ, HD…) wrongly marked as missing. Fixed before any analysis.
- The ticker check (±20%) passes for 89.6% of the filings that have prices.

**Survivorship bias.** Share of filings whose ticker has prices: about 50% from 2012 to 2017, 61% in 2019, 67% in 2020, 80% in 2023, 97% in 2026. Companies that disappeared, often through bankruptcy, are missing mostly from the training period: its absolute returns are inflated. The edge over the control is less so, since the control is the same stock.

**5-session event study** (costs included; control = same stock, ±30 sessions excluding ±5):

| variant | events (train / test) | edge vs control, train [95% CI] | edge vs control, test [95% CI] | mean net, test | difference vs SPY, test [95% CI] |
|---|---|---|---|---|---|
| (a) officer/director ≥ $25k | 6,512 / 8,709 | +0.65% [+0.45, +0.87] | +0.31% [−0.20, +0.83] | −0.10% | −0.12% [−0.41, +0.19] |
| (b) cluster purchases | 1,347 / 2,122 | +1.05% [+0.65, +1.43] | +0.75% [−0.15, +1.66] | −0.10% | +0.04% [−0.51, +0.63] |
| (c) CEO/CFO ≥ $100k | 1,329 / 2,035 | +1.12% [+0.76, +1.48] | +0.60% [−0.18, +1.39] | +0.03% | +0.07% [−0.46, +0.59] |

**Verdict under the frozen criterion: all three variants pass** (train 95% CI > 0 AND test mean > 0 at 5 sessions).

At 1 session, the edge over the control is significant in test for all three (+0.35% to +0.56%), and so is the difference vs SPY for (c): +0.32% [+0.02, +0.62]. At 20 and 60 sessions, the edge over the control grows (+1.5% to +6%), but the difference vs SPY remains non-significant in test.

**What the criterion does not say.** In test, at 5 sessions:
- the edge over the control is not significant on its own;
- the net return, without any comparison, is about 0;
- the difference vs SPY is about 0.

The edge comes mostly from the stock doing worse around the purchase: insiders buy after a decline. It does not come from a gain over the market.

**Tradable version** (1 line × $1,000, SL −10% / TP +25% / exit at 5 sessions, costs included). SPY held at all times returns +$11.1/month over the full period, +$11.9/month in test.

| variant | trades | $/month, full period | $/month, test | months < 0 in test | worst month |
|---|---|---|---|---|---|
| (a) | 742 | +$13.1 (+1.3%) | +$16.2 (+1.6%) | 52% | −$674 (Feb 2022) |
| (b) | 581 | +$25.8 (+2.6%) | +$18.5 (+1.9%) | 46% | −$345 (Jan 2022) |
| (c) | 618 | +$4.6 (+0.5%) | −$2.7 (−0.3%) | 52% | −$345 (Aug 2019) |

Post-hoc checks of the tradable version (95% CI by bootstrap over trades):
- (b) is the only significant one over the full period: +0.80% per trade [+0.25, +1.34], +0.55% vs SPY on the same days [+0.04, +1.07]. In test, nothing is significant any more: +0.52% [−0.36, +1.42], and +0.29% vs SPY [−0.54, +1.14];
- (a) and (c): nothing significant, neither over the full period nor in test;
- the worst trade is real: Kodiak Sciences (KOD), −80% overnight on 23 Feb 2022 after a failed clinical trial. The −10% stop does not protect against such a gap;
- the current week strategy makes about +$55/month over a comparable test period (inverse ETF report), with a universe chosen in hindsight.

**Conclusion.** The effect described in the studies exists: a stock does better after an insider purchase than on the other dates around it, and the frozen criterion confirms it. But for Zak's question, making money over a one-week horizon with one line, it is not demonstrated: in test, the best variant makes +$18.5/month against +$11.9 for SPY, with no significant difference, one month in two negative and gaps of −80%. **Criterion met, but not actionable.** Not to be added to the bot. Possibly to be revisited at 20-60 sessions, on a wider universe, with data free of survivorship bias (paid).
