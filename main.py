import streamlit as st
import ccxt
import pandas as pd
import numpy as np
import plotly.graph_objects as go

st.set_page_config(page_title="SMC Swing App", layout="wide")
st.title("SMC Swing Decision & Chart Tool")

# Danh sách 25 cặp Futures thanh khoản cao
COIN_LIST = [
    "BTC/USDT:USDT", "ETH/USDT:USDT", "SOL/USDT:USDT", "BNB/USDT:USDT", "XRP/USDT:USDT",
    "DOGE/USDT:USDT", "SUI/USDT:USDT", "ADA/USDT:USDT", "AVAX/USDT:USDT", "LINK/USDT:USDT",
    "TON/USDT:USDT", "DOT/USDT:USDT", "TRX/USDT:USDT", "NEAR/USDT:USDT", "APT/USDT:USDT",
    "ARB/USDT:USDT", "OP/USDT:USDT", "INJ/USDT:USDT", "TIA/USDT:USDT", "SEI/USDT:USDT",
    "RENDER/USDT:USDT", "FET/USDT:USDT", "PEPE/USDT:USDT", "WIF/USDT:USDT", "ORDI/USDT:USDT"
]

c1, c2, c3, c4 = st.columns([2, 2, 1.5, 1.5])
selected_coin = c1.selectbox("Chon cap Futures:", COIN_LIST)
custom_coin = c2.text_input("Hoac nhap ma bat ky (VD: UNI):", "")
timeframe = c3.selectbox("Khung:", ["1h", "4h", "1d"], index=1)

c4.write("")
c4.write("")
if c4.button("Lam moi", use_container_width=True):
    st.cache_data.clear()

# Tự động chuẩn hóa mã nếu người dùng nhập tay (VD: gõ "UNI" tự đổi thành "UNI/USDT:USDT")
if custom_coin.strip():
    raw = custom_coin.strip().upper()
    if "/" not in raw:
        symbol = f"{raw}/USDT:USDT"
    elif ":" not in raw:
        symbol = f"{raw}:USDT"
    else:
        symbol = raw
else:
    symbol = selected_coin

with st.expander("Tuy chinh thong so SMC & ATR"):
    s1, s2, s3, s4 = st.columns(4)
    swing_len = s1.slider("Swing Length", 5, 25, 12)
    fib_look = s2.slider("Fibo Lookback", 30, 120, 60)
    sl_mult = s3.slider("ATR SL", 1.0, 4.0, 2.0, 0.1)
    tp_mult = s4.slider("ATR TP", 2.0, 8.0, 4.5, 0.1)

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

