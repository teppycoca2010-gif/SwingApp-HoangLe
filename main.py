import streamlit as st
import ccxt
import pandas as pd
import numpy as np
import plotly.graph_objects as go

st.set_page_config(page_title="SMC Swing Pro", layout="wide")
st.title("SMC Swing Pro: Confluence & OB/FVG Entry")

COINS = ("BTC/USDT:USDT", "ETH/USDT:USDT", "SOL/USDT:USDT", "BNB/USDT:USDT", "XRP/USDT:USDT", "DOGE/USDT:USDT", "SUI/USDT:USDT", "ADA/USDT:USDT", "AVAX/USDT:USDT", "LINK/USDT:USDT", "TON/USDT:USDT", "DOT/USDT:USDT", "TRX/USDT:USDT", "NEAR/USDT:USDT", "APT/USDT:USDT", "ARB/USDT:USDT", "OP/USDT:USDT", "INJ/USDT:USDT", "TIA/USDT:USDT", "SEI/USDT:USDT", "RENDER/USDT:USDT", "FET/USDT:USDT", "PEPE/USDT:USDT", "WIF/USDT:USDT", "ORDI/USDT:USDT")

c1, c2, c3, c4 = st.columns((2, 2, 1.5, 1.5))
sel = c1.selectbox("Chon cap Futures:", COINS)
cus = c2.text_input("Hoac nhap ma (VD: UNI):", "")
tf = c3.selectbox("Khung:", ("1h", "4h", "1d"), index=1)
if c4.button("Lam moi"):
    st.cache_data.clear()

raw = cus.strip().upper()
sym = (f"{raw}/USDT:USDT" if "/" not in raw else (f"{raw}:USDT" if ":" not in raw else raw)) if raw else sel

with st.expander("Tuy chinh bo loc SMC & Quan ly von"):
    s1, s2, s3, s4 = st.columns(4)
    sw_len = s1.slider("Swing Length", 5, 25, 10)
    fb_len = s2.slider("Fibo Lookback", 30, 120, 60)
    min_sc = s3.slider("Diem hop luu toi thieu", 3, 5, 4)
    rr = s4.slider("Ty le Risk:Reward", 1.5, 5.0, 2.5, 0.5)

@st.cache_data(ttl=60)
def get_df(s, t):
    ohlcv = ccxt.okx({"enableRateLimit": True}).fetch_ohlcv(s, timeframe=t, limit=300)
    df = pd.DataFrame(ohlcv, columns=("ts", "open", "high", "low", "close", "vol"))
    df["ts"] = pd.to_datetime(df["ts"], unit="ms")
    for p in (20, 50, 200):
        df[f"ema{p}"] = df["close"].ewm(span=p, adjust=False).mean()
    tr = pd.concat((df["high"] - df["low"], (df["high"] - df["close"].shift()).abs(), (df["low"] - df["close"].shift()).abs()), axis=1).max(axis=1)
    df["atr"] = tr.rolling(14).mean()
    return df.iloc[-150:].reset_index(drop=True)

def fmt(p):
    return f"{p:.2f}" if p >= 100 else (f"{p:.4f}" if p >= 1 else f"{p:.6f}")

df = get_df(sym, tf)
fig = go.Figure((
    go.Candlestick(x=df["ts"], open=df["open"], high=df["high"], low=df["low"], close=df["close"], name="Nen"),
    go.Scatter(x=df["ts"], y=df["ema20"], line=dict(color="yellow", width=1), name="EMA20"),
    go.Scatter(x=df["ts"], y=df["ema50"], line=dict(color="orange", width=1), name="EMA50"),
    go.Scatter(x=df["ts"], y=df["ema200"], line=dict(color="white", width=2), name="EMA200")
))

trend, st_txt, l_hi, l_lo, hi_i, lo_i = 0, "Chua xac nhan", np.nan, np.nan, 0, 0
b_zones, s_zones = list(), list()

