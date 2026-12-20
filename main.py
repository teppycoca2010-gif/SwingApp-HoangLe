import streamlit as st
import ccxt
import pandas as pd
import numpy as np
import plotly.graph_objects as go

st.set_page_config(page_title="SMC Swing Pro", layout="wide")
st.title("SMC Swing Pro: Confluence & OB/FVG Entry")

COIN_LIST = [
    "BTC/USDT:USDT", "ETH/USDT:USDT", "SOL/USDT:USDT", "BNB/USDT:USDT", "XRP/USDT:USDT",
    "DOGE/USDT:USDT", "SUI/USDT:USDT", "ADA/USDT:USDT", "AVAX/USDT:USDT", "LINK/USDT:USDT",
    "TON/USDT:USDT", "DOT/USDT:USDT", "TRX/USDT:USDT", "NEAR/USDT:USDT", "APT/USDT:USDT",
    "ARB/USDT:USDT", "OP/USDT:USDT", "INJ/USDT:USDT", "TIA/USDT:USDT", "SEI/USDT:USDT",
    "RENDER/USDT:USDT", "FET/USDT:USDT", "PEPE/USDT:USDT", "WIF/USDT:USDT", "ORDI/USDT:USDT"
]

c1, c2, c3, c4 = st.columns([2, 2, 1.5, 1.5])
selected_coin = c1.selectbox("Chon cap Futures:", COIN_LIST)
custom_coin = c2.text_input("Hoac nhap ma (VD: UNI):", "")
timeframe = c3.selectbox("Khung:", ["1h", "4h", "1d"], index=1)
if c4.button("Lam moi"):
    st.cache_data.clear()

raw = custom_coin.strip().upper()
symbol = (f"{raw}/USDT:USDT" if "/" not in raw else (f"{raw}:USDT" if ":" not in raw else raw)) if raw else selected_coin

with st.expander("Tuy chinh bo loc SMC & Quan ly von"):
    s1, s2, s3, s4 = st.columns(4)
    swing_len = s1.slider("Swing Length (CHoCH/MSB)", 5, 25, 10)
    fib_look = s2.slider("Fibo Lookback", 30, 120, 60)
    min_score = s3.slider("Diem hop luu toi thieu", 3, 5, 4)
    rr_ratio = s4.slider("Ty le Risk:Reward (TP)", 1.5, 5.0, 2.5, 0.5)

@st.cache_data(ttl=60)
def load_data(sym, tf):
    ex = ccxt.okx({"enableRateLimit": True})
    ohlcv = ex.fetch_ohlcv(sym, timeframe=tf, limit=300)
    df = pd.DataFrame(ohlcv, columns=["timestamp", "open", "high", "low", "close", "volume"])
    df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")
    df["ema20"] = df["close"].ewm(span=20, adjust=False).mean()
    df["ema50"] = df["close"].ewm(span=50, adjust=False).mean()
    df["ema200"] = df["close"].ewm(span=200, adjust=False).mean()
    tr = pd.concat([df["high"] - df["low"], np.abs(df["high"] - df["close"].shift()), np.abs(df["low"] - df["close"].shift())], axis=1).max(axis=1)
    df["atr"] = tr.rolling(14).mean()
    return df.iloc[-150:].reset_index(drop=True)

def fmt(p):
    return f"{p:.2f}" if p >= 100 else (f"{p:.4f}" if p >= 1 else f"{p:.6f}")

df = load_data(symbol, timeframe)
fig = go.Figure()
fig.add_trace(go.Candlestick(x=df["timestamp"], open=df["open"], high=df["high"], low=df["low"], close=df["close"], name="Nen"))
fig.add_trace(go.Scatter(x=df["timestamp"], y=df["ema20"], line=dict(color="yellow", width=1), name="EMA 20"))
fig.add_trace(go.Scatter(x=df["timestamp"], y=df["ema50"], line=dict(color="orange", width=1), name="EMA 50"))
fig.add_trace(go.Scatter(x=df["timestamp"], y=df["ema200"], line=dict(color="white", width=2), name="EMA 200"))

trend, struct_txt = 0, "Chua xac nhan"
last_high, last_low, last_h_idx, last_l_idx = np.nan, np.nan, 0, 0
bull_zones, bear_zones = [], []

