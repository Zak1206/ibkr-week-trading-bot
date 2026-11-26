# -*- coding: utf-8 -*-
"""
Short et rebond quand le marche baisse (question de Zak, 13/11/2026).

Regles FIGEES AVANT le premier calcul: docs/reports/recherche-marche-baissier-2026-11-13.md,
section 1 (SHA-256 du fichier a l'ecriture des regles, 19h16 UTC: 637b6352...). En bref:
  - barres journalieres Yahoo, 8 tickers du bot, VIX, QQQ;
  - A = 03/01/2022 -> 28/06/2024, B = 01/07/2024 -> fin des donnees;
  - signal a la cloture de D, entree a l'ouverture de D+1, 1 ligne x 1000 $, actions entieres,
    frais IBKR max(0,35 ; 0,0035/action) par cote, 1,5 bp de spread par cote;
  - S1  short sur cassure (miroir du bot): clot < plus bas 20 j x (1 - 0,15 %), volume >= 1,15 x
        moyenne 20 j, bougie rouge, tendance journaliere de D-1 <= -1, RSI14 <= 60;
        stop +10 %, objectif -25 %, rachat a la cloture des la 5e seance si en gain;
        emprunt 10 %/an (sensibilite 0 et 30 %); S1a sans VIX, S1b si VIX(D) >= 22;
  - S2  rebond: VIX(D) >= 22, le titre au RSI(2) le plus bas s'il est < 10; achat, stop -10 %,
        vente a la 1re cloture > moyenne 5 j, sinon a la cloture de la 5e seance;
  - reference: short QQQ sous sa moyenne 200 j (de 2000 a 2026), emprunt 0,5 %/an;
  - hasard: 1000 tirages de N entrees parmi toutes les entrees possibles (meme sens, meme
    condition de VIX, memes sorties); score = somme des rendements nets en %.
Critere: argent gagne sur A et sur B, rang >= 80 % sur A et sur B et >= 90 % sur A+B,
et pour un short, positif sur A+B avec 30 %/an d'emprunt.

Usage: .\\.venv\\Scripts\\python.exe scripts\\research_bear.py
"""
from __future__ import annotations

import math
import os
import pickle
import sys

import numpy as np
import pandas as pd
import yfinance as yf

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import backtest_swing as BS  # noqa: E402

TICKERS = ["PLTR", "SMCI", "IONQ", "HOOD", "SOFI", "COIN", "RIVN", "RKLB"]
CACHE = os.path.join(HERE, ".bear_cache.pkl")
# Yahoo: `end` exclu. La barre du 13/11 est encore en formation au moment du calcul.
DATA_END = "2026-11-13"
PERIODS = {"A": ("2022-01-03", "2024-06-28"), "B": ("2024-07-01", DATA_END)}
LINE = 1000.0
FEE_MIN, FEE_PS = 0.35, 0.0035
HS = 1.5 / 10000.0
VIX_MIN = 22.0
N_RAND = 1000


def _flat(df: pd.DataFrame) -> pd.DataFrame:
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    df.index = pd.DatetimeIndex(df.index).tz_localize(None) if df.index.tz is not None else pd.DatetimeIndex(df.index)
    return df[["Open", "High", "Low", "Close", "Volume"]].astype(float).dropna(subset=["Open", "Close"])


def load() -> dict:
    # cache local ecrit par ce script lui-meme (gitignore), meme usage que les autres caches de recherche
    if os.path.exists(CACHE):
        with open(CACHE, "rb") as f:
            return pickle.load(f)
    out = {}
    for tk in TICKERS + ["^VIX", "QQQ"]:
        start = "1999-01-01" if tk == "QQQ" else "2020-06-01"
        d = yf.download(tk, start=start, end=DATA_END, interval="1d", progress=False, auto_adjust=False)
        if d is None or d.empty:
            raise RuntimeError("Yahoo n'a rien renvoye pour %s (limite de debit ?)" % tk)
        out[tk] = _flat(d)
    with open(CACHE, "wb") as f:
        pickle.dump(out, f)
    return out