for i in range(sw_len, len(df)):
    idx = i - sw_len
    if idx + sw_len < len(df):
        if df["high"].iloc[idx] == df["high"].iloc[idx - sw_len : idx + sw_len + 1].max():
            l_hi, hi_i = df["high"].iloc[idx], idx
        if df["low"].iloc[idx] == df["low"].iloc[idx - sw_len : idx + sw_len + 1].min():
            l_lo, lo_i = df["low"].iloc[idx], idx
    if not np.isnan(l_hi) and df["close"].iloc[i] > l_hi:
        lbl = "CHoCH" if trend == -1 else "MSB"
        st_txt, trend = lbl + " Tang", 1
        fig.add_shape(type="line", x0=df["ts"].iloc[hi_i], y0=l_hi, x1=df["ts"].iloc[i], y1=l_hi, line=dict(color="lime", width=2))
        fig.add_annotation(x=df["ts"].iloc[i], y=l_hi, text=lbl, showarrow=False, yshift=10, font=dict(color="lime"))
        for j in range(1, 10):
            if i - j >= 0 and df["close"].iloc[i-j] < df["open"].iloc[i-j]:
                zl, zh = df["low"].iloc[i-j], df["high"].iloc[i-j]
                b_zones.append(("OB", zl, zh))
                fig.add_shape(type="rect", x0=df["ts"].iloc[i-j], y0=zl, x1=df["ts"].iloc[min(i+18, len(df)-1)], y1=zh, fillcolor="rgba(0,188,212,0.22)", line=dict(color="cyan", width=1))
                break
        l_hi = np.nan
    if not np.isnan(l_lo) and df["close"].iloc[i] < l_lo:
        lbl = "CHoCH" if trend == 1 else "MSB"
        st_txt, trend = lbl + " Giam", -1
        fig.add_shape(type="line", x0=df["ts"].iloc[lo_i], y0=l_lo, x1=df["ts"].iloc[i], y1=l_lo, line=dict(color="red", width=2))
        fig.add_annotation(x=df["ts"].iloc[i], y=l_lo, text=lbl, showarrow=False, yshift=-10, font=dict(color="red"))
        for j in range(1, 10):
            if i - j >= 0 and df["close"].iloc[i-j] > df["open"].iloc[i-j]:
                zl, zh = df["low"].iloc[i-j], df["high"].iloc[i-j]
                s_zones.append(("OB", zl, zh))
                fig.add_shape(type="rect", x0=df["ts"].iloc[i-j], y0=zl, x1=df["ts"].iloc[min(i+18, len(df)-1)], y1=zh, fillcolor="rgba(255,82,82,0.22)", line=dict(color="red", width=1))
                break
        l_lo = np.nan
    if i >= 2:
        av = df["atr"].iloc[i]
        if df["low"].iloc[i] > df["high"].iloc[i-2] and (df["low"].iloc[i] - df["high"].iloc[i-2]) > av * 0.35:
            b_zones.append(("FVG", df["high"].iloc[i-2], df["low"].iloc[i]))
            fig.add_shape(type="rect", x0=df["ts"].iloc[i-2], y0=df["high"].iloc[i-2], x1=df["ts"].iloc[min(i+12, len(df)-1)], y1=df["low"].iloc[i], fillcolor="rgba(76,175,80,0.18)", line=dict(width=0))
        elif df["high"].iloc[i] < df["low"].iloc[i-2] and (df["low"].iloc[i-2] - df["high"].iloc[i]) > av * 0.35:
            s_zones.append(("FVG", df["high"].iloc[i], df["low"].iloc[i-2]))
            fig.add_shape(type="rect", x0=df["ts"].iloc[i-2], y0=df["high"].iloc[i], x1=df["ts"].iloc[min(i+12, len(df)-1)], y1=df["low"].iloc[i-2], fillcolor="rgba(244,67,54,0.18)", line=dict(width=0))

fh, fl = df["high"].iloc[-fb_len:].max(), df["low"].iloc[-fb_len:].min()
f5 = fh - (fh - fl) * 0.5 if trend >= 0 else fl + (fh - fl) * 0.5
f6 = fh - (fh - fl) * 0.618 if trend >= 0 else fl + (fh - fl) * 0.618
fb_l, fb_h = min(f5, f6), max(f5, f6)
fig.add_shape(type="rect", x0=df["ts"].iloc[-fb_len], y0=fb_l, x1=df["ts"].iloc[-1], y1=fb_h, fillcolor="rgba(33,150,243,0.12)", line=dict(color="blue", dash="dot"))