for i in range(swing_len, len(df)):
    idx = i - swing_len
    if idx + swing_len < len(df):
        if df["high"].iloc[idx] == df["high"].iloc[idx - swing_len : idx + swing_len + 1].max():
            last_high, last_h_idx = df["high"].iloc[idx], idx
        if df["low"].iloc[idx] == df["low"].iloc[idx - swing_len : idx + swing_len + 1].min():
            last_low, last_l_idx = df["low"].iloc[idx], idx

    if not np.isnan(last_high) and df["close"].iloc[i] > last_high:
        lbl = "CHoCH" if trend == -1 else "MSB"
        struct_txt, trend = lbl + " Tang", 1
        fig.add_shape(type="line", x0=df["timestamp"].iloc[last_h_idx], y0=last_high, x1=df["timestamp"].iloc[i], y1=last_high, line=dict(color="lime", width=2))
        fig.add_annotation(x=df["timestamp"].iloc[i], y=last_high, text=lbl, showarrow=False, yshift=10, font=dict(color="lime"))
        for j in range(1, 10):
            if i - j >= 0 and df["close"].iloc[i-j] < df["open"].iloc[i-j]:
                zl, zh = df["low"].iloc[i-j], df["high"].iloc[i-j]
                bull_zones.append(("OB", zl, zh))
                fig.add_shape(type="rect", x0=df["timestamp"].iloc[i-j], y0=zl, x1=df["timestamp"].iloc[min(i+18, len(df)-1)], y1=zh, fillcolor="rgba(0,188,212,0.22)", line=dict(color="cyan", width=1))
                break
        last_high = np.nan

    if not np.isnan(last_low) and df["close"].iloc[i] < last_low:
        lbl = "CHoCH" if trend == 1 else "MSB"
        struct_txt, trend = lbl + " Giam", -1
        fig.add_shape(type="line", x0=df["timestamp"].iloc[last_l_idx], y0=last_low, x1=df["timestamp"].iloc[i], y1=last_low, line=dict(color="red", width=2))
        fig.add_annotation(x=df["timestamp"].iloc[i], y=last_low, text=lbl, showarrow=False, yshift=-10, font=dict(color="red"))
        for j in range(1, 10):
            if i - j >= 0 and df["close"].iloc[i-j] > df["open"].iloc[i-j]:
                zl, zh = df["low"].iloc[i-j], df["high"].iloc[i-j]
                bear_zones.append(("OB", zl, zh))
                fig.add_shape(type="rect", x0=df["timestamp"].iloc[i-j], y0=zl, x1=df["timestamp"].iloc[min(i+18, len(df)-1)], y1=zh, fillcolor="rgba(255,82,82,0.22)", line=dict(color="red", width=1))
                break
        last_low = np.nan

    if i >= 2:
        atr_v = df["atr"].iloc[i]
        if df["low"].iloc[i] > df["high"].iloc[i-2] and (df["low"].iloc[i] - df["high"].iloc[i-2]) > atr_v * 0.35:
            zl, zh = df["high"].iloc[i-2], df["low"].iloc[i]
            bull_zones.append(("FVG", zl, zh))
            fig.add_shape(type="rect", x0=df["timestamp"].iloc[i-2], y0=zl, x1=df["timestamp"].iloc[min(i+12, len(df)-1)], y1=zh, fillcolor="rgba(76,175,80,0.18)", line=dict(width=0))
        elif df["high"].iloc[i] < df["low"].iloc[i-2] and (df["low"].iloc[i-2] - df["high"].iloc[i]) > atr_v * 0.35:
            zl, zh = df["high"].iloc[i], df["low"].iloc[i-2]
            bear_zones.append(("FVG", zl, zh))
            fig.add_shape(type="rect", x0=df["timestamp"].iloc[i-2], y0=zl, x1=df["timestamp"].iloc[min(i+12, len(df)-1)], y1=zh, fillcolor="rgba(244,67,54,0.18)", line=dict(width=0))

f_high, f_low = df["high"].iloc[-fib_look:].max(), df["low"].iloc[-fib_look:].min()
f_500 = f_high - (f_high - f_low) * 0.5 if trend >= 0 else f_low + (f_high - f_low) * 0.5
f_618 = f_high - (f_high - f_low) * 0.618 if trend >= 0 else f_low + (f_high - f_low) * 0.618
fib_l, fib_h = min(f_500, f_618), max(f_500, f_618)
fig.add_shape(type="rect", x0=df["timestamp"].iloc[-fib_look], y0=fib_l, x1=df["timestamp"].iloc[-1], y1=fib_h, fillcolor="rgba(33,150,243,0.12)", line=dict(color="blue", dash="dot"))

c_now, c_prev = df.iloc[-2], df.iloc[-3]
price, atr_now = df["close"].iloc[-1], df["atr"].iloc[-1]

