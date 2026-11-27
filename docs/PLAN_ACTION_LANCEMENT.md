# Action plan — Launching the bot (paper → live)

> Translated from French on 27 Nov 2026. Written in June-July 2026 for an earlier configuration; kept as a record.

> Step-by-step guide. Each step is tagged: **code** · **ops** · **legal** · **acquisition** · **finance**  
> You can go through it in order: each phase deliberately mixes the topics so you avoid doing everything in one block.

---

## Overview

```
Phase 1 — Solid paper           →  the bot runs without surprises
Phase 2 — Observability         →  you see everything, you understand everything
Phase 3 — 24/7 infra            →  no need to leave your PC on any more
Phase 4 — Personal framework    →  you trade knowing what you are doing
Phase 5 — Live capital          →  real money, small step
Phase 6 — (Optional)            →  image, audience, monetization
```

**Indicative budget**

| Phase | Cost |
|-------|------|
| 1 → 2 | €0 |
| 3 (local PC) | €0 |
| 3 (Windows VPS + IB Gateway) | ~€10–15/month |
| 4 | €0 (self-education) · lawyer/tax adviser if needed: on quote |
| 5 | your capital (e.g. $1,000) · IBKR US commissions ~$0 |
| 6 | €0 (organic) |

---

## Phase 1 — Solid paper

**Goal**: 4–6 weeks of IBKR paper with no critical bug, frozen config.

### Steps

**1.1** · **code** — Set the paper config in `.env` + `.env.ibkr_paper`  
- `IBKR_ENABLED=1`, `IBKR_AUTO_EXECUTE=1`, port `4002`  
- Budget `TRADING_BUDGET_USD=1000`, `TRADING_MAX_OPEN_POSITIONS=5`  
- SL/TP at fill (`recalc_sl_tp_at_fill` already in place)  
- Re-entry cooldown at `0` or a deliberately chosen value  

**1.2** · **ops** — Daily routine (15 min)  
- Open IB Gateway → paper connected  
- Start the bot (`scripts/start_bot.ps1` or `python main.py`)  
- Check `cockpit_live.json`: slots, PnL, live prices  

**1.3** · **code** — Fix the missing `signal_buy` journal entry  
- Log `signal_buy` **before** the IBKR order  
- Add `decision_source: rules-buy | llm` to the journal  

**1.4** · **finance** — Write it down every week in a personal file  
- Realized PnL (`trades_journal.jsonl` → event `trade_closed`)  
- Win rate, average gain, average loss  
- No live decision before **≥ 30 stable paper trades**  

**1.5** · **legal** — Minimum reading (1 h)  
- IBKR paper vs live terms  
- Difference between a **personal** and a **professional** account (if one day you manage third-party money → a different world)  

**✓ Phase done when**: no unexplained IBKR desync, complete journal, you know why each trade entered/exited.

---

## Phase 2 — Observability

**Goal**: no longer discover a stop or a buy "by surprise".

### Steps

**2.1** · **code** — Reliable Telegram  
- `TELEGRAM_NOTIFY_IBKR_CLOSE=1`  
- Check that there is an alert at every `trade_closed` (TP, SL, flat)  

**2.2** · **code** — Cockpit  
- `python cockpit_web.py` locally during US sessions  
- Columns: invested, SL/TP distance, entry confidence  

**2.3** · **ops** — Automated weekly review  
- Quick PnL command (see `docs/PARCOURS_CREATION_BOT.md`)  
- Compare with the IBKR screen (source of truth for execution)  

**2.4** · **acquisition** — First public footprint (optional, 30 min)  
- **Private** LinkedIn draft: "I am paper-trading a Python + IBKR bot"  
- No promise of returns, no screenshot showing the balance  

**2.5** · **code** — Tighten the sniper if there are too many "noise" stops  
- Test `BUY_FIXED_STOP_PCT=2.5` or `BUY_SNIPER_BREAKOUT_REQUIRED=1`  
- **One** variable at a time, record the impact over 2 weeks  

**✓ Phase done when**: you get a Telegram message for every close and you can explain each loss in one sentence.

---

## Phase 3 — 24/7 infra

**Goal**: the bot runs during US hours without your PC.

### Steps

**3.1** · **ops** — Choose the hosting  

| Option | Cost | IB Gateway |
|-------|------|------------|
| Your PC left on, via RDP | €0 | Easy |
| Windows VPS (Contabo) | ~€10–15/month | Easy — see `CONTABO_DEPLOY.md` |
| Linux VPS + bot only | ~€5–7/month | IB Gateway on Linux = a pain |
| Oracle Always Free | €0 | Linux, same constraint |

**Recommendation**: a **Windows** VPS if you want IB Gateway on the same machine.

**3.2** · **code** — Deploy to the VPS  
- Copy the project (without `.venv`)  
- Recreate the venv, `pip install -r requirements.txt`  
- Copy `.env` and `.env.ibkr_paper` (secrets **never** on GitHub)  

**3.3** · **ops** — IB Gateway as a service  
- Install `installers/ibgateway-latest-standalone-windows-x64.exe`  
- API port `4002`, trusted IP `127.0.0.1`  
- Windows scheduled task: restart Gateway + bot at boot  

**3.4** · **legal** — Data & security  
- VPS: strong password, RDP restricted to your IP if possible  
- No Telegram / Groq tokens in a public repo  
- Journal = sensitive data (trade history)  