try:
    df = load_data(symbol, timeframe)
    fig = go.Figure()
    fig.add_trace(go.Candlestick(x=df["timestamp"], open=df["open"], high=df["high"], low=df["low"], close=df["close"], name="Nen"))
    fig.add_trace(go.Scatter(x=df["timestamp"], y=df["ema20"], line=dict(color="yellow", width=1), name="EMA 20"))
    fig.add_trace(go.Scatter(x=df["timestamp"], y=df["ema50"], line=dict(color="orange", width=1), name="EMA 50"))
    fig.add_trace(go.Scatter(x=df["timestamp"], y=df["ema200"], line=dict(color="white", width=2), name="EMA 200"))

    trend = 0
    last_high, last_low = np.nan, np.nan
    last_h_idx, last_l_idx = 0, 0
    struct_txt = "Dang do song"

    for i in range(swing_len, len(df)):
        idx = i - swing_len
        if idx + swing_len < len(df):
            if df["high"].iloc[idx] == df["high"].iloc[idx - swing_len : idx + swing_len + 1].max():
                last_high, last_h_idx = df["high"].iloc[idx], idx
            if df["low"].iloc[idx] == df["low"].iloc[idx - swing_len : idx + swing_len + 1].min():
                last_low, last_l_idx = df["low"].iloc[idx], idx

        if not np.isnan(last_high) and df["close"].iloc[i] > last_high:
            lbl = "CHoCH" if trend == -1 else "MSB"
            struct_txt = lbl + " Tang"
            fig.add_shape(type="line", x0=df["timestamp"].iloc[last_h_idx], y0=last_high, x1=df["timestamp"].iloc[i], y1=last_high, line=dict(color="lime", width=2))
            fig.add_annotation(x=df["timestamp"].iloc[i], y=last_high, text=lbl, showarrow=False, yshift=10, font=dict(color="lime"))
            trend = 1
            for j in range(1, 10):
                if i - j >= 0 and df["close"].iloc[i-j] < df["open"].iloc[i-j]:
                    fig.add_shape(type="rect", x0=df["timestamp"].iloc[i-j], y0=df["low"].iloc[i-j], x1=df["timestamp"].iloc[min(i+15, len(df)-1)], y1=df["high"].iloc[i-j], fillcolor="rgba(0,188,212,0.2)", line=dict(color="cyan", width=1))
                    break
            last_high = np.nan

        if not np.isnan(last_low) and df["close"].iloc[i] < last_low:
            lbl = "CHoCH" if trend == 1 else "MSB"
            struct_txt = lbl + " Giam"
            fig.add_shape(type="line", x0=df["timestamp"].iloc[last_l_idx], y0=last_low, x1=df["timestamp"].iloc[i], y1=last_low, line=dict(color="red", width=2))
            fig.add_annotation(x=df["timestamp"].iloc[i], y=last_low, text=lbl, showarrow=False, yshift=-10, font=dict(color="red"))
            trend = -1
            for j in range(1, 10):
                if i - j >= 0 and df["close"].iloc[i-j] > df["open"].iloc[i-j]:
                    fig.add_shape(type="rect", x0=df["timestamp"].iloc[i-j], y0=df["low"].iloc[i-j], x1=df["timestamp"].iloc[min(i+15, len(df)-1)], y1=df["high"].iloc[i-j], fillcolor="rgba(255,82,82,0.2)", line=dict(color="red", width=1))
                    break
            last_low = np.nan

        if i >= 2:
            atr_v = df["atr"].iloc[i]
            if df["low"].iloc[i] > df["high"].iloc[i-2] and (df["low"].iloc[i] - df["high"].iloc[i-2]) > atr_v * 0.3:
                fig.add_shape(type="rect", x0=df["timestamp"].iloc[i-2], y0=df["high"].iloc[i-2], x1=df["timestamp"].iloc[min(i+10, len(df)-1)], y1=df["low"].iloc[i], fillcolor="rgba(76,175,80,0.15)", line=dict(width=0))
            elif df["high"].iloc[i] < df["low"].iloc[i-2] and (df["low"].iloc[i-2] - df["high"].iloc[i]) > atr_v * 0.3:
                fig.add_shape(type="rect", x0=df["timestamp"].iloc[i-2], y0=df["high"].iloc[i], x1=df["timestamp"].iloc[min(i+10, len(df)-1)], y1=df["low"].iloc[i-2], fillcolor="rgba(244,67,54,0.15)", line=dict(width=0))

    f_high = df["high"].iloc[-fib_look:].max()
    f_low = df["low"].iloc[-fib_look:].min()
    f_500 = f_high - (f_high - f_low) * 0.5 if trend >= 0 else f_low + (f_high - f_low) * 0.5
    f_618 = f_high - (f_high - f_low) * 0.618 if trend >= 0 else f_low + (f_high - f_low) * 0.618
    fig.add_shape(type="rect", x0=df["timestamp"].iloc[-fib_look], y0=min(f_500, f_618), x1=df["timestamp"].iloc[-1], y1=max(f_500, f_618), fillcolor="rgba(33,150,243,0.15)", line=dict(color="blue", dash="dot"))

    c_now, c_prev = df.iloc[-2], df.iloc[-3]
    price, atr_now = df["close"].iloc[-1], df["atr"].iloc[-1]
    in_fib = min(f_500, f_618) <= c_now["close"] <= max(f_500, f_618)
    body = abs(c_now["close"] - c_now["open"])
    bull_pa = ((min(c_now["close"], c_now["open"]) - c_now["low"]) > body * 2 and c_now["close"] > c_now["open"]) or (c_now["close"] > c_now["open"] and c_prev["close"] < c_prev["open"] and c_now["close"] > c_prev["open"])
    bear_pa = ((c_now["high"] - max(c_now["close"], c_now["open"])) > body * 2 and c_now["close"] < c_now["open"]) or (c_now["close"] < c_now["open"] and c_prev["close"] > c_prev["open"] and c_now["close"] < c_prev["open"])

    l_sc = (1 if c_now["close"] > c_now["ema200"] else 0) + (2 if trend == 1 else 0) + (1 if in_fib else 0) + (1 if bull_pa else 0)
    s_sc = (1 if c_now["close"] < c_now["ema200"] else 0) + (2 if trend == -1 else 0) + (1 if in_fib else 0) + (1 if bear_pa else 0)

    t0, t1 = df["timestamp"].iloc[-6], df["timestamp"].iloc[-1]
    if trend >= 0:
        sl, tp = price - atr_now * sl_mult, price + atr_now * tp_mult
        dec = f"LONG ({l_sc}/5)"
    else:
        sl, tp = price + atr_now * sl_mult, price - atr_now * tp_mult
        dec = f"SHORT ({s_sc}/5)"

    fig.add_shape(type="rect", x0=t0, y0=min(price, tp), x1=t1, y1=max(price, tp), fillcolor="rgba(0,230,118,0.25)", line=dict(color="lime", width=1))
    fig.add_shape(type="rect", x0=t0, y0=min(price, sl), x1=t1, y1=max(price, sl), fillcolor="rgba(255,82,82,0.25)", line=dict(color="red", width=1))

    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Gia hien tai", f"{price:.4f}")
    m2.metric("Cau truc SMC", struct_txt)
    m3.metric("Quyet dinh", dec)
    m4.metric("Stop Loss", f"{sl:.4f}")
    m5.metric("Take Profit", f"{tp:.4f}")

    fig.update_layout(template="plotly_dark", xaxis_rangeslider_visible=False, height=600)
    st.plotly_chart(fig, use_container_width=True)