# Loc vung OB/FVG chua bi pha vo (Con hieu luc)
valid_bull = [z for z in bull_zones if z[1] < price]
valid_bear = [z for z in bear_zones if z[2] > price]

# Kiem tra cac dieu kien hop luu (Tong 5 diem)
in_fib = fib_l <= c_now["close"] <= fib_h or fib_l <= price <= fib_h
in_bull_zone = any(z[1] <= price <= z[2] * 1.005 for z in valid_bull[-3:])
in_bear_zone = any(z[1] * 0.995 <= price <= z[2] for z in valid_bear[-3:])

body = abs(c_now["close"] - c_now["open"])
bull_pa = ((min(c_now["close"], c_now["open"]) - c_now["low"]) > body * 1.8 and c_now["close"] > c_now["open"]) or (c_now["close"] > c_now["open"] and c_prev["close"] < c_prev["open"] and c_now["close"] > c_prev["open"])
bear_pa = ((c_now["high"] - max(c_now["close"], c_now["open"])) > body * 1.8 and c_now["close"] < c_now["open"]) or (c_now["close"] < c_now["open"] and c_prev["close"] > c_prev["open"] and c_now["close"] < c_prev["open"])

l_sc = (1 if (c_now["close"] > c_now["ema200"] and c_now["ema20"] > c_now["ema50"]) else 0) + (1 if trend == 1 else 0) + (1 if in_fib else 0) + (1 if (len(valid_bull) > 0) else 0) + (1 if (bull_pa or in_bull_zone) else 0)
s_sc = (1 if (c_now["close"] < c_now["ema200"] and c_now["ema20"] < c_now["ema50"]) else 0) + (1 if trend == -1 else 0) + (1 if in_fib else 0) + (1 if (len(valid_bear) > 0) else 0) + (1 if (bear_pa or in_bear_zone) else 0)

t0, t1 = df["timestamp"].iloc[-8], df["timestamp"].iloc[-1]
entry_txt, sl_txt, tp_txt = "Cho hoi ve OB/FVG", "-", "-"

if trend == 1 and l_sc >= min_score and len(valid_bull) > 0:
    z_type, e_l, e_h = valid_bull[-1]
    e_mid = (e_l + e_h) / 2
    sl = e_l - atr_now * 0.5
    tp = e_mid + (e_mid - sl) * rr_ratio
    dec = f"MUA / LONG ({l_sc}/5) tai {z_type}"
    entry_txt, sl_txt, tp_txt = f"{fmt(e_l)} - {fmt(e_h)} ({z_type})", fmt(sl), fmt(tp)
    fig.add_shape(type="rect", x0=t0, y0=e_l, x1=t1, y1=e_h, fillcolor="rgba(255,235,59,0.4)", line=dict(color="yellow", width=1.5))
    fig.add_shape(type="rect", x0=t0, y0=e_mid, x1=t1, y1=tp, fillcolor="rgba(0,230,118,0.2)", line=dict(color="lime", width=1))
    fig.add_shape(type="rect", x0=t0, y0=sl, x1=t1, y1=e_mid, fillcolor="rgba(255,82,82,0.2)", line=dict(color="red", width=1))
    fig.add_annotation(x=t1, y=e_mid, text=f"BUY {z_type}: {fmt(e_l)}-{fmt(e_h)}", showarrow=True, ax=45, ay=0, bgcolor="yellow", font=dict(color="black", size=11))
    fig.add_annotation(x=t1, y=tp, text=f"TP: {fmt(tp)}", showarrow=False, xshift=35, font=dict(color="lime", size=11))
    fig.add_annotation(x=t1, y=sl, text=f"SL: {fmt(sl)}", showarrow=False, xshift=35, font=dict(color="red", size=11))

elif trend == -1 and s_sc >= min_score and len(valid_bear) > 0:
    z_type, e_l, e_h = valid_bear[-1]
    e_mid = (e_l + e_h) / 2
    sl = e_h + atr_now * 0.5
    tp = e_mid - (sl - e_mid) * rr_ratio
    dec = f"BAN / SHORT ({s_sc}/5) tai {z_type}"
    entry_txt, sl_txt, tp_txt = f"{fmt(e_l)} - {fmt(e_h)} ({z_type})", fmt(sl), fmt(tp)
    fig.add_shape(type="rect", x0=t0, y0=e_l, x1=t1, y1=e_h, fillcolor="rgba(255,235,59,0.4)", line=dict(color="yellow", width=1.5))
    fig.add_shape(type="rect", x0=t0, y0=tp, x1=t1, y1=e_mid, fillcolor="rgba(0,230,118,0.2)", line=dict(color="lime", width=1))