**3.5** · **finance** — Infra budget  
- ~€15/month VPS + €0–5/month Groq if LLM usage is high  
- Paper = €0 of capital at risk  

**✓ Phase done when**: a full week with no manual intervention during US hours.

---

## Phase 4 — Personal framework (before live)

**Goal**: know what you are doing legally and tax-wise **for yourself**.

> This is not legal advice. For your case (France / another country), a tax adviser is still the right finishing step.

### Steps

**4.1** · **legal** — Clarify the status  
- Trading on a **personal IBKR account** = individual investment (the simplest)  
- You do **not sell** signals to others → no PSI/DASP regulation for now  
- If one day you manage other people's money → stop, a different framework (CIF, company, etc.)  

**4.2** · **legal** — Taxation (France, indicative)  
- Capital gains on securities: choice of regime (PFU 30% or progressive scale + holding-period allowance depending on the age of the securities portfolio)  
- Keep an **Excel spreadsheet**: date, ticker, entry, exit, PnL, fees  
- The JSONL journal already helps you — monthly export  

**4.3** · **finance** — Capital rule  
- Only go live with money whose **total loss** would not change your life  
- E.g. $1,000 is OK if it is your "lab" budget; not your emergency savings  

**4.4** · **acquisition** — Storytelling (optional)  
- Update `docs/PARCOURS_CREATION_BOT.md`: verified metrics only  
- Prepare 3 CV bullets (Python, IBKR, risk) — no made-up figures  

**4.5** · **code** — Pre-live technical checklist  
- [ ] Live `IBKR_PORT` (often `4001` / `7496`) in a separate `.env.ibkr_live`  
- [ ] `IBKR_STARTUP_REQUIRED=1` to refuse to trade if the Gateway is down  
- [ ] `RISK_DAILY_DD_LIMIT_PCT` cap tested in paper  
- [ ] Watchlist validated (share price compatible with the budget)  

**✓ Phase done when**: you have answered in writing "how much can I lose" and "how do I declare it".

---

## Phase 5 — Live capital (small step)

**Goal**: first live month with the **same** bot, reduced capital.

### Steps

**5.1** · **finance** — Open / activate IBKR live  
- Real account, minimal transfer  
- Start with **$300–500** or keep $1,000 if that is already planned  

**5.2** · **code** — Dedicated env file  
- Duplicate `.env.ibkr_paper` → `.env.ibkr_live`  
- `IBKR_PORT=4001` (live), live account in `IBKR_ACCOUNT`  
- **Never** mix paper and live on the same `CLIENT_ID` in parallel  

**5.3** · **ops** — Live week 1 in cautious mode  
- `TRADING_MAX_OPEN_POSITIONS=3`  
- `RISK_DAILY_DD_LIMIT_PCT=2`  
- No strategy change in the same week  

**5.4** · **code** — Compare paper vs live  
- Slippage, order rejections, SL executed at the right price  
- Record the differences in the logbook  

**5.5** · **legal** — Archiving  
- Monthly export of `trades_journal.jsonl` + IBKR statement  
- Keep for 6 years (common practice in France for supporting documents)  

**5.6** · **acquisition** — LinkedIn post (optional, after 1 month)  
- Format: problem → solution → lesson → **real figures**  
- Never: "guaranteed", "X% return"  

**✓ Phase done when**: 1 live month, max drawdown known, tax process documented.

---

## Phase 6 — (Optional) Audience & monetization

**Goal**: build on the project without selling "investment advice".

### Steps

**6.1** · **acquisition** — Educational content  
- LinkedIn series: bot architecture, JSONL journal, IBKR errors  
- Public GitHub **without** `.env`, without keys  

**6.2** · **legal** — Red line  
- OK: "here is my personal tool", technical tutorial, dev portfolio  
- Risky: selling signals, promising gains, managing other people's money  

**6.3** · **acquisition** — Soft monetization (if ever)  
- Training / mentoring on **code & infra** (not "buy this ticker")  
- Cockpit SaaS for individual traders = another project (+ legal)  

**6.4** · **code** — Portfolio repo  
- Clear README, diagram scan → rules → IBKR → journal  
- Blurred cockpit screenshot  

**✓ Phase done when**: you have a consistent "dev / automation" presence, not "trading guru".

---

## Recommended order (one-page summary)

| # | What to do | Tag |
|---|------------|-----|
| 1 | Stable paper config + daily routine | code, ops |
| 2 | Journal fix + Telegram on closes | code |
| 3 | 30+ documented paper trades | finance |
| 4 | Cockpit + weekly review | code, ops |
| 5 | (Optional) private LinkedIn draft | acquisition |
| 6 | Windows VPS + 24/7 Gateway | ops, code |
| 7 | Read up on personal taxation + capital rule | legal, finance |
| 8 | Separate `.env.ibkr_live` | code |
| 9 | Live with small capital, 3 slots max | finance, ops |
| 10 | Monthly export + archive | legal |
| 11 | (Optional) public post with real figures | acquisition |

---

## Project files

| Need | File |
|--------|---------|
| This plan | `docs/PLAN_ACTION_LANCEMENT.md` |
| CV / LinkedIn story | `docs/PARCOURS_CREATION_BOT.md` |
| Windows VPS | `CONTABO_DEPLOY.md` |
| IB Gateway | `IBKR_SETUP.md` · `installers/INSTALL_IB_GATEWAY.md` |
| PnL source of truth | `trades_journal.jsonl` |

---

*Last updated: 2026-06-02 — adjust the thresholds (trades, capital) to your paper results.*
