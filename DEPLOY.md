# Bot deployment (server)

This guide aims to run the bot **24/7** on a Linux machine (VPS), with automatic restart. Telegram alerts and the journal (`trades_journal.jsonl`) work on the same principle as locally.

## Recommended option: Oracle Cloud (Always Free)

Oracle offers a **free VM** (often 1 vCPU / 1 GB RAM), enough for a Python script that polls Telegram and calls APIs. Limits: sign-up with a bank card, regional quotas.

1. Create an Oracle Cloud account, then create an **Ubuntu 22.04 VM** (Always Free shape).
2. Open port **SSH 22** in the *Network Security Groups* / firewall (no need to open a port for Telegram: the bot uses outgoing connections).
3. Connect over SSH: `ssh ubuntu@SERVER_IP`
4. Install Python and git (if needed):

```bash
sudo apt update && sudo apt install -y python3 python3-venv python3-pip git
```

5. Copy the project to the server (git clone, or `scp -r` from your PC).
6. In the project folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

7. Create a `.env` file on the server (same variables as locally: `GROQ_API_KEY`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`, etc.). Never commit the `.env`.

8. Manual test:

```bash
source .venv/bin/activate
python main.py --budget-usd 1000 --horizon-days 7
```

9. **systemd** service to relaunch at boot and after a crash. Create `/etc/systemd/system/trading-bot.service`:

```ini
[Unit]
Description=Trading Bot Telegram
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/home/ubuntu/Trading_Bot
Environment=PYTHONUNBUFFERED=1
ExecStart=/home/ubuntu/Trading_Bot/.venv/bin/python /home/ubuntu/Trading_Bot/main.py --budget-usd 1000 --horizon-days 7
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Adapt `User`, `WorkingDirectory` and `ExecStart` to your actual path.

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now trading-bot.service
sudo systemctl status trading-bot.service
```

Logs:

```bash
journalctl -u trading-bot.service -f
```

## Files to keep on the server

- `.env` (secrets)
- `positions.json` (position state)
- `trades_journal.jsonl` (history for `/report` and safeguards)
- `archive/` (reports of finished paper phases, e.g. eToro)
- `premarket_prep_state.json`, `fundamental_cache.json`, etc. if you use them

Remember **backups** (periodic copy or sync).

## Change paper phase (e.g. eToro → IBKR)

1. Copy `positions.json`, `trades_journal.jsonl`, `flash_state.json` into `archive/<nom_phase>/` + a `BILAN.md`.
2. Set `TRADING_CAMPAIGN_ENABLED=0`, a new `TRADING_OBJECTIVE_START_DATE`, `TRADING_BROKER=ibkr`.
3. Start again with an empty journal and an empty `positions.json` (or `--reset-positions` at the first launch).

Typical IBKR paper launch (Windows, venv):

```powershell
.\.venv\Scripts\python.exe main.py --budget-usd 1000 --horizon-days 7 --no-portfolio-prompt
```

Optional profile: `--env-file ".env.ibkr_paper"`.

## Other hosts

- **Low-cost VPS** (Hetzner, OVH, etc.): often €4–5/month, simple and stable.
- **Render / Railway / Replit (free)**: often **sleep** or quotas; poorly suited to a bot that must run continuously without interruption.
- **GitHub Actions (cron)**: possible for a scan every X minutes, but not ideal for "flash" mode / fast Telegram polling.

## Security

- Never publish `TELEGRAM_BOT_TOKEN` or `GROQ_API_KEY`.
- Restrict SSH access (keys, not a weak password).
- By default, execution is **manual** (`/confirm_buy`, `/confirm_sell`). For **automatic IBKR** execution: IB Gateway/TWS open + `IBKR_ENABLED=1` and `IBKR_AUTO_EXECUTE=1` (see `.env.ibkr_paper`).

## Telegram command `/report`

Once the bot is online, send **`/report`** in the configured chat (`TELEGRAM_CHAT_ID`) for a summary of realized PnL (journal), an approximate win rate and the estimated unrealized PnL on open lines.
