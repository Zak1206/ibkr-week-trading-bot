# Free deployment: Oracle Cloud Always Free (ARM) — bot + IB Gateway paper

The bot and IB Gateway run 24/7 in Docker on a free VM, without your PC.
Files: `deploy/oracle/`.

## 1. Create the account and the VM

1. [oracle.com/cloud/free](https://www.oracle.com/cloud/free/): create an account (a card is requested for verification, nothing is charged).
2. **Home region**: it is permanent, and the free VM can only be created there. Pick a European region (Frankfurt, Paris, Amsterdam…).
3. Compute → Instances → **Create instance**:
   - Image: **Ubuntu 24.04** (not "Minimal")
   - Shape: **VM.Standard.A1.Flex**, **2 OCPU / 12 GB** (the free maximum since June 2026)
   - SSH: download the private key (or paste your public key)
4. "Out of host capacity" message: try again later or try another "availability domain". This is common.
5. Recommended: switch the account to **Pay As You Go** (still €0 if you stay within the free tier). Otherwise Oracle may reclaim a VM it considers idle over 7 days.

Open nothing other than port 22 in the "Security List".

## 2. Prepare the VM

From your PC:

```powershell
ssh -i C:\chemin\cle.key ubuntu@VM_IP
```

On the VM:

```sh
git clone https://github.com/Zak1206/ibkr-week-trading-bot.git Trading_Bot
cd Trading_Bot
sudo sh deploy/oracle/setup_vm.sh
exit
```

Reconnect over SSH (docker group).

## 3. Send the private files

They are gitignored, so they are not in the clone. From your PC, in `C:\Trading_Bot`:

```powershell
scp -i C:\chemin\cle.key .env .env.ibkr_paper positions.json trades_journal.jsonl swap_pending.json ubuntu@VM_IP:~/Trading_Bot/
```

Then the Gateway credentials, on the VM:

```sh
cd ~/Trading_Bot/deploy/oracle
cp gateway.env.example .env
nano .env        # TWS_USERID / TWS_PASSWORD of the paper account
chmod 600 .env ../../.env ../../.env.ibkr_paper
```

## 4. Stop the bot on the PC

One bot at a time: otherwise a Telegram conflict (409) and a client ID 8 conflict at IBKR.
Close `main.py` and Gateway on Windows, and leave the `LaunchTradingBots1430` task disabled.

## 5. Launch

```sh
cd ~/Trading_Bot/deploy/oracle
docker compose up -d --build
docker compose logs -f bot
```

Gateway takes about 1 minute to connect; the bot waits until it answers on 4002.

## 6. Cockpit and Gateway screen from the PC

Nothing is exposed to the internet. Open a tunnel:

```powershell
ssh -i C:\chemin\cle.key -L 8765:127.0.0.1:8765 -L 5900:127.0.0.1:5900 ubuntu@VM_IP
```

- Cockpit: http://127.0.0.1:8765
- Gateway screen (if `VNC_SERVER_PASSWORD` is set): VNC client on `127.0.0.1:5900`

## Useful commands

```sh
docker compose ps                 # status
docker compose logs -f bot        # bot logs
docker compose logs -f ib-gateway # Gateway / IBC logs
docker compose restart bot        # restart the bot
docker compose down               # stop everything
git pull && docker compose up -d --build   # code update
```

`watch_gateway.sh` runs every minute (cron of the `ubuntu` user). If API port 4002 stays closed for 3 minutes, it relaunches the Gateway container to log in again with the password, then restarts the bot. A healthy 23:45 restart (~20 s) does not trigger it. At most 2 relaunches per hour. It also checks that the bot sees port 4004 of the Gateway: if Docker relaunched the Gateway container on its own (seen on 19 Oct at 23:45), the bot stays in the old network (no more DNS, no more IBKR, no more Telegram), and the watchdog restarts it. Finally, if the bot is running but has not written any log line for 45 minutes (it writes at least one per 30-min cycle, market open or not), it restarts the bot and sends a Telegram alert: on 23 Oct, a cycle stayed stuck for 17 h on an IBKR request that got no answer. And if IBKR no longer answers the bot for two cycles in a row (reconciliation failing) while port 4002 stays open, it relaunches the Gateway as for a closed port. This happened on 26 Oct: after the IBKR server reset at 06:25, the Gateway stayed for 8 h on "Unrecognized Username or Password" with the port open. After a relaunch, it checks that port 4002 is open again and that the bot writes "IBKR connecte" (IBKR connected) within 60 s. Each relaunch sends a Telegram alert ("Bot reconnecte" (bot reconnected) or "ECHEC" (failure)), except the night relaunch (port closed between 23:45 and 23:59) when it succeeds: about 2 nights a week, the token of the IBC automatic restart is refused from 23:45:08 ("Unrecognized Username or Password"), and the relaunch fixes it in ~12 s (15 nights out of 43 from 13 Oct to 26 Nov). It is then only written to the log ("relance de nuit reussie, pas d'alerte Telegram", i.e. night relaunch succeeded, no Telegram alert). After 2 relaunches in one hour, a single alert, then it waits for the next hour. Log: `deploy/oracle/gateway_watch.log`.

`boot_report.sh` (`@reboot` cron of the `ubuntu` user) sends a Telegram message 7 minutes after each VM restart: container status, API port 4002, bot connected or not. Without it, a Gateway that does not come back would go unnoticed, since the bot only sends its startup message once connected. Log: `deploy/oracle/boot_report.log`.

```sh
(crontab -l; echo "@reboot /home/ubuntu/Trading_Bot/deploy/oracle/boot_report.sh") | crontab -
```

The state (`positions.json`, `trades_journal.jsonl`…) lives in `~/Trading_Bot` on the VM. To fetch the journal on the PC:

```powershell
scp -i C:\chemin\cle.key ubuntu@VM_IP:~/Trading_Bot/trades_journal.jsonl .
```

## What does not change

- Same `.env.ibkr_paper` profile, same strategy, same client ID 8. The only server override: the cockpit listens inside the container (`deploy/oracle/server.overrides`).
- Gateway restarts on its own every evening at 23:45 (IBC). The paper account normally has no two-factor authentication. If IBKR asks for it, approve it on the phone.
- Live profile: not planned here. Do not mix it with paper.