except Exception as e:
    st.error(f"Khong tim thay ma {symbol} hoac loi tai du lieu: {e}")
    import streamlit as st
import ccxt
import pandas as pd
import numpy as np
import plotly.graph_objects as go

st.set_page_config(page_title="SMC Swing App", layout="wide")
st.title("SMC Swing Decision & Chart Tool")

COIN_LIST = [
    "BTC/USDT:USDT", "ETH/USDT:USDT", "SOL/USDT:USDT", "BNB/USDT:USDT", "XRP/USDT:USDT",
    "DOGE/USDT:USDT", "SUI/USDT:USDT", "ADA/USDT:USDT", "AVAX/USDT:USDT", "LINK/USDT:USDT",
    "TON/USDT:USDT", "DOT/USDT:USDT", "TRX/USDT:USDT", "NEAR/USDT:USDT", "APT/USDT:USDT",
    "ARB/USDT:USDT", "OP/USDT:USDT", "INJ/USDT:USDT", "TIA/USDT:USDT", "SEI/USDT:USDT",
    "RENDER/USDT:USDT", "FET/USDT:USDT", "PEPE/USDT:USDT", "WIF/USDT:USDT", "ORDI/USDT:USDT"
]

c1, c2, c3, c4 = st.columns([2, 2, 1.5, 1.5])
selected_coin = c1.selectbox("Chon cap Futures:", COIN_LIST)
custom_coin = c2.text_input("Hoac nhap ma bat ky (VD: UNI):", "")
timeframe = c3.selectbox("Khung:", ["1h", "4h", "1d"], index=1)

c4.write("")
c4.write("")
if c4.button("Lam moi", use_container_width=True):
    st.cache_data.clear()

if custom_coin.strip():
    raw = custom_coin.strip().upper()
    if "/" not in raw:
        symbol = f"{raw}/USDT:USDT"
    elif ":" not in raw:
        symbol = f"{raw}:USDT"
    else:
        symbol = raw
else:
    symbol = selected_coin

with st.expander("Tuy chinh thong so SMC & ATR"):
    s1, s2, s3, s4 = st.columns(4)
    swing_len = s1.slider("Swing Length", 5, 25, 12)
    fib_look = s2.slider("Fibo Lookback", 30, 120, 60)
    sl_mult = s3.slider("ATR SL", 1.0, 4.0, 2.0, 0.1)
    tp_mult = s4.slider("ATR TP", 2.0, 8.0, 4.5, 0.1)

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

def fmt_price(p):
    if p >= 100: return f"{p:.2f}"
    elif p >= 1: return f"{p:.4f}"
    else: return f"{p:.6f}"