def rsi_wilder(close: pd.Series, n: int) -> pd.Series:
    delta = close.diff()
    gain = delta.clip(lower=0.0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    loss = (-delta.clip(upper=0.0)).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    return 100 - 100 / (1 + gain / loss)


def features(df: pd.DataFrame, vix: pd.Series) -> pd.DataFrame:
    f = pd.DataFrame(index=df.index)
    c = df["Close"]
    f["low20"] = df["Low"].rolling(20).min().shift(1)
    f["vavg20"] = df["Volume"].rolling(20).mean().shift(1)
    f["rsi14"] = BS.add_indicators(df)["RSI_14"]
    f["trend_prev"] = BS.daily_trend_score(df).shift(1)
    f["rsi2"] = rsi_wilder(c, 2)
    f["sma5"] = c.rolling(5).mean()
    f["vix"] = vix.reindex(df.index).ffill()
    f["s1"] = ((c < f["low20"] * (1 - 0.0015)) & (df["Volume"] >= 1.15 * f["vavg20"])
               & (c < df["Open"]) & (f["trend_prev"] <= -1) & (f["rsi14"] <= 60))
    f["vratio"] = df["Volume"] / f["vavg20"]
    f["ready"] = f["trend_prev"].notna() & f["low20"].notna() & f["rsi2"].notna()
    return f


def fees(qty: float) -> float:
    return 2 * max(FEE_MIN, FEE_PS * qty)


def run_trade(df: pd.DataFrame, sma5: np.ndarray, e: int, kind: str, borrow: float) -> dict | None:
    """Un trade entre a l'ouverture de la ligne e. kind: 'short' (S1) ou 'rebound' (S2)."""
    o, h, l, c = (df[k].values for k in ("Open", "High", "Low", "Close"))
    idx = df.index
    raw = o[e]
    qty = math.floor(LINE / raw)
    if qty < 1:
        return None
    side = -1 if kind == "short" else 1
    entry = raw * (1 - HS) if side < 0 else raw * (1 + HS)
    stop = entry * (1.10 if side < 0 else 0.90)
    tp = entry * 0.75 if side < 0 else None
    exit_px, reason, x = None, "", None
    for j in range(e, len(df)):
        if side < 0:
            if j > e and o[j] >= stop:
                exit_px, reason = o[j], "SL"
            elif j > e and o[j] <= tp:
                exit_px, reason = o[j], "TP"
            elif h[j] >= stop:
                exit_px, reason = stop, "SL"
            elif l[j] <= tp:
                exit_px, reason = tp, "TP"
            elif j - e >= 5 and c[j] < entry:
                exit_px, reason = c[j], "TIME"
        else:
            if j > e and o[j] <= stop:
                exit_px, reason = o[j], "SL"
            elif l[j] <= stop:
                exit_px, reason = stop, "SL"
            elif not np.isnan(sma5[j]) and c[j] > sma5[j]:
                exit_px, reason = c[j], "SMA5"
            elif j - e >= 5:
                exit_px, reason = c[j], "TIME"
        if exit_px is not None:
            x = j
            break
    if exit_px is None:   # encore ouvert en fin de donnees: valorise a la derniere cloture
        x, exit_px, reason = len(df) - 1, c[-1], "END"
    fill = exit_px * (1 + HS) if side < 0 else exit_px * (1 - HS)
    days = (idx[x] - idx[e]).days
    gross = qty * (entry - fill) if side < 0 else qty * (fill - entry)
    cost = fees(qty) + (borrow * entry * qty * days / 360.0 if side < 0 else 0.0)
    pnl = gross - cost
    return {"entry_date": idx[e], "exit_date": idx[x], "x": x, "pnl": pnl,
            "ret": pnl / (entry * qty), "reason": reason, "days": days, "sessions": x - e}


def candidates(data: dict, feats: dict, name: str) -> pd.DataFrame:
    """Signaux du jour D (ligne d) avec leur priorite, une ligne par (D, ticker)."""
    rows = []
    for tk in TICKERS:
        f = feats[tk]
        if name in ("S1a", "S1b"):
            m = f["s1"] & f["ready"]
            if name == "S1b":
                m &= f["vix"] >= VIX_MIN
            prio = f["vratio"]
        else:
            m = f["ready"] & (f["vix"] >= VIX_MIN) & (f["rsi2"] < 10)
            prio = -f["rsi2"]
        for d in np.where(m.values)[0]:
            if d + 1 < len(f):
                rows.append((f.index[d], tk, int(d), float(prio.iloc[d])))
    return pd.DataFrame(rows, columns=["D", "ticker", "d", "prio"]).sort_values(["D", "prio"], ascending=[True, False])


def simulate(data: dict, feats: dict, name: str, borrow: float) -> list:
    kind = "rebound" if name == "S2" else "short"
    sig = candidates(data, feats, name)
    start, end = pd.Timestamp(PERIODS["A"][0]), pd.Timestamp(PERIODS["B"][1])
    trades, free_from = [], pd.Timestamp("1900-01-01")
    for D, grp in sig.groupby("D", sort=True):
        if D < start or D > end or D < free_from:
            continue
        row = grp.iloc[0]   # deja trie par priorite decroissante
        tk = row["ticker"]
        df = data[tk]
        t = run_trade(df, feats[tk]["sma5"].values, int(row["d"]) + 1, kind, borrow)
        if t is None:
            continue
        t["ticker"] = tk
        trades.append(t)
        free_from = t["exit_date"]   # un signal a la cloture du jour de sortie est accepte
    return trades


def pool(data: dict, feats: dict, name: str, borrow: float) -> pd.DataFrame:
    """Toutes les entrees possibles du meme sens et de la meme condition de VIX."""
    kind = "rebound" if name == "S2" else "short"
    start, end = pd.Timestamp(PERIODS["A"][0]), pd.Timestamp(PERIODS["B"][1])
    rows = []
    for tk in TICKERS:
        f, df = feats[tk], data[tk]
        sma5 = f["sma5"].values
        ok = f["ready"] & (f.index >= start) & (f.index <= end)
        if name in ("S1b", "S2"):
            ok &= f["vix"] >= VIX_MIN
        for d in np.where(ok.values)[0]:
            if d + 1 >= len(df):
                continue
            t = run_trade(df, sma5, d + 1, kind, borrow)
            if t is not None:
                rows.append((t["entry_date"], t["ret"]))
    return pd.DataFrame(rows, columns=["entry_date", "ret"])


def in_period(dates: pd.Series, p: str) -> pd.Series:
    a, b = PERIODS[p]
    return (dates >= pd.Timestamp(a)) & (dates <= pd.Timestamp(b) + pd.Timedelta(days=1))


def rank(score: float, rets: np.ndarray, n: int, seed: int) -> float | None:
    if n == 0 or len(rets) < n:
        return None
    rng = np.random.default_rng(seed)
    sc = np.array([rets[rng.choice(len(rets), n, replace=False)].sum() for _ in range(N_RAND)])
    return 100.0 * float((sc < score).mean())


def max_dd(pnls: list) -> float:
    eq = np.cumsum([0.0] + list(pnls))
    return float((eq - np.maximum.accumulate(eq)).min())


def report(name: str, trades: list, pl: pd.DataFrame) -> dict:
    tr = pd.DataFrame(trades)
    out = {}
    print("\n=== %s ===" % name)
    for p in ("A", "B", "A+B"):
        sel = tr if p == "A+B" else tr[in_period(tr["entry_date"], p)]
        pp = pl if p == "A+B" else pl[in_period(pl["entry_date"], p)]
        n = len(sel)
        if n == 0:
            print("  %-3s  0 trade" % p)
            out[p] = {"n": 0, "pnl": 0.0, "rank": None}
            continue
        score = float(sel["ret"].sum())
        rk = rank(score, pp["ret"].values, n, seed=20261113 + n)
        reasons = sel["reason"].value_counts().to_dict()
        print("  %-3s %3d trades | net %+8.1f $ | gagnants %3.0f%% | score %+7.1f%% | rang vs hasard %s "
              "| hasard: moyenne %+.2f%%/trade sur %d entrees | pire %+.1f%% | DD %+.0f $ | duree med. %d j | %s"
              % (p, n, sel["pnl"].sum(), 100 * (sel["pnl"] > 0).mean(), 100 * score,
                 "%5.1f%%" % rk if rk is not None else "  n/a", 100 * pp["ret"].mean(), len(pp),
                 100 * sel["ret"].min(), max_dd(sel["pnl"]), int(sel["days"].median()), reasons))
        out[p] = {"n": n, "pnl": float(sel["pnl"].sum()), "rank": rk}
    return out


def verdict(name: str, r: dict, pnl_30: float | None) -> str:
    ok = (r["A"]["n"] > 0 and r["B"]["n"] > 0 and r["A"]["pnl"] > 0 and r["B"]["pnl"] > 0
          and (r["A"]["rank"] or 0) >= 80 and (r["B"]["rank"] or 0) >= 80 and (r["A+B"]["rank"] or 0) >= 90)
    if pnl_30 is not None:
        ok = ok and pnl_30 > 0
    return "%s: %s" % (name, "RETENU" if ok else "REJETE")


def qqq_reference(q: pd.DataFrame) -> None:
    c, o = q["Close"], q["Open"]
    below = (c < c.rolling(200).mean()).values
    idx = q.index
    trades, pos = [], None
    for i in range(200, len(q) - 1):
        if pos is None and below[i]:
            pos = i + 1
        elif pos is not None and not below[i]:
            e, x = pos, i + 1
            entry, cover = o.iloc[e] * (1 - HS), o.iloc[x] * (1 + HS)
            qty = math.floor(LINE / o.iloc[e])
            days = (idx[x] - idx[e]).days
            pnl = qty * (entry - cover) - fees(qty) - 0.005 * entry * qty * days / 360
            trades.append((idx[e], pnl, days))
            pos = None
    if pos is not None:
        e = pos
        entry, cover = o.iloc[e] * (1 - HS), c.iloc[-1] * (1 + HS)
        qty = math.floor(LINE / o.iloc[e])
        trades.append((idx[e], qty * (entry - cover) - fees(qty), (idx[-1] - idx[e]).days))
    t = pd.DataFrame(trades, columns=["entry_date", "pnl", "days"])
    print("\n=== Reference: short QQQ sous sa moyenne 200 jours (1 ligne x 1000 $) ===")
    spans = {"2000-2021": ("2000-01-01", "2021-12-31"), "A": PERIODS["A"], "B": PERIODS["B"]}
    for k, (a, b) in spans.items():
        s = t[(t["entry_date"] >= pd.Timestamp(a)) & (t["entry_date"] <= pd.Timestamp(b))]
        if len(s) == 0:
            print("  %-9s 0 trade" % k)
            continue
        print("  %-9s %3d trades | net %+8.1f $ | gagnants %3.0f%% | duree med. %d j | pire %+.0f $ | meilleur %+.0f $"
              % (k, len(s), s["pnl"].sum(), 100 * (s["pnl"] > 0).mean(), int(s["days"].median()),
                 s["pnl"].min(), s["pnl"].max()))


def main() -> None:
    data = load()
    vix = data["^VIX"]["Close"]
    for tk in TICKERS:
        print("%-5s %s -> %s (%d seances)" % (tk, data[tk].index[0].date(), data[tk].index[-1].date(), len(data[tk])))
    feats = {tk: features(data[tk], vix) for tk in TICKERS}
    jours_vix = feats["SMCI"]
    a, b = pd.Timestamp(PERIODS["A"][0]), pd.Timestamp(PERIODS["B"][1])
    jv = jours_vix[(jours_vix.index >= a) & (jours_vix.index <= b)]
    print("Seances avec VIX >= 22: %d sur %d (%.0f %%)" % ((jv["vix"] >= VIX_MIN).sum(), len(jv),
                                                           100 * (jv["vix"] >= VIX_MIN).mean()))
    verdicts = []
    for name in ("S1a", "S1b"):
        res = {}
        for borrow in (0.10, 0.0, 0.30):
            tr = simulate(data, feats, name, borrow)
            if borrow == 0.10:
                pl = pool(data, feats, name, borrow)
                res = report("%s, emprunt 10 %%/an" % name, tr, pl)
            else:
                print("  sensibilite emprunt %2.0f %%/an: A+B net %+8.1f $ (%d trades)"
                      % (100 * borrow, sum(t["pnl"] for t in tr), len(tr)))
                if borrow == 0.30:
                    pnl30 = sum(t["pnl"] for t in tr)
        verdicts.append(verdict(name, res, pnl30))
    tr = simulate(data, feats, "S2", 0.0)
    res = report("S2 rebond quand le VIX est haut", tr, pool(data, feats, "S2", 0.0))
    verdicts.append(verdict("S2", res, None))
    qqq_reference(data["QQQ"])
    print("\nVERDICT (critere fige):")
    for v in verdicts:
        print("  " + v)


if __name__ == "__main__":
    main()
