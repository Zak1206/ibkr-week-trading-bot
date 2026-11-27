# IBKR — automatic execution

The bot can send **market orders** through **IB Gateway** or **TWS** (local API).

## Prerequisites

1. IBKR account + **IB Gateway** (or TWS) installed on the same PC as the bot.
2. API enabled: *Configuration → API → Settings*  
   - Tick **Enable ActiveX and Socket Clients**  
   - Socket port = the one in `.env` (paper **4002**, live **4001**)
3. **Paper Trading** mode for tests.
4. Gateway paper login: your IBKR paper username (not stored in the repo).

## Enable auto execution

In `.env` (or at launch):

```env
IBKR_ENABLED=1
IBKR_AUTO_EXECUTE=1
IBKR_HOST=127.0.0.1
IBKR_PORT=4002
IBKR_CLIENT_ID=8
```

**Anti-interference (required)**

In IB Gateway → *Configure → Settings → API*:
1. **Master API client ID** = `8` (same value as `IBKR_CLIENT_ID`)
2. Only one bot connected — close the other scripts / Client 10, 30, etc. tabs
3. The bot tags its orders (`IBKR_ORDER_REF=TradingBot`) and cancels foreign sell orders (`IBKR_GUARD_FOREIGN_ORDERS=1`)

Without a Master client ID, another `clientId` can sell your positions (e.g. COIN liquidated by client 10).

Or a dedicated profile:

```powershell
.\.venv\Scripts\python.exe main.py --env-file ".env.ibkr_paper" --no-portfolio-prompt
```

## Behavior

| Signal | Action |
|--------|--------|
| ACHETER (buy, LLM cycle) | USD market buy → position confirmed automatically |
| VENDRE (sell) | Sale of the whole IBKR line |
| Stop loss / Take profit | Automatic sale when the price hits the level |
| FLASH buy / peak sell | Same, if filters OK |

- **Safeguards unchanged** (confidence, MACD, RR, daily drawdown, etc.).
- **Smart sizing**: no fixed cap by default (`IBKR_MAX_NOTIONAL_USD=0`). The amount comes from the dynamic engine (budget ~1,000 USD, max 2 lines, ATR, confidence, remaining cash).
- **SL / TP**: after each buy, the bot places a **stop** and a **take profit** at IBKR (`IBKR_PLACE_SL_TP=1`, GTC orders in an OCA group). If invalid, it falls back to local alerts.
- If the IBKR order fails and `IBKR_AUTO_FALLBACK_MANUAL=1`: back to `/confirm_buy` / `/confirm_sell` mode.
- `IBKR_MAX_NOTIONAL_USD`: optional, only if you want a manual cap (> 0).
- `IBKR_REQUIRE_MARKET_OPEN=1`: no order outside the US session.

## Security

- Start in **paper** (`IBKR_PORT=4002`).
- Only switch to live (`4001`) after validation.
- Keep Telegram: each fill sends an *ACHAT/VENTE AUTO IBKR* message (automatic IBKR buy/sell).

## Troubleshooting

| Problem | What to check |
|----------|--------|
| Connection refused | Gateway open? Right port? Unique `clientId`? |
| Order not filled | Market closed? Liquidity? Increase `IBKR_FILL_TIMEOUT_SEC` |
| Quantity 0 | `notional` too small vs the share price |