try:
    df = load_data(symbol, timeframe)
    fig = go.Figure()
    fig.add_trace(go.Candlestick(x=df["timestamp"], open=df["open"], high=df["high"], low=df["low"], close=df["close"], name="Nen"))
    fig.add_trace(go.Scatter(x=df["timestamp"], y=df["ema20"], line=dict(color="yellow", width=1), name="EMA 20"))
    fig.add_trace(go.Scatter(x=df["timestamp"], y=df["ema50"], line=dict(color="orange", width=1), name="EMA 50"))
    fig.add_trace(go.Scatter(x=df["timestamp"], y=df["ema200"], line=dict(color="white", width=2), name="EMA 200"))

    trend = 0
    last_high, last_low = np.nan, np.nan
    last_h_idx, last_l_idx = 0, 0
    struct_txt = "Dang do song"
    bull_ob_low, bull_ob_high = np.nan, np.nan
    bear_ob_low, bear_ob_high = np.nan, np.nan

    for i in range(swing_len, len(df)):
        idx = i - swing_len
        if idx + swing_len < len(df):
            if df["high"].iloc[idx] == df["high"].iloc[idx - swing_len : idx + swing_len + 1].max():
                last_high, last_h_idx = df["high"].iloc[idx], idx
            if df["low"].iloc[idx] == df["low"].iloc[idx - swing_len : idx + swing_len + 1].min():
                last_low, last_l_idx = df["low"].iloc[idx], idx

        if not np.isnan(last_high) and df["close"].iloc[i] > last_high:
            lbl = "CHoCH" if trend == -1 else "MSB"
            struct_txt = lbl + " Tang"
            fig.add_shape(type="line", x0=df["timestamp"].iloc[last_h_idx], y0=last_high, x1=df["timestamp"].iloc[i], y1=last_high, line=dict(color="lime", width=2))
            fig.add_annotation(x=df["timestamp"].iloc[i], y=last_high, text=lbl, showarrow=False, yshift=10, font=dict(color="lime"))
            trend = 1
            for j in range(1, 10):
                if i - j >= 0 and df["close"].iloc[i-j] < df["open"].iloc[i-j]:
                    bull_ob_low, bull_ob_high = df["low"].iloc[i-j], df["high"].iloc[i-j]
                    fig.add_shape(type="rect", x0=df["timestamp"].iloc[i-j], y0=bull_ob_low, x1=df["timestamp"].iloc[min(i+15, len(df)-1)], y1=bull_ob_high, fillcolor="rgba(0,188,212,0.2)", line=dict(color="cyan", width=1))
                    break
            last_high = np.nan

        if not np.isnan(last_low) and df["close"].iloc[i] < last_low:
            lbl = "CHoCH" if trend == 1 else "MSB"
            struct_txt = lbl + " Giam"
            fig.add_shape(type="line", x0=df["timestamp"].iloc[last_l_idx], y0=last_low, x1=df["timestamp"].iloc[i], y1=last_low, line=dict(color="red", width=2))
            fig.add_annotation(x=df["timestamp"].iloc[i], y=last_low, text=lbl, showarrow=False, yshift=-10, font=dict(color="red"))
            trend = -1
            for j in range(1, 10):
                if i - j >= 0 and df["close"].iloc[i-j] > df["open"].iloc[i-j]:
                    bear_ob_low, bear_ob_high = df["low"].iloc[i-j], df["high"].iloc[i-j]
                    fig.add_shape(type="rect", x0=df["timestamp"].iloc[i-j], y0=bear_ob_low, x1=df["timestamp"].iloc[min(i+15, len(df)-1)], y1=bear_ob_high, fillcolor="rgba(255,82,82,0.2)", line=dict(color="red", width=1))
                    break
            last_low = np.nan

        if i >= 2:
            atr_v = df["atr"].iloc[i]
            if df["low"].iloc[i] > df["high"].iloc[i-2] and (df["low"].iloc[i] - df["high"].iloc[i-2]) > atr_v * 0.3:
                fig.add_shape(type="rect", x0=df["timestamp"].iloc[i-2], y0=df["high"].iloc[i-2], x1=df["timestamp"].iloc[min(i+10, len(df)-1)], y1=df["low"].iloc[i], fillcolor="rgba(76,175,80,0.15)", line=dict(width=0))
            elif df["high"].iloc[i] < df["low"].iloc[i-2] and (df["low"].iloc[i-2] - df["high"].iloc[i]) > atr_v * 0.3:
                fig.add_shape(type="rect", x0=df["timestamp"].iloc[i-2], y0=df["high"].iloc[i], x1=df["timestamp"].iloc[min(i+10, len(df)-1)], y1=df["low"].iloc[i-2], fillcolor="rgba(244,67,54,0.15)", line=dict(width=0))

    # Vùng vàng Fibonacci (0.5 - 0.618)
    f_high = df["high"].iloc[-fib_look:].max()
    f_low = df["low"].iloc[-fib_look:].min()
    f_500 = f_high - (f_high - f_low) * 0.5 if trend >= 0 else f_low + (f_high - f_low) * 0.5
    f_618 = f_high - (f_high - f_low) * 0.618 if trend >= 0 else f_low + (f_high - f_low) * 0.618
    fib_low_z, fib_high_z = min(f_500, f_618), max(f_500, f_618)
    fig.add_shape(type="rect", x0=df["timestamp"].iloc[-fib_look], y0=fib_low_z, x1=df["timestamp"].iloc[-1], y1=fib_high_z, fillcolor="rgba(33,150,243,0.15)", line=dict(color="blue", dash="dot"))

    c_now, c_prev = df.iloc[-2], df.iloc[-3]
    price, atr_now = df["close"].iloc[-1], df["atr"].iloc[-1]
    in_fib = fib_low_z <= c_now["close"] <= fib_high_z
    body = abs(c_now["close"] - c_now["open"])
    bull_pa = ((min(c_now["close"], c_now["open"]) - c_now["low"]) > body * 2 and c_now["close"] > c_now["open"]) or (c_now["close"] > c_now["open"] and c_prev["close"] < c_prev["open"] and c_now["close"] > c_prev["open"])
    bear_pa = ((c_now["high"] - max(c_now["close"], c_now["open"])) > body * 2 and c_now["close"] < c_now["open"]) or (c_now["close"] < c_now["open"] and c_prev["close"] > c_prev["open"] and c_now["close"] < c_prev["open"])

    l_sc = (1 if c_now["close"] > c_now["ema200"] else 0) + (2 if trend == 1 else 0) + (1 if in_fib else 0) + (1 if bull_pa else 0)
    s_sc = (1 if c_now["close"] < c_now["ema200"] else 0) + (2 if trend == -1 else 0) + (1 if in_fib else 0) + (1 if bear_pa else 0)

    # Tính toán Vùng vào lệnh (Entry Zone) dựa trên Fibo 0.5-0.618 hoặc OB
    t0, t1 = df["timestamp"].iloc[-8], df["timestamp"].iloc[-1]
    if trend >= 0:
        entry_low = bull_ob_low if (not np.isnan(bull_ob_low) and bull_ob_low < price) else fib_low_z
        entry_high = bull_ob_high if (not np.isnan(bull_ob_high) and bull_ob_high < price) else fib_high_z
        # Nếu giá đã hồi sâu dưới vùng Fibo thì lấy quanh giá hiện tại
        if entry_high > price * 1.02 or entry_low > price:
            entry_low, entry_high = price - atr_now * 0.3, price
        entry_mid = (entry_low + entry_high) / 2
        sl = entry_low - atr_now * sl_mult
        tp = entry_mid + atr_now * tp_mult
        dec = f"LONG ({l_sc}/5)"
    else:
        entry_low = bear_ob_low if (not np.isnan(bear_ob_low) and bear_ob_low > price) else fib_low_z
        entry_high = bear_ob_high if (not np.isnan(bear_ob_high) and bear_ob_high > price) else fib_high_z
        if entry_low < price * 0.98 or entry_high < price:
            entry_low, entry_high = price, price + atr_now * 0.3
        entry_mid = (entry_low + entry_high) / 2
        sl = entry_high + atr_now * sl_mult
        tp = entry_mid - atr_now * tp_mult
        dec = f"SHORT ({s_sc}/5)"

    # Vẽ 3 vùng trực quan lên cuối biểu đồ: Vùng Entry (Vàng), Vùng TP (Xanh), Vùng SL (Đỏ)
    fig.add_shape(type="rect", x0=t0, y0=entry_low, x1=t1, y1=entry_high, fillcolor="rgba(255, 235, 59, 0.35)", line=dict(color="yellow", width=1.5))
    fig.add_shape(type="rect", x0=t0, y0=min(entry_mid, tp), x1=t1, y1=max(entry_mid, tp), fillcolor="rgba(0, 230, 118, 0.2)", line=dict(color="lime", width=1))
    fig.add_shape(type="rect", x0=t0, y0=min(entry_mid, sl), x1=t1, y1=max(entry_mid, sl), fillcolor="rgba(255, 82, 82, 0.2)", line=dict(color="red", width=1))

    # Ghi nhãn chữ trực tiếp lên biểu đồ
    fig.add_annotation(x=t1, y=entry_mid, text=f"ENTRY: {fmt_price(entry_low)} - {fmt_price(entry_high)}", showarrow=True, arrowhead=1, ax=40, ay=0, bgcolor="rgba(255,235,59,0.9)", font=dict(color="black", size=11))