cn, cp, pr, an = df.iloc[-2], df.iloc[-3], df["close"].iloc[-1], df["atr"].iloc[-1]
vb = tuple(z for z in b_zones if z[1] < pr)
vs = tuple(z for z in s_zones if z[2] > pr)
in_fb = fb_l <= cn["close"] <= fb_h or fb_l <= pr <= fb_h
bd = abs(cn["close"] - cn["open"])
b_pa = ((min(cn["close"], cn["open"]) - cn["low"]) > bd * 1.8 and cn["close"] > cn["open"]) or (cn["close"] > cn["open"] and cp["close"] < cp["open"] and cn["close"] > cp["open"])
s_pa = ((cn["high"] - max(cn["close"], cn["open"])) > bd * 1.8 and cn["close"] < cn["open"]) or (cn["close"] < cn["open"] and cp["close"] > cp["open"] and cn["close"] < cp["open"])

l_sc = (1 if cn["close"] > cn["ema200"] and cn["ema20"] > cn["ema50"] else 0) + (1 if trend == 1 else 0) + (1 if in_fb else 0) + (1 if vb else 0) + (1 if b_pa or any(z[1] <= pr <= z[2]*1.005 for z in vb[-3:]) else 0)
s_sc = (1 if cn["close"] < cn["ema200"] and cn["ema20"] < cn["ema50"] else 0) + (1 if trend == -1 else 0) + (1 if in_fb else 0) + (1 if vs else 0) + (1 if s_pa or any(z[1]*0.995 <= pr <= z[2] for z in vs[-3:]) else 0)

t0, t1 = df["ts"].iloc[-8], df["ts"].iloc[-1]
dec, e_txt, sl_txt, tp_txt = f"DUNG NGOAI (L:{l_sc}/5 | S:{s_sc}/5)", "Cho hoi ve OB/FVG", "-", "-"
setup = None
if trend == 1 and l_sc >= min_sc and vb:
    zt, el, eh = vb[-1]
    em = (el + eh) / 2
    sl = el - an * 0.5
    tp = em + (em - sl) * rr
    setup = ("MUA", zt, el, eh, em, sl, tp, l_sc)
elif trend == -1 and s_sc >= min_sc and vs:
    zt, el, eh = vs[-1]
    em = (el + eh) / 2
    sl = eh + an * 0.5
    tp = em - (sl - em) * rr
    setup = ("BAN", zt, el, eh, em, sl, tp, s_sc)

if setup:
    side, zt, el, eh, em, sl, tp, sc = setup
    dec, e_txt, sl_txt, tp_txt = f"{side} ({sc}/5) tai {zt}", f"{fmt(el)} - {fmt(eh)} ({zt})", fmt(sl), fmt(tp)
    fig.add_shape(type="rect", x0=t0, y0=el, x1=t1, y1=eh, fillcolor="rgba(255,235,59,0.4)", line=dict(color="yellow", width=1.5))
    fig.add_shape(type="rect", x0=t0, y0=min(em, tp), x1=t1, y1=max(em, tp), fillcolor="rgba(0,230,118,0.2)", line=dict(color="lime", width=1))
    fig.add_shape(type="rect", x0=t0, y0=min(em, sl), x1=t1, y1=max(em, sl), fillcolor="rgba(255,82,82,0.2)", line=dict(color="red", width=1))
    fig.add_annotation(x=t1, y=em, text=f"{side} {zt}: {fmt(el)}-{fmt(eh)}", showarrow=True, ax=45, ay=0, bgcolor="yellow", font=dict(color="black", size=11))
    fig.add_annotation(x=t1, y=tp, text=f"TP: {fmt(tp)}", showarrow=False, xshift=35, font=dict(color="lime", size=11))
    fig.add_annotation(x=t1, y=sl, text=f"SL: {fmt(sl)}", showarrow=False, xshift=35, font=dict(color="red", size=11))

st.markdown(f"### {sym} ({tf}) — **{dec}** | Cau truc: **{st_txt}**")
m1, m2, m3, m4 = st.columns(4)
m1.metric("Gia hien tai", fmt(pr))
m2.metric("Vung vao lenh (OB/FVG)", e_txt)
m3.metric("Stop Loss", sl_txt)
m4.metric("Take Profit", tp_txt)

fig.update_layout(template="plotly_dark", xaxis_rangeslider_visible=False, height=620, margin=dict(l=10, r=100, t=20, b=10))
st.plotly_chart(fig, use_container_width=True)
