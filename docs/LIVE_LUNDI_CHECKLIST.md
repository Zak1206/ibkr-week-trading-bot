# Checklist — going LIVE on Monday

> Translated from French on 27 Nov 2026. Written in June-July 2026 for an earlier configuration; kept as a record.

> Paper closed (+$102, 63 trades, 62% WR, as of 25 Jun 2026; the whole V2 phase, to 13 Aug, ended at 78 trades and +$151.95, see the README). Live config ready in `.env.ibkr_live`.

---

## Sunday evening (or Monday before 9:30 NY)

### 1. Archive the paper
```powershell
cd "C:\Trading_Bot"
.\scripts\archive_paper_ibkr.ps1
```
→ Copies journal/positions into `archive/ibkr_paper_2026-05-23_2026-06-25/`

### 2. IB Gateway — switch to LIVE
- Close the **paper** session if it is open
- Open IB Gateway in **Live** mode (not Paper Trading)
- API: port **4001**, trusted IP `127.0.0.1`
- Check that the API connection is green, **Client ID free** (live = `9` in `.env.ibkr_live`)

### 3. Account & capital
- [ ] Live IBKR account active, funds available (~$1,000 planned)
- [ ] No unwanted orphan positions at IBKR
- [ ] `IBKR_ACCOUNT=` left empty is OK if there is only one live account in the Gateway

---

## Monday morning (before the US open, 9:30 NY / 15:30 Paris)

### 4. First live launch
```powershell
.\scripts\start_bot_live.ps1
```
→ Asks for the confirmation `oui` ("yes"), a safeguard against accidental clicks

**First time only** (empty live journal):
```powershell
.\.venv\Scripts\python.exe main.py --env-file ".env.ibkr_live" --reset-positions --no-portfolio-prompt
```

### 5. Checks (5 min)
- [ ] Log: `IBKR connecte (live)` ("IBKR connected") — port **4001**, not 4002
- [ ] Telegram: startup message, IBKR AUTO mode
- [ ] Cockpit: http://127.0.0.1:8765 — budget $1,000, 0 positions
- [ ] No paper instance running in parallel (otherwise Client ID / prices break)

### 6. During the session
- Telegram on every TP/SL close
- Do not change the config in week 1
- When in doubt: stop the bot, no manual selling except in an emergency

---

## Live files (separate from paper)

| File | Role |
|---------|------|
| `.env.ibkr_live` | Live config |
| `trades_journal_live.jsonl` | Live journal |
| `positions_live.json` | Live positions |
| `scripts/start_bot_live.ps1` | Launch |

---

## Week 1 — rules

- Same strategy as paper (sniper, SL -2% / TP +4%, 5 slots)
- Capital: **$1,000** — maximum acceptable loss = the whole lab budget
- No 6th slot, no TP change this week
- Record every paper vs live difference (slippage, order rejection) in a personal file

---

## If something goes wrong

| Problem | Action |
|----------|--------|
| Port 4002 instead of 4001 | Gateway still in paper → switch back to live |
| Client ID already in use | Kill the other `python main.py`, restart the Gateway |
| IBKR price unavailable | Normal if routing is not ready — Yahoo takes over (live config) |
| PreSubmitted order with no fill | Market closed or Gateway not routed — wait for the open |

---

*LinkedIn post V2 published. Post V3 = on the day of going live or after 1 week with real figures.*
