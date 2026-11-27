# Contabo deployment (Windows VPS) — Bot + IB Gateway

Goal: bot + IB Gateway 24/7 without your PC.

## 1. Order the VPS

1. [contabo.com](https://contabo.com) → **VPS** → **Cloud VPS**
2. Choose **Windows Server** (not Linux)
3. Minimum config OK: **4 vCPU / 8 GB RAM** (or the cheapest Windows option if available)
4. Region: **EU** (close to you)
5. Write down the **IP**, the **admin login** and the **password** (Contabo email)

## 2. Connection (Remote Desktop)

On your Windows PC:

1. `Win + R` → `mstsc` → Enter
2. **Computer**: VPS IP
3. User: `Administrator` (or the one provided)
4. Contabo password

You are now on a remote Windows machine (like your PC).

## 3. Install the tools

**Admin** PowerShell on the VPS:

```powershell
# Python 3.12
winget install Python.Python.3.12 --accept-package-agreements --accept-source-agreements

# Git (optional, for clone)
winget install Git.Git --accept-package-agreements --accept-source-agreements
```

Close and reopen PowerShell, then:

```powershell
cd C:\
mkdir Trading_Bot
cd Trading_Bot
```

**Copy the project** from your PC (OneDrive):
- Option A: `git clone` if private GitHub repo
- Option B: zip `Trading_Bot` on your PC → send it via RDP (copy-paste into the session) or Google Drive
- Option C: `scp` from your PC

**Required** files on the VPS:
- the whole folder except `.venv` (it is recreated)
- `.env` and `.env.ibkr_paper` (secrets)
- `installers\ibgateway-latest-standalone-windows-x64.exe`

```powershell
cd C:\Trading_Bot
py -3.12 -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
```

## 4. IB Gateway (paper)

1. Install: `installers\ibgateway-latest-standalone-windows-x64.exe`
2. Launch **IB Gateway**
3. Login: **IB API** + **Paper Trading**
4. **Configure → Settings → API**:
   - Port **4002**
   - Socket clients: ON
   - Read-Only: OFF
   - Trusted IP: `127.0.0.1`
5. Leave Gateway **connected**

## 5. Bot config

Check `C:\Trading_Bot\.env.ibkr_paper`:

```env
IBKR_ENABLED=1
IBKR_AUTO_EXECUTE=1
IBKR_HOST=127.0.0.1
IBKR_PORT=4002
IBKR_CLIENT_ID=7
PREMARKET_PREP_ENABLED=0
```

Manual test:

```powershell
cd C:\Trading_Bot
.\.venv\Scripts\python.exe main.py --env-file ".env.ibkr_paper" --no-portfolio-prompt
```

You should see: `[IBKR] IBKR connecte (paper)...` (IBKR connected)

## 6. Launch at startup (24/7)

### A. IB Gateway at Windows login

1. IB Gateway shortcut → right-click → **Copy**
2. `Win + R` → `shell:startup` → paste the shortcut
3. Gateway opens at each reboot (manual IBKR re-login if the session expires)

### B. Bot as a scheduled task

Admin PowerShell:

```powershell
$action = New-ScheduledTaskAction -Execute "C:\Trading_Bot\.venv\Scripts\python.exe" -Argument "main.py --env-file .env.ibkr_paper --no-portfolio-prompt" -WorkingDirectory "C:\Trading_Bot"
$trigger = New-ScheduledTaskTrigger -AtStartup -Delay (New-TimeSpan -Minutes 2)
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 5)
Register-ScheduledTask -TaskName "TradingBot" -Action $action -Trigger $trigger -Settings $settings -User "SYSTEM" -RunLevel Highest
```

**Order**: Gateway must be connected **before** the bot (2 min delay at boot).

### C. Quick manual relaunch

```powershell
cd C:\Trading_Bot
.\scripts\start_bot.ps1
```

## 7. VPS security

- Change the admin password after the 1st login
- **Windows Firewall**: no need to open port 4002 to the Internet (bot + Gateway local on `127.0.0.1`)
- **Never** commit `.env` to GitHub
- Backup: `positions.json`, `trades_journal.jsonl`, `.env`

## 8. Telegram from the VPS

Same `TELEGRAM_BOT_TOKEN` and `TELEGRAM_CHAT_ID` in `.env` → `/status` and `/report` work as they do locally.

## Troubleshooting

| Problem | What to check |
|----------|--------|
| Bot does not connect to IBKR | Gateway open? Paper + port 4002? |
| Gateway disconnected after reboot | Re-login to IBKR; consider IB Key / persistent session |
| Bot stopped | Task Manager → TradingBot → History |
| Market closed | Normal — scanning resumes at the US open |

## Cost

~**€8–12/month** depending on the Contabo Windows offer (check the current price on the site).
